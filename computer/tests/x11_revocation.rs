//! A private one-pixel X11 peer can withdraw authority while the client
//! is blocked in a round trip. Observe both GetImage and callback access.
#![cfg(all(target_os = "linux", feature = "x11", target_endian = "little"))]
use std::{
    cell::Cell,
    io::{Read, Write},
    os::unix::net::UnixStream,
    sync::atomic::{AtomicBool, Ordering::SeqCst},
    time::{Duration, Instant},
};
use talos_computer_helper::x11::{ObservationRequest, with_focused_window, with_observed_window};
use uuid::Uuid;
use x11rb::{
    protocol::{composite, res, xproto::*},
    x11_utils::Serialize,
};
const RES: u8 = 200;
const COMPOSITE: u8 = 201;
const ROOT: u32 = 15;
const VID: u32 = 9;
const BASE: u32 = 0x200000;
const WIN: u32 = BASE + 1;
fn peer(
    mut socket: UnixStream,
    revoked: &AtomicBool,
    change: &str,
    got_image: &AtomicBool,
    deadline: Instant,
) {
    let mut buf = [0; 12];
    socket.read_exact(&mut buf).unwrap();
    let mut setup = Setup {
        status: 1,
        protocol_major_version: 11,
        resource_id_base: 0x100000,
        resource_id_mask: 0xffff,
        maximum_request_length: u16::MAX,
        image_byte_order: ImageOrder::LSB_FIRST,
        pixmap_formats: vec![Format {
            depth: 24,
            bits_per_pixel: 32,
            scanline_pad: 32,
        }],
        roots: vec![Screen {
            root: ROOT,
            width_in_pixels: 100,
            height_in_pixels: 100,
            root_visual: VID,
            root_depth: 24,
            allowed_depths: vec![Depth {
                depth: 24,
                visuals: vec![Visualtype {
                    visual_id: VID,
                    class: VisualClass::TRUE_COLOR,
                    red_mask: 0xff0000,
                    green_mask: 0xff00,
                    blue_mask: 0xff,
                    ..Default::default()
                }],
            }],
            ..Default::default()
        }],
        ..Default::default()
    };
    setup.length = ((setup.serialize().len() - 8) / 4) as _;
    socket.write_all(&setup.serialize()).unwrap();
    let mut seq = 0;
    let mut read = false;
    let mut end = false;
    // Change owner or focus only after the image read.

    let mut named = false;
    loop {
        let mut header = [0; 4];
        if socket.read_exact(&mut header).is_err() {
            return;
        }
        seq += 1;
        let mut data = vec![0; 4 * usize::from(u16::from_le_bytes([header[2], header[3]])) - 4];
        if socket.read_exact(&mut data).is_err() {
            return;
        }
        let id = if data.len() >= 4 {
            u32::from_le_bytes(data[..4].try_into().unwrap())
        } else {
            0
        };
        let version = res::QueryVersionReply {
            sequence: seq,
            length: 0,
            server_major: 1,
            server_minor: 2,
        };
        let mut reply: Vec<u8> = match (header[0], header[1]) {
            (CHANGE_WINDOW_ATTRIBUTES_REQUEST, _)
            | (FREE_PIXMAP_REQUEST, _)
            | (COMPOSITE, composite::REDIRECT_WINDOW_REQUEST) => continue,
            (COMPOSITE, composite::NAME_WINDOW_PIXMAP_REQUEST) => {
                named = true;
                continue;
            }
            (COMPOSITE, composite::UNREDIRECT_WINDOW_REQUEST) => {
                end = true;
                continue;
            }
            (GET_WINDOW_ATTRIBUTES_REQUEST, _) => {
                if (!read && named && change == "before-read")
                    || (read && end && change == "revoke")
                {
                    revoked.store(true, SeqCst);
                }
                if read && end && change == "expire" {
                    std::thread::sleep(deadline.saturating_duration_since(Instant::now()));
                }
                GetWindowAttributesReply {
                    sequence: seq,
                    length: 3,
                    visual: VID,
                    class: WindowClass::INPUT_OUTPUT,
                    map_state: MapState::VIEWABLE,
                    ..Default::default()
                }
                .serialize()
                .to_vec()
            }
            (GET_GEOMETRY_REQUEST, _) => {
                if change == "geometry" && named && id != WIN {
                    revoked.store(true, SeqCst);
                }
                GetGeometryReply {
                    sequence: seq,
                    length: 0,
                    root: ROOT,
                    x: 0,
                    y: 0,
                    width: 1,
                    height: 1,
                    border_width: 0,
                    depth: 24,
                }
                .serialize()
                .to_vec()
            }
            (QUERY_TREE_REQUEST, _) => QueryTreeReply {
                sequence: seq,
                length: (id == ROOT) as u32,
                root: ROOT,
                parent: if id == ROOT { 0 } else { ROOT },
                children: if id == ROOT { vec![WIN] } else { vec![] },
            }
            .serialize()
            .to_vec(),
            (GET_INPUT_FOCUS_REQUEST, _) => GetInputFocusReply {
                sequence: seq,
                focus: if read && end && change == "focus" {
                    ROOT
                } else {
                    WIN
                },
                ..Default::default()
            }
            .serialize()
            .to_vec(),
            (GET_IMAGE_REQUEST, _) => {
                got_image.store(true, SeqCst);
                read = true;
                GetImageReply {
                    sequence: seq,
                    depth: 24,
                    visual: VID,
                    data: vec![1, 2, 3, 0],
                }
                .serialize()
                .to_vec()
            }
            (QUERY_EXTENSION_REQUEST, _) => {
                let n = u16::from_le_bytes([data[0], data[1]]) as usize;
                let code = match &data[4..4 + n] {
                    b"X-Resource" => RES,
                    b"Composite" => COMPOSITE,
                    _ => 0,
                };
                QueryExtensionReply {
                    sequence: seq,
                    present: code != 0,
                    major_opcode: code,
                    ..Default::default()
                }
                .serialize()
                .to_vec()
            }
            (RES, res::QUERY_VERSION_REQUEST) => version.serialize().to_vec(),
            (RES, res::QUERY_CLIENTS_REQUEST) => res::QueryClientsReply {
                sequence: seq,
                length: 2,
                clients: vec![res::Client {
                    resource_base: BASE,
                    resource_mask: 0xffff,
                }],
            }
            .serialize()
            .to_vec(),
            (RES, res::QUERY_CLIENT_IDS_REQUEST) => res::QueryClientIdsReply {
                sequence: seq,
                length: 4,
                ids: vec![res::ClientIdValue {
                    spec: res::ClientIdSpec {
                        client: BASE,
                        mask: res::ClientIdMask::LOCAL_CLIENT_PID,
                    },
                    value: vec![if read && end && change == "pid" {
                        98
                    } else {
                        99
                    }],
                }],
            }
            .serialize()
            .to_vec(),
            (COMPOSITE, composite::QUERY_VERSION_REQUEST) => composite::QueryVersionReply {
                sequence: seq,
                length: 0,
                major_version: 0,
                minor_version: 4,
            }
            .serialize()
            .to_vec(),
            _ => panic!("unexpected request {header:?}"),
        };
        if reply.len() < 32 {
            reply.resize(32, 0);
        }
        if socket.write_all(&reply).is_err() {
            return;
        }
    }
}
#[test]
fn revoke_during_blocking_x11_replies() {
    for strict in [true, false] {
        for change in [
            "normal",
            "focus",
            "pid",
            "before-read",
            "geometry",
            "revoke",
            "expire",
        ] {
            if !strict && (change == "focus" || change == "pid" || change == "before-read") {
                continue;
            }
            let flag = AtomicBool::new(false);
            let got_image = AtomicBool::new(false);
            let (client, server) = UnixStream::pair().unwrap();
            let seen = Cell::new(false);
            let deadline = Instant::now()
                + if change == "expire" {
                    Duration::from_millis(750)
                } else {
                    Duration::from_secs(5)
                };
            let outer = std::thread::scope(|scope| {
                scope.spawn(|| peer(server, &flag, change, &got_image, deadline));
                let req = ObservationRequest {
                    revoked: &flag,
                    session: Uuid::from_u128(1),
                    locator: WIN,
                    byte_budget: 4,
                };
                let callback = |obs: talos_computer_helper::x11::ObservedWindow<'_>| {
                    let id = obs.reference();
                    let f = obs.capture(id, |_| true)?;
                    assert_eq!(f.rgba, [3, 2, 1, 255]);
                    seen.set(true);

                    Ok(())
                };
                if strict {
                    with_focused_window(client, 0, (vec![], vec![]), deadline, req, 99, callback)
                } else {
                    with_observed_window(client, 0, (vec![], vec![]), deadline, req, callback)
                }
            });

            assert_eq!(outer.is_ok(), change == "normal", "{strict} {change}");
            assert_eq!(
                seen.get(),
                change == "normal",
                "frame leaked {strict} {change}"
            );
            assert_eq!(
                got_image.load(SeqCst),
                !matches!(change, "before-read" | "geometry"),
                "pixel request {strict} {change}"
            );
        }
    }
}
