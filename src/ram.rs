//! Only `volts` contains persistent RAM payload. Mapping, counters and PRNG are metadata.
use crate::memory::{BankLayout, Memory, Sample};
#[derive(Clone)]
pub struct Config {
    pub layout: BankLayout,
    pub noise_mv: f64,
    pub leak_na: f64,
    pub cap_uf: f64,
    pub refresh_s: f64,
}
impl Default for Config {
    fn default() -> Self {
        Self {
            layout: BankLayout::default(),
            noise_mv: 2.0,
            leak_na: 2.0,
            cap_uf: 1.0,
            refresh_s: 0.020,
        }
    }
}
impl Config {
    pub fn validate(&self) -> Result<(), String> {
        if ![self.noise_mv, self.leak_na, self.cap_uf, self.refresh_s]
            .iter()
            .all(|v| v.is_finite())
            || self.noise_mv < 0.0
            || self.leak_na < 0.0
            || self.cap_uf < 0.001
            || self.cap_uf > 10000.0
            || self.noise_mv > 1000.0
            || self.leak_na > 1e6
            || self.refresh_s < 0.0
            || self.refresh_s > 86400.0
        {
            return Err("Configuración eléctrica inválida".into());
        }
        Ok(())
    }
}
pub struct Ram {
    pub cfg: Config,
    pub volts: Vec<f64>,
    pub map: Vec<usize>,
    pub t: f64,
    pub reads: u64,
    pub writes: u64,
    pub refreshes: u64,
    pub active: Vec<usize>,
    pub bus: String,
    pub events: Vec<String>,
    rng: u64,
    next: f64,
    bus_v: f64,
}
impl Ram {
    pub fn new(cfg: Config) -> Self {
        cfg.validate().expect("invalid simulator parameters");
        let map = (0..cfg.layout.total_bits()).collect();
        let low = cfg.layout.target(0) as f64 * 5.0 / 1024.0;
        let next = if cfg.refresh_s > 0.0 {
            cfg.refresh_s
        } else {
            f64::INFINITY
        };
        Self {
            volts: vec![low; cfg.layout.cells()],
            cfg,
            map,
            t: 0.0,
            reads: 0,
            writes: 0,
            refreshes: 0,
            active: vec![],
            bus: "RESET".into(),
            events: vec![],
            rng: 0x126348569abcdef1,
            next,
            bus_v: 0.0,
        }
    }
    fn adc(volts: f64) -> u16 {
        (volts * 1024.0 / 5.0).clamp(0.0, 1023.0) as u16
    }

    pub fn peek(&self) -> u128 {
        let mut word = 0;
        let bits = self.cfg.layout.bits_per_cell();
        for (i, &p) in self.map.iter().enumerate() {
            let cell = self.cfg.layout.decode(Self::adc(self.volts[p / bits]));
            word |= u128::from((cell >> (p % bits)) & 1) << i;
        }
        word
    }
    fn random(&mut self) -> f64 {
        self.rng ^= self.rng << 13;
        self.rng ^= self.rng >> 7;
        self.rng ^= self.rng << 17;
        ((self.rng >> 11) as f64 + 0.5) / 9007199254740992.0
    }
    fn noise(&mut self) -> f64 {
        let a = self.random();
        let b = self.random();
        (-2.0 * a.ln()).sqrt() * (std::f64::consts::TAU * b).cos() * self.cfg.noise_mv / 1000.0
    }
    fn elapse(&mut self, dt: f64) {
        if dt <= 0.0 {
            return;
        }
        let tau = self.cfg.cap_uf * 10000.0;
        let loss = -(-dt / tau).exp_m1();
        let ir = self.cfg.leak_na * 10.0;
        for v in &mut self.volts {
            *v = (*v - (*v + ir) * loss).max(0.0)
        }
        self.t += dt;
    }
    pub fn idle(&mut self, dt: f64) {
        if dt <= 0.0 {
            return;
        }
        let end = self.t + dt;
        let mut scans = 0;
        while self.next <= end && scans < 4096 {
            self.elapse((self.next - self.t).max(0.0));
            self.refresh();
            scans += 1;
        }
        if scans == 4096 && self.next <= end {
            self.note("Límite de refrescos tras suspensión; se modela la fuga restante".into());
            self.next = end;
        }
        self.elapse((end - self.t).max(0.0));
    }
    fn touch(&mut self, i: usize) {
        if !self.active.contains(&i) {
            self.active.push(i)
        }
    }
    fn read_cell(&mut self, i: usize) -> u16 {
        self.elapse(0.00021);
        let ratio = 14.0 / (self.cfg.cap_uf * 1e6 + 14.0);
        let inject = (self.random() * 2.0 - 1.0) / (self.cfg.cap_uf * 1e6);
        self.volts[i] =
            (self.volts[i] + (self.bus_v - self.volts[i]) * ratio + inject).clamp(0.0, 5.0);
        self.bus_v = self.volts[i];
        let noise = self.noise();
        let analog = (self.volts[i] + noise).clamp(0.0, 5.0);
        self.reads += 1;
        self.touch(i);
        self.cfg.layout.decode(Self::adc(analog))
    }

