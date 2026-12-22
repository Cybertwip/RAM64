use super::*;

#[test]
fn distinguishes_write_and_read_faults_and_accepts_older_sketches() {
    let fault = |s| parse(s, BankLayout::default()).unwrap_err();
    let write = fault("ERR A2 WRITE 87 51");
    assert!(write.contains("A2 · C3") && write.contains("Write did not settle"));
    assert!(write.contains("ADC 87") && write.ends_with("51"));
    assert!(fault("ERR A2 READ 0 51").contains("Read outside margin"));
    assert!(fault("ERR A2").contains("unstable cell"));
    assert_eq!(fault("ERR STEP"), "Mega · ERR STEP");
}

#[test]
fn midpoint_is_ambiguous_and_the_suggested_spacing_preserves_capacity() {
    let layout = BankLayout::new(20, 4).unwrap();
    let message = parse("ERR A1 READ 361 371", layout).unwrap_err();
    assert!(message.contains("A1 · C2 · ADC 361"));
    assert!(message.contains("Midpoint") && message.contains("351 ↔ 371"));
    assert!(message.contains("Try 29 counts"));
    assert_eq!(
        layout.total_bits(),
        BankLayout::new(29, 4).unwrap().total_bits()
    );
    assert_eq!(parse("ADC 20 51 361 51 51", layout).unwrap_err(), message);
    for raw in [360, 362] {
        assert!(parse(&format!("ADC 20 51 {raw} 51 51"), layout).is_ok());
    }
}

#[test]
fn neighboring_level_cannot_pass_write_verification() {
    let layout = BankLayout::new(61, 4).unwrap();
    let error = parse("ERR A2 WRITE 745 783", layout).unwrap_err();
    assert!(error.contains("A2 · C3") && error.contains("ADC 745") && error.ends_with("783"));
    // Older boards can send a valid ADC frame containing the wrong byte.
    let sample = parse("ADC 61 966 417 745 417", layout).unwrap();
    assert_eq!(sample.bytes(), [0x6f, 0x6b]);
    let error = sample.check(0, &[0x6f, 0x6c]).unwrap_err();
    assert!(error.contains("A2") && error.contains("6C ≠ 6B"));
}

#[test]
fn rejects_invalid_adc_frames() {
    let valid = "ADC 61 51 112 173 234 295 356 417 478 539 600 661 722 783 844 905 966";
    assert_eq!(
        parse(valid, BankLayout::default()).unwrap().bytes(),
        [0x10, 0x32, 0x54, 0x76, 0x98, 0xba, 0xdc, 0xfe]
    );
    for bad in [
        "ADC 51".into(),
        valid.replace("51 ", "81 "),
        valid.replace("966", "1024"),
        valid.replacen("61", "60", 1),
        format!("{valid} 51"),
        valid.replace("ADC", "ERR"),
    ] {
        assert!(parse(&bad, BankLayout::default()).is_err());
    }
    let four = BankLayout::new(61, 4).unwrap();
    assert!(parse(valid, four).is_err());
    assert!(parse("ADC 61 51 51 51", four).is_err());
    assert_eq!(
        parse("ADC 61 51 112 173 234", four).unwrap().bytes(),
        [0x10, 0x32]
    );
}

#[cfg(unix)]
#[test]
fn legacy_board_never_drives_pins_for_a_smaller_bank() {
    use std::os::{fd::OwnedFd, unix::net::UnixStream};
    let (host, mut other) = UnixStream::pair().unwrap();
    writeln!(other, "{LEGACY_ID}").unwrap();
    let mut device = Device::identify(OwnedFd::from(host).into()).unwrap();
    assert!(device.configure(BankLayout::new(61, 4).unwrap()).is_err());
    drop(device);
    let mut sent = String::new();
    other.read_to_string(&mut sent).unwrap();
    assert_eq!(sent, "HELLO\n");
}

#[cfg(unix)]
#[test]
fn never_initialize_an_unrecognized_board() {
    use std::os::{fd::OwnedFd, unix::net::UnixStream};
    let (host, mut other) = UnixStream::pair().unwrap();
    host.set_nonblocking(true).unwrap();
    other.write_all(b"OTHER\n").unwrap();
    assert!(Device::identify(OwnedFd::from(host).into()).is_err());
    let mut sent = String::new();
    other.read_to_string(&mut sent).unwrap();
    assert_eq!(sent, "HELLO\n");
}

#[cfg(unix)]
#[test]
fn cpu_and_sketch_round_trip() {
    use crate::{demo, hello, memory::sweep, Arch, Cpu, Mode};
    use std::{
        os::{fd::OwnedFd, unix::net::UnixStream},
        process::Command,
    };
    let dir = tempfile::tempdir().unwrap();
    let exe = dir.path().join("mega");
    assert!(Command::new("c++")
        .args([
            "-std=c++14",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-Itests",
            "tests/firmware.cpp",
            "-o"
        ])
        .arg(&exe)
        .status()
        .unwrap()
        .success());
    let (host, board) = UnixStream::pair().unwrap();
    host.set_nonblocking(true).unwrap();
    let mut child = Command::new(exe)
        .stdin(OwnedFd::from(board.try_clone().unwrap()))
        .stdout(OwnedFd::from(board))
        .spawn()
        .unwrap();
    let mut device = Device::identify(OwnedFd::from(host).into()).unwrap();
    device.configure(BankLayout::default()).unwrap();
    sweep(&mut device, false).unwrap();
    assert!(device.read_mem(7, 2).is_err());
    for arch in [Arch::Arm64, Arch::X64] {
        for (code, mode, change, expected) in [
            (hello(arch), Mode::Stream, false, b"Hola mundo\n".as_slice()),
            (hello(arch), Mode::Stream, true, b"Xola mundo\n".as_slice()),
            (demo(arch, "small"), Mode::Resident, false, b""),
            (demo(arch, "data"), Mode::Data, false, b""),
        ] {
            let mut cpu = Cpu::new(arch, mode, code.to_vec()).unwrap();
            let mut change = change;
            for _ in 0..100 {
                cpu.tick(&mut device).unwrap();
                if change && cpu.last.contains("OUTPUT:") {
                    device.write_mem(0, 1, b'X' as u64).unwrap();
                    change = false;
                }
                if cpu.halted {
                    break;
                }
            }
            assert!(cpu.halted);
            assert_eq!(cpu.output, expected);
            match mode {
                Mode::Data => assert_eq!((cpu.r[0], device.read_mem(0, 8).unwrap()), (12, 12)),
                Mode::Resident => assert_eq!(cpu.r[0], 42),
                Mode::Stream => {}
            }
        }
    }
    crate::memory::tests::exercise_bank(&mut device);
    crate::memory::tests::exercise_compression(&mut device);
    device.off().unwrap();
    assert!(device.sample().is_err());
    drop(device);
    assert!(child.wait().unwrap().success());
}
