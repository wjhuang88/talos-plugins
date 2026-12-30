//! Strict XRes and focus qualification on the same disposable Xvfb.
use std::{
    cell::Cell,
    io,
    os::unix::net::UnixStream,
    time::{Duration, Instant},
};
use talos_computer_helper::x11::{ObservationRequest, with_focused_window};
use uuid::Uuid;
use x11rb::{
    connection::Connection,
    protocol::xproto::{ConfigureWindowAux, ConnectionExt, CreateWindowAux, Window, WindowClass},
    rust_connection::RustConnection,
};

pub(super) fn exercise(
    c: &RustConnection,
    path: &std::ffi::OsStr,
    target: Window,
    cover: Window,
) -> Result<(), Box<dyn std::error::Error>> {
    let root = &c.setup().roots[0];
    // Never infer process ownership from the value of _NET_WM_PID.
    use x11rb::protocol::xproto::{AtomEnum, InputFocus, PropMode};
    use x11rb::wrapper::ConnectionExt as _;
    let property = c.intern_atom(false, b"_NET_WM_PID")?.reply()?.atom;
    let own = std::process::id();
    let wrong = own + 100;
    c.change_property32(
        PropMode::REPLACE,
        target,
        property,
        AtomEnum::CARDINAL,
        &[wrong],
    )?
    .check()?;
    let shield = c.generate_id()?;
    c.create_window(
        0,
        shield,
        root.root,
        30,
        30,
        160,
        120,
        0,
        WindowClass::INPUT_ONLY,
        x11rb::COPY_FROM_PARENT,
        &CreateWindowAux::new(),
    )?
    .check()?;
    for scenario in [
        "covered",
        "foreign-pid",
        "unfocused",
        "focused",
        "focus-away-back",
        "restack",
        "withdraw",
        "late-focus",
        "late-cover",
        "input-only",
        "transient-input-only",
        "late-input-only",
        "clipped",
    ] {
        if scenario == "clipped" {
            c.configure_window(target, &ConfigureWindowAux::new().x(-1))?
                .check()?;
        }
        if scenario == "covered" {
            c.map_window(cover)?.check()?;
        } else {
            c.unmap_window(cover)?.check()?;
        }
        if scenario == "input-only" {
            c.map_window(shield)?.check()?;
        } else {
            c.unmap_window(shield)?.check()?;
        }
        let focus = if scenario == "unfocused" {
            root.root
        } else {
            target
        };
        c.set_input_focus(InputFocus::PARENT, focus, x11rb::CURRENT_TIME)?
            .check()?;
        let revoked = std::sync::atomic::AtomicBool::new(false);
        let checks = Cell::new(0usize);
        let result = with_focused_window(
            UnixStream::connect(path)?,
            0,
            (vec![], vec![]),
            Instant::now() + Duration::from_secs(5),
            ObservationRequest {
                revoked: &revoked,
                session: Uuid::from_u128(1),
                locator: target,
                byte_budget: 76800,
            },
            if scenario == "foreign-pid" {
                wrong
            } else {
                own
            },
            |observed| {
                let id = observed.reference();
                observed.capture(id, |_| {
                    checks.set(checks.get() + 1);
                    if scenario == "transient-input-only" && checks.get() == 3 {
                        c.map_window(shield).unwrap().check().unwrap();
                        c.unmap_window(shield).unwrap().check().unwrap();
                    }
                    if checks.get() == 4 {
                        if scenario == "late-focus" {
                            c.set_input_focus(InputFocus::PARENT, root.root, x11rb::CURRENT_TIME)
                                .unwrap()
                                .check()
                                .unwrap();
                        } else if scenario == "late-input-only" {
                            c.map_window(shield).unwrap().check().unwrap();
                        } else if scenario == "late-cover" {
                            c.map_window(cover).unwrap().check().unwrap();
                        }
                    }
                    if checks.get() == 2 {
                        if scenario == "focus-away-back" {
                            c.set_input_focus(InputFocus::PARENT, root.root, x11rb::CURRENT_TIME)
                                .unwrap()
                                .check()
                                .unwrap();
                            c.set_input_focus(InputFocus::PARENT, target, x11rb::CURRENT_TIME)
                                .unwrap()
                                .check()
                                .unwrap();
                        } else if scenario == "restack" {
                            c.map_window(cover).unwrap().check().unwrap();
                        }
                    }
                    scenario != "withdraw" || checks.get() < 3
                })
            },
        );
        if scenario == "focused" {
            let pixels = result?.rgba;
            assert_eq!(pixels.len(), 76800);
            assert!(
                pixels
                    .as_chunks::<4>()
                    .0
                    .iter()
                    .all(|p| *p == [0, 255, 0, 255])
            );
            assert_eq!(checks.get(), 4);
        } else {
            let kind = result.err().ok_or("missing X11 refusal")?.kind();
            assert!(matches!(
                kind,
                io::ErrorKind::PermissionDenied | io::ErrorKind::InvalidData
            ));
            assert_eq!(
                checks.get(),
                match scenario {
                    "focus-away-back" | "restack" => 2,
                    "withdraw" | "transient-input-only" => 3,
                    "late-focus" | "late-cover" | "late-input-only" => 4,
                    _ => 0,
                }
            );
        }
        println!("process-bound {scenario} passed");
    }
    c.configure_window(target, &ConfigureWindowAux::new().x(30))?
        .check()?;
    c.map_window(cover)?.check()?;
    Ok(())
}
