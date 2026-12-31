//! A strict XComposite qualification path. Only the server identifies the
//! local resource owner. Ignore client-supplied window properties.
use super::CaptureConnection;
use std::{io, io::ErrorKind};
use x11rb::connection::Connection;
use x11rb::protocol::{
    res::{self, ClientIdMask, ClientIdSpec},
    xproto::{ConnectionExt, MapState, Window},
};

fn unique_owner(window: Window, clients: &[res::Client]) -> Option<u32> {
    let mut candidates = clients.iter().filter(|c| {
        c.resource_base != 0 && c.resource_mask != 0 && window & !c.resource_mask == c.resource_base
    });
    let base = candidates.next()?.resource_base;
    candidates.next().is_none().then_some(base)
}

fn local_pid(base: u32, ids: &[res::ClientIdValue]) -> Option<u32> {
    let [id] = ids else {
        return None;
    };
    let [pid] = *id.value.as_slice() else {
        return None;
    };
    (id.spec.client == base
        && id.spec.mask == ClientIdMask::LOCAL_CLIENT_PID
        && (1..=i32::MAX as u32).contains(&pid))
    .then_some(pid)
}

pub(super) fn owner(c: &CaptureConnection, window: Window) -> io::Result<(u32, u32)> {
    let deny = ErrorKind::PermissionDenied;
    let reply = res::query_version(c, 1, 2)
        .map_err(io::Error::other)?
        .reply()
        .map_err(io::Error::other)?;
    if reply.server_major != 1 || reply.server_minor < 2 {
        return Err(ErrorKind::Unsupported.into());
    }
    let clients = res::query_clients(c)
        .map_err(io::Error::other)?
        .reply()
        .map_err(io::Error::other)?;
    let base = unique_owner(window, &clients.clients).ok_or(deny)?;
    let spec = ClientIdSpec {
        client: window,
        mask: ClientIdMask::LOCAL_CLIENT_PID,
    };
    let ids = res::query_client_ids(c, &[spec])
        .map_err(io::Error::other)?
        .reply()
        .map_err(io::Error::other)?;
    Ok((base, local_pid(base, &ids.ids).ok_or(deny)?))
}

pub(super) fn check(c: &CaptureConnection, window: Window, selected: u32) -> io::Result<()> {
    let deny = ErrorKind::PermissionDenied;
    if owner(c, window)?.1 != selected {
        return Err(deny.into());
    }
    // Only direct leaf children qualify at inventory. Require the selected
    // drawable to stay topmost among mapped windows, including InputOnly.
    let geometry = c
        .get_geometry(window)
        .map_err(io::Error::other)?
        .reply()
        .map_err(io::Error::other)?;
    let root = c
        .setup()
        .roots
        .iter()
        .find(|r| r.root == geometry.root)
        .ok_or(deny)?;
    if geometry.x < 0
        || geometry.y < 0
        || i32::from(geometry.x) + i32::from(geometry.width) > i32::from(root.width_in_pixels)
        || i32::from(geometry.y) + i32::from(geometry.height) > i32::from(root.height_in_pixels)
    {
        return Err(deny.into());
    }
    let stack = c
        .query_tree(geometry.root)
        .map_err(io::Error::other)?
        .reply()
        .map_err(io::Error::other)?;
    if stack.children.len() > 256 {
        return Err(deny.into());
    }
    let position = stack
        .children
        .iter()
        .position(|w| *w == window)
        .ok_or(deny)?;
    for &other in &stack.children[position + 1..] {
        let attrs = c
            .get_window_attributes(other)
            .map_err(io::Error::other)?
            .reply()
            .map_err(io::Error::other)?;
        if attrs.map_state != MapState::UNMAPPED {
            return Err(deny.into());
        }
    }
    let focus = c
        .get_input_focus()
        .map_err(io::Error::other)?
        .reply()
        .map_err(io::Error::other)?;
    if focus.focus != window {
        return Err(deny.into());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn require_one_resource_range_and_one_pid_for_that_client() {
        let client = res::Client {
            resource_base: 0x200000,
            resource_mask: 0x1fffff,
        };
        let window = 0x20000a;
        assert_eq!(unique_owner(window, &[client]), Some(client.resource_base));
        assert!(unique_owner(window, &[]).is_none());
        assert!(unique_owner(window, &[client, client]).is_none());
        assert!(unique_owner(0x40000a, &[client]).is_none());
        let base = client.resource_base;
        let id = res::ClientIdValue {
            spec: ClientIdSpec {
                client: base,
                mask: ClientIdMask::LOCAL_CLIENT_PID,
            },
            value: vec![19],
        };
        assert_eq!(local_pid(base, std::slice::from_ref(&id)), Some(19));
        assert!(local_pid(window, std::slice::from_ref(&id)).is_none());
        assert!(local_pid(base, &[id.clone(), id.clone()]).is_none());
        for value in [vec![], vec![0], vec![u32::MAX], vec![19, 19]] {
            assert!(
                local_pid(
                    base,
                    &[res::ClientIdValue {
                        value,
                        ..id.clone()
                    }]
                )
                .is_none()
            );
        }
        let mut other = id;
        other.spec.mask = ClientIdMask::CLIENT_XID;
        assert!(local_pid(base, &[other]).is_none());
    }
}
