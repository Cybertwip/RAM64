use super::*;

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
