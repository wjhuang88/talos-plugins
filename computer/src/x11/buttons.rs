//! Dedicated X11 connection for a single visual observation. No environment
//! discovery, TCP, Xauthority file, root pixels or synthetic input. The caller
//! must supply a trusted local Xorg/Xvfb server in the same PID namespace.
use super::{
    CaptureConnection,
    connection::{METADATA_LIMIT, open, timed},
    focused,
};
use rustix::net::{
    AddressFamily, SocketAddrUnix, SocketFlags, SocketType, connect, socket_with,
    sockopt::socket_peercred,
};
use std::{
    io,
    os::unix::net::UnixStream,
    sync::atomic::{AtomicBool, Ordering},
    time::{Duration, Instant},
};
use x11rb::{
    connection::Connection,
    protocol::{
        composite, randr, render, shape,
        xproto::{
            ChangeWindowAttributesAux, ConnectionExt, EventMask, ImageFormat, ImageOrder, MapState,
            VisualClass, WindowClass,
        },
    },
};

pub(crate) fn display() -> Option<u16> {
    local_display(|key| std::env::var_os(key))
}

fn local_display(get: impl Fn(&str) -> Option<std::ffi::OsString>) -> Option<u16> {
    // Xwayland never provides a binding to the selected native surface.
    // Require the explicit host selection. Even conflicting hints
    // alone veto X11. login1 still decides actual eligibility.
    if get("WAYLAND_DISPLAY").is_some()
        || get("WAYLAND_SOCKET").is_some()
        || get("SWAYSOCK").is_some()
        || get("XDG_SESSION_TYPE")? != "x11"
    {
        return None;
    }
    parse(get("DISPLAY")?.to_str()?)
}

fn parse(value: &str) -> Option<u16> {
    let number = value.strip_prefix(':')?.parse::<u16>().ok()?;
    (value == format!(":{number}")).then_some(number)
}

mod server;
use server::Server;

// fence() has drained the protocol queue under a watchdog. There can
// be no other reader between that fence and this single nonblocking peek.
// Any bytes, EOF or errors forbid dispatch. Never drain a stream of events
// after the final login check on the current-thread runtime.
pub(crate) fn idle(socket: &UnixStream) -> bool {
    use rustix::net::{RecvFlags, recv};
    let mut byte = [0u8; 1];
    matches!(
        recv(socket, &mut byte[..], RecvFlags::DONTWAIT | RecvFlags::PEEK),
        Err(rustix::io::Errno::AGAIN)
    )
}

fn same_login_user(peer: u32, local: u32) -> bool {
    local != 0 && local == peer
}

fn socket(number: u16, target: u32) -> Option<(UnixStream, Server)> {
    let addr = SocketAddrUnix::new(format!("/tmp/.X11-unix/X{number}")).ok()?;
    let fd = socket_with(
        AddressFamily::UNIX,
        SocketType::STREAM,
        SocketFlags::CLOEXEC | SocketFlags::NONBLOCK,
        None,
    )
    .ok()?;
    connect(&fd, &addr).ok()?;
    let peer = socket_peercred(&fd).ok()?;
    if !same_login_user(peer.uid.as_raw(), rustix::process::getuid().as_raw()) {
        return None;
    }
    let server = Server::bind(peer.pid.as_raw_nonzero().get(), target)?;
    Some((fd.into(), server))
}

#[derive(PartialEq, Eq)]
struct Drawing {
    base: u32,
    visual: u32,
    child: Option<u32>,
    pos: (i16, i16),
    size: (u16, u16),
}

