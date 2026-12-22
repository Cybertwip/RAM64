#[cfg(any(windows, test))]
mod com;

#[cfg_attr(unix, path = "device/unix.rs")]
#[cfg_attr(windows, path = "device/windows.rs")]
mod serial;

use crate::memory::{BankLayout, Memory, Sample, MAX_CELLS};
pub use serial::ports;
use std::fs::File;
use std::io::{self, Read, Write};
use std::thread;
use std::time::{Duration, Instant};

const ID: &str = "RAM64/3 MEGA2560 RC16";
const LEGACY_ID: &str = "RAM64/2 MEGA2560 RC16";

fn read_error(pin: usize, raw: u16, layout: BankLayout) -> String {
    let value = layout.decode(raw);
    let center = layout.target(value);
    let reason = if value > 0 && raw.checked_mul(2) == Some(layout.target(value - 1) + center) {
        format!(
            "Midpoint / Punto medio · {} ↔ {center}",
            layout.target(value - 1)
        )
    } else {
        format!(
            "Read outside margin / Lectura fuera de margen · {center} ± {}",
            layout.margin()
        )
    };
    let mut message = format!("A{pin} · C{} · ADC {raw} · {reason}", pin + 1);
    // Suggest the widest spacing that keeps the current number of bits.
    let widest = BankLayout::MAX_STEP / (layout.levels() - 1);
    if layout.step() < widest && layout.margin() < 24 {
        message.push_str(&format!(" · Try {widest} counts / Prueba {widest} cuentas"));
    }
    message
}

fn cell_error(detail: &str, layout: BankLayout) -> String {
    let mut fields = detail.split_ascii_whitespace();
    let Some(pin) = fields
        .next()
        .and_then(|s| s.parse::<usize>().ok())
        .filter(|&i| i < MAX_CELLS)
    else {
        return "Invalid RAM64 pin error".into();
    };
    let cell = format!("A{pin} · C{}", pin + 1);
    match (fields.next(), fields.next(), fields.next()) {
        (Some("WRITE"), Some(raw), Some(goal)) => {
            format!("{cell} · Write did not settle / Escritura inestable · ADC {raw} · target / objetivo {goal}")
        }
        (Some("READ"), Some(raw), Some(_)) => match raw.parse() {
            Ok(raw) => read_error(pin, raw, layout),
            Err(_) => "Invalid RAM64 ADC reading".into(),
        },
        // Older sketches only returned the pin number.
        _ => format!("{cell} · unstable cell / celda inestable"),
    }
}

fn exchange(file: &mut File, line: &str) -> Result<String, String> {
    file.write_all(format!("{line}\n").as_bytes())
        .map_err(|e| e.to_string())?;
    let deadline = Instant::now() + Duration::from_millis(1200);
    let mut reply = Vec::with_capacity(96);
    let mut buf = [0; 96];
    while Instant::now() < deadline {
        match file.read(&mut buf) {
            #[cfg(windows)]
            Ok(0) => continue,
            #[cfg(unix)]
            Ok(0) => return Err("Serial port closed".into()),
            Ok(n) => {
                for &byte in &buf[..n] {
                    if byte == b'\n' {
                        let line = String::from_utf8_lossy(&reply);
                        return Ok(line.trim_end_matches('\r').to_owned());
                    }
                    if reply.len() >= 96 {
                        return Err("Overlong serial reply".into());
                    }
                    reply.push(byte);
                }
            }
            Err(e) if e.kind() == io::ErrorKind::WouldBlock => {
                thread::sleep(Duration::from_millis(3))
            }
            Err(e) if e.kind() == io::ErrorKind::Interrupted => continue,
            Err(e) => return Err(e.to_string()),
        }
    }
    Err("No RAM64 response / Sin respuesta a 115200 baud".into())
}