    // Approximate the closed-loop Mega pulses with a first-order series RC.
    fn write_cell(&mut self, i: usize, d: u16) {
        let goal = self.cfg.layout.target(d) as f64 * 5.0 / 1024.0;
        let tolerance = self.cfg.layout.tolerance() as f64 * 5.0 / 1024.0;
        let mut scale_s = 0.0009;
        let mut previous_error = 0.0;
        for _ in 0..24 {
            self.elapse(0.00021);
            let error = goal - self.volts[i];
            if error.abs() <= tolerance {
                break;
            }
            if previous_error != 0.0 && (previous_error > 0.0) != (error > 0.0) {
                scale_s = 0.00038;
            }
            previous_error = error;
            let rail = if error > 0.0 { 5.0 } else { 0.0 };
            let headroom = rail - self.volts[i];
            let dt = scale_s * error / headroom;
            self.elapse(dt);
            self.volts[i] += headroom * -(-dt / (0.001 * self.cfg.cap_uf)).exp_m1();
        }
        self.writes += 1;
        self.touch(i)
    }
    pub fn note(&mut self, s: String) {
        self.bus = s.clone();
        self.events.push(s);
        if self.events.len() > 32 {
            self.events.remove(0);
        }
    }
    pub fn refresh(&mut self) {
        for i in 0..self.volts.len() {
            let d = self.read_cell(i);
            self.write_cell(i, d)
        }
        self.refreshes += 1;
        self.next = if self.cfg.refresh_s > 0.0 {
            self.t + self.cfg.refresh_s
        } else {
            f64::INFINITY
        };
        self.note(format!("REFRESH #{} (desde ADC)", self.refreshes));
    }
    fn check(&self, start: usize, width: usize) -> Result<(), String> {
        if width == 0 || width > 64 || start >= self.map.len() || width > self.map.len() - start {
            return Err("Acceso fuera de la RAM disponible".into());
        }
        Ok(())
    }
    pub fn read(&mut self, start: usize, width: usize) -> Result<u64, String> {
        self.check(start, width)?;
        if self.t >= self.next {
            self.refresh()
        }
        self.active.clear();
        let mut cached = vec![None; self.volts.len()];
        let mut out = 0u64;
        for j in 0..width {
            let p = self.map[start + j];
            let i = p / self.cfg.layout.bits_per_cell();
            let s = p % self.cfg.layout.bits_per_cell();
            let d = match cached[i] {
                Some(x) => x,
                None => {
                    let d = self.read_cell(i);
                    cached[i] = Some(d);
                    d
                }
            };
            out |= (((d >> s) & 1) as u64) << j;
        }
        self.note(format!(
            "READ bits {}..{} = 0x{:X}",
            start,
            start + width - 1,
            out
        ));
        Ok(out)
    }
    pub fn write(&mut self, start: usize, width: usize, value: u64) -> Result<(), String> {
        self.check(start, width)?;
        if width < 64 && value >> width != 0 {
            return Err("Valor no cabe".into());
        }
        if self.t >= self.next {
            self.refresh()
        }
        self.active.clear();
        let mut masks = vec![0u16; self.volts.len()];
        let mut data = masks.clone();
        for j in 0..width {
            let p = self.map[start + j];
            let i = p / self.cfg.layout.bits_per_cell();
            let s = p % self.cfg.layout.bits_per_cell();
            masks[i] |= 1 << s;
            data[i] |= (((value >> j) & 1) as u16) << s;
        }
        let full = (1u16 << self.cfg.layout.bits_per_cell()) - 1;
        for i in 0..masks.len() {
            if masks[i] != 0 {
                let old = if masks[i] == full {
                    0
                } else {
                    self.read_cell(i)
                };
                self.write_cell(i, (old & !masks[i]) | data[i]);
            }
        }
        self.note(format!(
            "WRITE bits {}..{} = 0x{:X}",
            start,
            start + width - 1,
            value
        ));
        Ok(())
    }
    #[cfg(test)]
    pub fn remap(&mut self, bit: usize, cell: usize, slot: usize) -> Result<(), String> {
        if bit >= self.map.len()
            || cell >= self.volts.len()
            || slot >= self.cfg.layout.bits_per_cell()
        {
            return Err("Mapa fuera de rango".into());
        }
        let target = cell * self.cfg.layout.bits_per_cell() + slot;
        if target == self.map[bit] {
            return Ok(());
        }
        let word = self.peek();
        let old = self.map[bit];
        if let Some(other) = self.map.iter().position(|&p| p == target) {
            self.map[other] = old;
        }
        self.map[bit] = target;
        self.write_bank(&word.to_le_bytes()[..self.cfg.layout.packed_len()])?;
        self.note(format!("MAP bit {} -> C{}:{}", bit, cell + 1, slot));
        Ok(())
    }
}
impl Memory for Ram {
    fn layout(&self) -> BankLayout {
        self.cfg.layout
    }
    fn configure(&mut self, layout: BankLayout) -> Result<(), String> {
        *self = Self::new(Config {
            layout,
            ..self.cfg.clone()
        });
        Ok(())
    }
    fn read_raw(&mut self, start: usize, n: usize) -> Result<u64, String> {
        self.read(start * 8, n * 8)
    }
    fn read_page(&mut self) -> Result<crate::zram::Page, String> {
        // Use the same ADC noise, sampling time and leakage as direct CPU reads.
        let bits = self.layout().total_bits();
        let mut word = u128::from(self.read(0, bits.min(64))?);
        if bits > 64 {
            word |= u128::from(self.read(64, bits - 64)?) << 64;
        }
        crate::zram::decode(word, bits).map(|(page, _)| page)
    }
    fn write_raw(&mut self, start: usize, n: usize, value: u64) -> Result<(), String> {
        let value = if n == 8 {
            value
        } else {
            value & ((1u64 << (n * 8)) - 1)
        };
        self.write(start * 8, n * 8, value)
    }
    fn write_tail(&mut self, value: u8) -> Result<(), String> {
        self.write(
            self.layout().physical_bytes() * 8,
            self.layout().total_bits() % 8,
            value.into(),
        )
    }
    fn sample(&mut self) -> Result<Sample, String> {
        Ok(Sample {
            layout: self.layout(),
            counts: self.volts.iter().copied().map(Self::adc).collect(),
        })
    }
    fn idle(&mut self, seconds: f64) {
        Ram::idle(self, seconds)
    }
}