// GTK4 selects 32-bit ARGB and can create one non-drawing 1x1 InputOnly
// child wholly outside the drawable. Accept no other descendant.
fn drawing(c: &CaptureConnection, window: u32, pid: u32) -> Option<Drawing> {
    focused::check(c, window, pid).ok()?;
    let (base, owner) = focused::owner(c, window).ok()?;
    let [root] = c.setup().roots.as_slice() else {
        return None;
    };
    let tree = c.query_tree(window).ok()?.reply().ok()?;
    let attr = c.get_window_attributes(window).ok()?.reply().ok()?;
    let geo = c.get_geometry(window).ok()?.reply().ok()?;
    if tree.parent != root.root
        || owner != pid
        || attr.class != WindowClass::INPUT_OUTPUT
        || attr.override_redirect
        || attr.map_state != MapState::VIEWABLE
        || geo.border_width != 0
        || geo.depth != 32
    {
        return None;
    }
    let child = match tree.children.as_slice() {
        [] => None,
        &[id] => {
            let info = c.get_window_attributes(id).ok()?.reply().ok()?;
            let pos = c.get_geometry(id).ok()?.reply().ok()?;
            if info.class != WindowClass::INPUT_ONLY
                || (
                    pos.x,
                    pos.y,
                    pos.width,
                    pos.height,
                    pos.border_width,
                    pos.depth,
                ) != (-1, -1, 1, 1, 0, 0)
                || focused::owner(c, id).ok()? != (base, pid)
                || !c.query_tree(id).ok()?.reply().ok()?.children.is_empty()
            {
                return None;
            }
            Some(id)
        }
        _ => return None,
    };
    let stack = c.query_tree(root.root).ok()?.reply().ok()?;
    if stack.children.len() > 256 {
        return None;
    }
    for other in stack.children {
        if window == other {
            continue;
        }
        let attrs = c.get_window_attributes(other).ok()?.reply().ok()?;
        if attrs.map_state != MapState::UNMAPPED && focused::owner(c, other).ok()?.1 == pid {
            return None;
        }
    }
    for kind in [shape::SK::BOUNDING, shape::SK::CLIP, shape::SK::INPUT] {
        let reply = shape::get_rectangles(c, window, kind).ok()?.reply().ok()?;
        let [r] = reply.rectangles.as_slice() else {
            return None;
        };
        if (r.x, r.y, r.width, r.height) != (0, 0, geo.width, geo.height) {
            return None;
        }
    }
    Some(Drawing {
        base,
        visual: attr.visual,
        child,
        pos: (geo.x, geo.y),
        size: (geo.width, geo.height),
    })
}

fn argb(c: &CaptureConnection, visual: u32) -> Option<()> {
    let setup = c.setup();
    let [root] = setup.roots.as_slice() else {
        return None;
    };
    let version = randr::query_version(c, 1, 5).ok()?.reply().ok()?;
    if (version.major_version, version.minor_version) < (1, 5) {
        return None;
    }
    monitor(c)?;
    pixels(c, root, visual)
}

fn monitor(c: &CaptureConnection) -> Option<()> {
    let [root] = c.setup().roots.as_slice() else {
        return None;
    };
    let monitors = randr::get_monitors(c, root.root, true).ok()?.reply().ok()?;
    let [m] = monitors.monitors.as_slice() else {
        return None;
    };
    if (m.x, m.y, m.width, m.height) != (0, 0, root.width_in_pixels, root.height_in_pixels)
        || m.outputs.len() != 1
        || m.outputs[0] == 0
    {
        return None;
    }
    Some(())
}

fn pixels(
    c: &CaptureConnection,
    root: &x11rb::protocol::xproto::Screen,
    visual: u32,
) -> Option<()> {
    let setup = c.setup();
    if setup.image_byte_order != ImageOrder::LSB_FIRST {
        return None;
    }
    let format = setup.pixmap_formats.iter().find(|f| f.depth == 32)?;
    let v = root
        .allowed_depths
        .iter()
        .find(|d| d.depth == 32)?
        .visuals
        .iter()
        .find(|v| v.visual_id == visual)?;
    if format.bits_per_pixel != 32
        || format.scanline_pad != 32
        || v.class != VisualClass::TRUE_COLOR
        || (v.red_mask, v.green_mask, v.blue_mask) != (0xff0000, 0xff00, 0xff)
    {
        return None;
    }
    let info = render::query_pict_formats(c).ok()?.reply().ok()?;
    let [screen] = info.screens.as_slice() else {
        return None;
    };
    let id = screen
        .depths
        .iter()
        .find(|d| d.depth == 32)?
        .visuals
        .iter()
        .find(|v| v.visual == visual)?
        .format;
    let f = info.formats.iter().find(|f| f.id == id)?;
    let d = f.direct;
    (f.type_ == render::PictType::DIRECT
        && f.depth == 32
        && (d.red_shift, d.green_shift, d.blue_shift, d.alpha_shift) == (16, 8, 0, 24)
        && [d.red_mask, d.green_mask, d.blue_mask, d.alpha_mask] == [255; 4])
        .then_some(())
}

pub(crate) struct Source {
    interrupt: UnixStream,
    c: CaptureConnection,
    server: Server,
    window: u32,
    pid: u32,
    drawing: Drawing,
}

