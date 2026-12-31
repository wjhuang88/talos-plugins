//! One connection, one ext-foreign-toplevel handle, one memory-only
//! ext-image-copy frame. No output source, cursor, virtual seat or retries.
use super::tree::Window;
use handle::ExtForeignToplevelHandleV1 as Handle;
use list::ExtForeignToplevelListV1 as List;
use manager::ExtImageCopyCaptureManagerV1 as Copies;
use rustix::fs::{MemfdFlags, SealFlags, fcntl_add_seals, memfd_create};
use std::{
    fs::File,
    os::{
        fd::AsFd,
        unix::{fs::FileExt, net::UnixStream},
    },
};
use wayland_client::{
    Connection, Dispatch, Proxy, QueueHandle, WEnum, delegate_noop, event_created_child,
    protocol::{
        wl_buffer::WlBuffer,
        wl_output::Transform,
        wl_registry,
        wl_shm::{Format, WlShm},
        wl_shm_pool::WlShmPool,
    },
};
use wayland_protocols::ext::{
    foreign_toplevel_list::v1::client::{
        ext_foreign_toplevel_handle_v1 as handle, ext_foreign_toplevel_list_v1 as list,
    },
    image_capture_source::v1::client::{
        ext_foreign_toplevel_image_capture_source_manager_v1::ExtForeignToplevelImageCaptureSourceManagerV1 as Sources,
        ext_image_capture_source_v1::ExtImageCaptureSourceV1 as Source,
    },
    image_copy_capture::v1::client::{
        ext_image_copy_capture_frame_v1 as frame, ext_image_copy_capture_manager_v1 as manager,
        ext_image_copy_capture_session_v1 as session,
    },
};

#[derive(Default)]
struct State {
    shm: Option<WlShm>,
    list: Option<List>,
    sources: Option<Sources>,
    copies: Option<Copies>,
    target: Option<Handle>,
    identifier: Option<String>,
    identified: bool,
    size: Option<(u32, u32)>,
    format: Option<Format>,
    configured: bool,
    transformed: bool,
    damaged: bool,
    timed: bool,
    ready: bool,
    invalid: bool,
}

delegate_noop!(State: ignore WlShm);
delegate_noop!(State: ignore WlShmPool);
delegate_noop!(State: ignore WlBuffer);
delegate_noop!(State: ignore Copies);
delegate_noop!(State: ignore Sources);
delegate_noop!(State: ignore Source);

impl Dispatch<wl_registry::WlRegistry, ()> for State {
    fn event(
        state: &mut Self,
        reg: &wl_registry::WlRegistry,
        event: wl_registry::Event,
        _: &(),
        _: &Connection,
        q: &QueueHandle<Self>,
    ) {
        let wl_registry::Event::Global {
            name,
            interface,
            version,
        } = event
        else {
            state.invalid = true;
            return;
        };
        if version == 0 || state.identified {
            state.invalid = true;
            return;
        }
        if interface == WlShm::interface().name {
            state.invalid |= state.shm.replace(reg.bind(name, 1, q, ())).is_some();
        } else if interface == List::interface().name {
            state.invalid |= state.list.replace(reg.bind(name, 1, q, ())).is_some();
        } else if interface == Sources::interface().name {
            state.invalid |= state.sources.replace(reg.bind(name, 1, q, ())).is_some();
        } else if interface == Copies::interface().name {
            state.invalid |= state.copies.replace(reg.bind(name, 1, q, ())).is_some();
        }
    }
}

impl Dispatch<List, ()> for State {
    event_created_child!(State,List,[list::EVT_TOPLEVEL_OPCODE => (Handle,())]);
    fn event(
        state: &mut Self,
        _: &List,
        event: list::Event,
        _: &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        match event {
            list::Event::Toplevel { toplevel } if state.target.is_none() => {
                state.target = Some(toplevel)
            }
            _ => state.invalid = true,
        }
    }
}

impl Dispatch<Handle, ()> for State {
    fn event(
        state: &mut Self,
        handle: &Handle,
        event: handle::Event,
        _: &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        if state.identified || state.target.as_ref() != Some(handle) {
            state.invalid = true;
            return;
        }
        match event {
            handle::Event::Identifier { identifier }
                if state.identifier.is_none() && super::tree::valid(&identifier) =>
            {
                state.identifier = Some(identifier)
            }
            handle::Event::Title { .. } | handle::Event::AppId { .. } => {}
            handle::Event::Done if state.identifier.is_some() => state.identified = true,
            _ => state.invalid = true,
        }
    }
}

impl Dispatch<session::ExtImageCopyCaptureSessionV1, ()> for State {
    fn event(
        state: &mut Self,
        _: &session::ExtImageCopyCaptureSessionV1,
        event: session::Event,
        _: &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        if state.configured {
            state.invalid = true;
            return;
        }
        match event {
            session::Event::BufferSize { width, height } if state.size.is_none() => {
                state.size = Some((width, height))
            }
            session::Event::ShmFormat {
                format: WEnum::Value(fmt @ (Format::Xrgb8888 | Format::Argb8888)),
            } => state.format = Some(fmt),
            session::Event::ShmFormat { .. }
            | session::Event::DmabufDevice { .. }
            | session::Event::DmabufFormat { .. } => {}
            session::Event::Done if state.size.is_some() && state.format.is_some() => {
                state.configured = true
            }
            _ => state.invalid = true,
        }
    }
}