fn parse(line: &str, layout: BankLayout) -> Result<Sample, String> {
    if let Some(detail) = line.strip_prefix("ERR A") {
        return Err(cell_error(detail, layout));
    }
    if line.starts_with("ERR") {
        return Err(format!("Mega · {line}"));
    }
    let mut fields = line.split_ascii_whitespace();
    if fields.next() != Some("ADC") {
        return Err("Expected RAM64 ADC readings".into());
    }
    if fields.next().and_then(|s| s.parse::<u16>().ok()) != Some(layout.step()) {
        return Err("ADC step mismatch / Paso ADC incorrecto".into());
    }
    let mut counts = vec![0u16; layout.cells()];
    for (i, raw) in counts.iter_mut().enumerate() {
        *raw = fields
            .next()
            .and_then(|s| s.parse().ok())
            .ok_or("Invalid ADC data")?;
        if raw.abs_diff(layout.target(layout.decode(*raw))) > layout.margin() {
            return Err(read_error(i, *raw, layout));
        }
    }
    if fields.next().is_some() {
        return Err("Extra ADC data".into());
    }
    Ok(Sample { counts, layout })
}

pub struct Device {
    file: File,
    pub firmware: &'static str,
    active: bool,
    layout: BankLayout,
}

impl Device {
    pub fn connect(port: &str) -> Result<Self, String> {
        let file = serial::open(port).map_err(|e| format!("{port} · {e}"))?;
        // DTR can reset the board. Let the Mega bootloader finish first.
        thread::sleep(Duration::from_millis(2200));
        serial::clear_input(&file).map_err(|e| e.to_string())?;
        Self::identify(file)
    }

    fn identify(mut file: File) -> Result<Self, String> {
        let firmware = match exchange(&mut file, "HELLO")?.as_str() {
            ID => ID,
            LEGACY_ID => LEGACY_ID,
            _ => return Err("Upload RAM64/3 firmware / Sube el firmware RAM64/3".into()),
        };
        Ok(Self {
            file,
            firmware,
            active: false,
            layout: BankLayout::default(),
        })
    }
}

impl Memory for Device {
    fn layout(&self) -> BankLayout {
        self.layout
    }

    fn configure(&mut self, layout: BankLayout) -> Result<(), String> {
        let init = if self.firmware == LEGACY_ID {
            if layout.cells() != MAX_CELLS {
                return Err("Upload RAM64/3 for fewer than 16 cells / Sube RAM64/3 para usar menos de 16 celdas".into());
            }
            format!("INIT {}", layout.step())
        } else {
            format!("INIT {} {}", layout.step(), layout.cells())
        };
        self.active = true;
        let reply = exchange(&mut self.file, &init)?;
        parse(&reply, layout)?.check(0, &vec![0; layout.packed_len()])?;
        self.layout = layout;
        Ok(())
    }

    fn sample(&mut self) -> Result<Sample, String> {
        parse(&exchange(&mut self.file, "READ")?, self.layout)
    }

    fn read_raw(&mut self, start: usize, len: usize) -> Result<u64, String> {
        // Fetch a new measurement even if the last write returned a sample.
        let bytes = self.sample()?.bytes();
        let mut value = [0; 8];
        value[..len].copy_from_slice(&bytes[start..start + len]);
        Ok(u64::from_le_bytes(value))
    }

    fn write_raw(&mut self, start: usize, len: usize, value: u64) -> Result<(), String> {
        let bytes = &value.to_le_bytes()[..len];
        let hex: String = bytes.iter().map(|b| format!("{b:02X}")).collect();
        let reply = exchange(&mut self.file, &format!("WRITE {start} {hex}"))?;
        parse(&reply, self.layout)?.check(start, bytes)
    }

    fn write_tail(&mut self, value: u8) -> Result<(), String> {
        let reply = exchange(&mut self.file, &format!("TAIL {value:02X}"))?;
        parse(&reply, self.layout)?.check(self.layout.physical_bytes(), &[value])
    }

    fn off(&mut self) -> Result<(), String> {
        if self.active {
            self.active = false;
            if exchange(&mut self.file, "OFF")? != "OK" {
                return Err("OFF unconfirmed / Sin confirmación de apagado".into());
            }
        }
        Ok(())
    }
}

impl Drop for Device {
    fn drop(&mut self) {
        let _ = self.off();
    }
}

#[cfg(test)]
mod tests;