fn bounded<T>(
    interrupt: &UnixStream,
    deadline: Instant,
    cancelled: &AtomicBool,
    task: impl FnOnce() -> Option<T>,
) -> Option<T> {
    timed(interrupt, deadline, cancelled, || {
        task().ok_or(io::ErrorKind::PermissionDenied.into())
    })
    .ok()
}

impl Source {
    pub(crate) fn bind(display: u16, pid: u32, deadline: Instant) -> Option<Self> {
        let (socket, server) = socket(display, pid)?;
        let interrupt = socket.try_clone().ok()?;
        let (c, window, drawing) = bounded(
            &interrupt,
            deadline.min(Instant::now() + Duration::from_secs(1)),
            &AtomicBool::new(false),
            || {
                let c = open(socket, 0, (vec![], vec![])).ok()?;
                let [root] = c.setup().roots.as_slice() else {
                    return None;
                };
                let id = c.get_input_focus().ok()?.reply().ok()?.focus;
                if id <= 1 || id == root.root || focused::owner(&c, id).ok()?.1 != pid {
                    return None;
                }
                let structure = EventMask::STRUCTURE_NOTIFY | EventMask::SUBSTRUCTURE_NOTIFY;
                for (w, mask) in [
                    (root.root, EventMask::SUBSTRUCTURE_NOTIFY),
                    (
                        id,
                        structure | EventMask::VISIBILITY_CHANGE | EventMask::FOCUS_CHANGE,
                    ),
                ] {
                    c.change_window_attributes(
                        w,
                        &ChangeWindowAttributesAux::new().event_mask(mask),
                    )
                    .ok()?
                    .check()
                    .ok()?;
                }
                let view = drawing(&c, id, pid)?;
                argb(&c, view.visual)?;
                shape::select_input(&c, id, true).ok()?.check().ok()?;
                let mask = randr::NotifyMask::SCREEN_CHANGE
                    | randr::NotifyMask::OUTPUT_CHANGE
                    | randr::NotifyMask::CRTC_CHANGE
                    | randr::NotifyMask::RESOURCE_CHANGE;
                randr::select_input(&c, root.root, mask)
                    .ok()?
                    .check()
                    .ok()?;
                monitor(&c)?;
                composite::query_version(&c, 0, 4).ok()?.reply().ok()?;
                Some((c, id, view))
            },
        )?;
        Some(Self {
            interrupt,
            c,
            server,
            window,
            pid,
            drawing,
        })
    }

    pub(crate) fn size(&self) -> (u32, u32) {
        let (w, h) = self.drawing.size;
        (w.into(), h.into())
    }

    // Keep the original event queue alive from selection through one input.
    // A change and restoration of focus or geometry also retires the point.
    fn fence(&self) -> Option<()> {
        let focus = self.c.get_input_focus().ok()?.reply().ok()?.focus;
        (focus == self.window && self.c.poll_for_event().ok()?.is_none() && self.server.live())
            .then_some(())
    }

    fn present(&self) -> Option<()> {
        self.fence()?;
        monitor(&self.c)?;
        (drawing(&self.c, self.window, self.pid)? == self.drawing).then_some(())?;
        self.fence()
    }

    // After the last login reply only poll already arriving events.
    // Do not let an X round trip starve the login signal reader.
    pub(crate) fn quiet(&self) -> bool {
        self.server.live() && self.c.stream().between_packets() && idle(&self.interrupt)
    }

    pub(crate) fn current(&self, end: Instant) -> bool {
        bounded(
            &self.interrupt,
            end.min(Instant::now() + Duration::from_millis(200)),
            &AtomicBool::new(false),
            || self.present(),
        )
        .is_some()
    }