impl State {
    fn notice(&mut self, event: frame::Event) {
        if self.ready || !self.configured {
            self.invalid = true;
            return;
        }
        match event {
            frame::Event::Transform {
                transform: WEnum::Value(Transform::Normal),
            } if !self.transformed => self.transformed = true,
            frame::Event::Damage {
                x: 0,
                y: 0,
                width,
                height,
            } if !self.damaged
                && width > 0
                && height > 0
                && self.size == Some((width as u32, height as u32)) =>
            {
                self.damaged = true
            }
            frame::Event::PresentationTime { tv_nsec, .. }
                if !self.timed && tv_nsec < 1_000_000_000 =>
            {
                self.timed = true
            }
            frame::Event::Ready if self.transformed && self.damaged && self.timed => {
                self.ready = true
            }
            _ => self.invalid = true,
        }
    }
}

impl Dispatch<frame::ExtImageCopyCaptureFrameV1, ()> for State {
    fn event(
        state: &mut Self,
        _: &frame::ExtImageCopyCaptureFrameV1,
        event: frame::Event,
        _: &(),
        _: &Connection,
        _: &QueueHandle<Self>,
    ) {
        state.notice(event);
    }
}

fn rgba(bytes: &mut [u8], format: Format) -> Option<()> {
    if !bytes.len().is_multiple_of(4) || bytes.is_empty() {
        return None;
    }
    for pixel in bytes.as_chunks_mut::<4>().0 {
        match format {
            Format::Argb8888 if pixel[3] == 255 => {}
            Format::Xrgb8888 => pixel[3] = 255,
            _ => return None,
        }
        pixel.swap(0, 2);
    }
    Some(())
}

pub(super) fn capture(
    socket: UnixStream,
    window: &Window,
    approved: impl Fn() -> bool,
) -> Option<Vec<u8>> {
    let connection = Connection::from_socket(socket).ok()?;
    let mut queue = connection.new_event_queue::<State>();
    let q = queue.handle();
    let mut state = State::default();
    let _registry = connection.display().get_registry(&q, ());
    queue.roundtrip(&mut state).ok()?;
    queue.roundtrip(&mut state).ok()?;
    if state.invalid
        || !state.identified
        || state.identifier.as_ref() != Some(&window.handle)
        || !approved()
    {
        return None;
    }
    let source = state
        .sources
        .as_ref()?
        .create_source(state.target.as_ref()?, &q, ());
    let session = state
        .copies
        .as_ref()?
        .create_session(&source, manager::Options::empty(), &q, ());
    while !state.configured && !state.invalid {
        queue.blocking_dispatch(&mut state).ok()?;
    }
    let (w, h) = window.size();
    if state.invalid || state.size != Some((w, h)) {
        return None;
    }
    let format = state.format?;
    let length = w.checked_mul(h)?.checked_mul(4)?;
    if !(4..=16_000_000).contains(&length) {
        return None;
    }
    let memory = File::from(
        memfd_create(
            c"talos-frame",
            MemfdFlags::CLOEXEC | MemfdFlags::ALLOW_SEALING,
        )
        .ok()?,
    );
    memory.set_len(length.into()).ok()?;
    fcntl_add_seals(
        &memory,
        SealFlags::GROW | SealFlags::SHRINK | SealFlags::SEAL,
    )
    .ok()?;
    let pool = state
        .shm
        .as_ref()?
        .create_pool(memory.as_fd(), length as i32, &q, ());
    let buffer = pool.create_buffer(0, w as i32, h as i32, w as i32 * 4, format, &q, ());
    pool.destroy();
    let frame = session.create_frame(&q, ());
    frame.attach_buffer(&buffer);
    frame.damage_buffer(0, 0, w as i32, h as i32);
    queue.roundtrip(&mut state).ok()?;
    if state.invalid || !approved() {
        return None;
    }
    frame.capture();
    while !state.ready && !state.invalid {
        queue.blocking_dispatch(&mut state).ok()?;
    }
    frame.destroy();
    queue.roundtrip(&mut state).ok()?;
    if state.invalid || !approved() {
        return None;
    }
    let mut bytes = vec![0; length as usize];
    memory.read_exact_at(&mut bytes, 0).ok()?;
    rgba(&mut bytes, format)?;
    Some(bytes)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reject_partial_transformed_or_incomplete_frames() {
        for event in [
            frame::Event::Damage {
                x: 0,
                y: 0,
                width: 2,
                height: 1,
            },
            frame::Event::Transform {
                transform: WEnum::Value(Transform::_90),
            },
            frame::Event::Ready,
            frame::Event::PresentationTime {
                tv_sec_hi: 0,
                tv_sec_lo: 0,
                tv_nsec: 1_000_000_000,
            },
        ] {
            let mut s = State {
                size: Some((2, 2)),
                configured: true,
                ..State::default()
            };
            s.notice(event);
            assert!(s.invalid && !s.ready);
        }
    }
    #[test]
    fn require_opaque_complete_native_pixels() {
        let mut rgba1 = [52, 30, 1, 255, 50, 30, 2, 255];
        rgba(&mut rgba1, Format::Argb8888).unwrap();
        assert_eq!(rgba1, [1, 30, 52, 255, 2, 30, 50, 255]);
        assert_eq!(rgba(&mut [0, 0, 0, 127], Format::Argb8888), None);
        assert_eq!(rgba(&mut [0, 0, 0], Format::Xrgb8888), None);
        assert_eq!(rgba(&mut [0, 0, 0, 0], Format::Xrgb8888), Some(()));
    }
}