    pub(crate) fn capture(
        &self,
        end: Instant,
        cancelled: &AtomicBool,
        approved: impl Fn() -> bool,
        interactive: impl FnOnce(Instant) -> bool,
    ) -> Option<Vec<u8>> {
        bounded(&self.interrupt, end, cancelled, || {
            let c = &self.c;
            let (w, h) = self.size();
            let len = (w as usize).checked_mul(h as usize)?.checked_mul(4)?;
            if len > 16_000_000 || !approved() {
                return None;
            }
            self.present()?;
            composite::redirect_window(c, self.window, composite::Redirect::AUTOMATIC)
                .ok()?
                .check()
                .ok()?;
            let pixmap = c.generate_id().ok()?;
            composite::name_window_pixmap(c, self.window, pixmap)
                .ok()?
                .check()
                .ok()?;
            let geo = c.get_geometry(pixmap).ok()?.reply().ok()?;
            if geo.depth != 32 || (geo.width, geo.height) != self.drawing.size {
                return None;
            }
            let last = end.min(Instant::now() + Duration::from_millis(250));
            self.present()?;
            if !approved() || Instant::now() >= last {
                return None;
            }
            self.fence()?;
            if !interactive(last)
                || !self.quiet()
                || Instant::now() >= last
                || cancelled.load(Ordering::Acquire)
            {
                return None;
            }
            c.stream().limit_payload(len);
            let mut reply = c
                .get_image(
                    ImageFormat::Z_PIXMAP,
                    pixmap,
                    0,
                    0,
                    geo.width,
                    geo.height,
                    u32::MAX,
                )
                .ok()?
                .reply()
                .ok()?;
            c.stream().limit_payload(METADATA_LIMIT);
            c.free_pixmap(pixmap).ok()?.check().ok()?;
            composite::unredirect_window(c, self.window, composite::Redirect::AUTOMATIC)
                .ok()?
                .check()
                .ok()?;
            if reply.depth != 32 || reply.data.len() != len || !approved() {
                return None;
            }
            self.present()?;
            for pixel in reply.data.as_chunks_mut::<4>().0 {
                if pixel[3] != 255 {
                    return None;
                }
                pixel.swap(0, 2);
            }
            Some(reply.data)
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn refuse_pending_or_closed_stream_without_consuming_a_byte() {
        use std::io::{Read, Write};
        let (mut client, mut server) = UnixStream::pair().unwrap();
        assert!(idle(&client));
        server.write_all(&[1]).unwrap();
        assert!(!idle(&client));
        assert!(!idle(&client));
        let mut byte = [0u8; 1];
        client.read_exact(&mut byte).unwrap();
        assert_eq!(byte, [1]);
        assert!(idle(&client));
        drop(server);
        assert!(!idle(&client));
    }

    #[test]
    fn only_a_non_root_server_running_as_the_same_user() {
        assert!(same_login_user(1000, 1000));
        for (peer, local) in [(1001, 1000), (0, 1000), (0, 0), (1000, 0)] {
            assert!(!same_login_user(peer, local));
        }
    }

    #[test]
    fn conflicting_session_metadata_vetoes_even_a_valid_x11_address() {
        let address = |key: &str| match key {
            "DISPLAY" => Some(":37".into()),
            _ => None,
        };
        assert_eq!(local_display(address), None);
        for kind in ["x11", "wayland", "", "tty", "X11", "unknown"] {
            let session = |key: &str| match key {
                "XDG_SESSION_TYPE" => Some(kind.into()),
                _ => address(key),
            };
            assert_eq!(local_display(session), (kind == "x11").then_some(37));
            for indicator in ["WAYLAND_DISPLAY", "WAYLAND_SOCKET", "SWAYSOCK"] {
                assert!(
                    local_display(|key| {
                        if key == indicator {
                            Some("".into())
                        } else {
                            session(key)
                        }
                    })
                    .is_none()
                );
            }
        }
    }

    #[test]
    fn only_a_canonical_local_screen_zero_server() {
        assert_eq!(parse(":37"), Some(37));
        for s in [
            "", ":", ":01", ":-1", ":+1", ":37.0", "host:37", "unix:37", "/tmp/X37", ":65536",
            ":1\n",
        ] {
            assert!(parse(s).is_none());
        }
    }

    #[test]
    fn x11_visual_reads_only_the_original_display_signals() {
        let data: serde_json::Value =
            serde_json::from_str(include_str!("../../actions/vectors/x11.json")).unwrap();
        assert_eq!(data["fixtures_only"], true);
        for row in data["display"].as_array().unwrap() {
            let number = local_display(|key| {
                assert!(matches!(
                    key,
                    "XDG_SESSION_TYPE"
                        | "DISPLAY"
                        | "WAYLAND_DISPLAY"
                        | "WAYLAND_SOCKET"
                        | "SWAYSOCK"
                ));
                row["env"].get(key).map(|v| v.as_str().unwrap().into())
            });
            assert_eq!(serde_json::json!(number), row["number"], "{}", row["id"]);
        }
    }
}
