//! Sway GET_TREE. Never use titles, app IDs, or guessed rectangle matches
//! to select pixels. Accept only a single currently visible native toplevel
//! in the isolated compositor. An IPC subscription watches the whole binding.
use serde::Deserialize;
use std::{
    collections::HashSet,
    io::{Read, Write},
    os::unix::net::UnixStream,
};

#[derive(Deserialize, Clone, PartialEq, Eq)]
struct Box2D {
    x: i32,
    y: i32,
    width: u32,
    height: u32,
}

#[derive(Deserialize)]
struct Node {
    id: u64,
    pid: Option<u32>,
    shell: Option<String>,
    foreign_toplevel_identifier: Option<String>,
    focused: bool,
    visible: Option<bool>,
    rect: Box2D,
    window_rect: Box2D,
    nodes: Vec<Node>,
    floating_nodes: Vec<Node>,
}

#[derive(PartialEq, Eq)]
pub(super) struct Window {
    id: u64,
    rect: Box2D,
    pub(super) handle: String,
}

pub(super) fn valid(id: &str) -> bool {
    (1..=32).contains(&id.len()) && id.bytes().all(|b| b.is_ascii_graphic())
}

impl Window {
    pub(super) fn size(&self) -> (u32, u32) {
        (self.rect.width, self.rect.height)
    }

    fn select(root: Node, pid: u32) -> Option<Self> {
        let mut nodes = vec![root];
        let mut ids = HashSet::new();
        let mut selected = None;
        while let Some(node) = nodes.pop() {
            if ids.len() == 128 || !ids.insert(node.id) {
                return None;
            }
            if node.pid.is_none() {
                if node.focused
                    || node.shell.is_some()
                    || node.foreign_toplevel_identifier.is_some()
                {
                    return None;
                }
                nodes.extend(node.nodes);
                nodes.extend(node.floating_nodes);
                continue;
            }
            // Require an empty second seat. Neither an unfocused sibling
            // nor an identically named background client is a valid match.
            if selected.is_some()
                || node.pid != Some(pid)
                || !node.focused
                || node.visible != Some(true)
                || node.shell.as_deref() != Some("xdg_shell")
                || !node.nodes.is_empty()
                || !node.floating_nodes.is_empty()
            {
                return None;
            }
            let handle = node.foreign_toplevel_identifier?;
            let Box2D {
                x,
                y,
                width,
                height,
            } = node.rect;
            if !valid(&handle)
                || x < 0
                || y < 0
                || !(1..=2048).contains(&width)
                || !(1..=2048).contains(&height)
                || width * height > 4_000_000
                || node.window_rect
                    != (Box2D {
                        x: 0,
                        y: 0,
                        width,
                        height,
                    })
            {
                return None;
            }
            selected = Some(Self {
                id: node.id,
                rect: node.rect,
                handle,
            });
        }
        selected
    }

    pub(super) fn read(socket: &UnixStream, pid: u32) -> Option<Self> {
        let bytes = query(socket, 4, b"")?;
        Self::select(serde_json::from_slice(&bytes).ok()?, pid)
    }
}

fn query(mut socket: &UnixStream, kind: u32, body: &[u8]) -> Option<Vec<u8>> {
    let mut request = b"i3-ipc".to_vec();
    request.extend((body.len() as u32).to_ne_bytes());
    request.extend(kind.to_ne_bytes());
    request.extend(body);
    socket.write_all(&request).ok()?;
    let mut header = [0; 14];
    socket.read_exact(&mut header).ok()?;
    let size = u32::from_ne_bytes(header[6..10].try_into().ok()?) as usize;
    // An asynchronous event, even between unchanged trees, invalidates
    // the source. Never drain it and proceed with the next reply.
    if &header[..6] != b"i3-ipc"
        || header[10..] != kind.to_ne_bytes()
        || !(1..=65536).contains(&size)
    {
        return None;
    }
    let mut data = vec![0; size];
    socket.read_exact(&mut data).ok()?;
    Some(data)
}

pub(super) fn subscribe(socket: &UnixStream) -> Option<()> {
    #[derive(Deserialize)]
    #[serde(deny_unknown_fields)]
    struct Receipt {
        success: bool,
    }
    let data = query(
        socket,
        2,
        br#"["window","workspace","output","shutdown","mode"]"#,
    )?;
    serde_json::from_slice::<Receipt>(&data)
        .ok()?
        .success
        .then_some(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::{Value, json};

    fn surface() -> Value {
        let rect = json!({"x":0,"y":0,"width":300,"height":240});
        json!({"id":12,"pid":141,"focused":true,"visible":true,"shell":"xdg_shell",
               "foreign_toplevel_identifier":"Aa1","rect":rect,"window_rect":rect,"nodes":[],"floating_nodes":[]})
    }

    #[test]
    fn only_an_exact_focused_undecorated_window_matches() {
        let select = |v| Window::select(serde_json::from_value(v).unwrap(), 141);
        assert_eq!(select(surface()).unwrap().size(), (300, 240));
        for (field, bad) in [
            ("pid", json!(142)),
            ("focused", json!(false)),
            ("visible", json!(false)),
            ("shell", json!("xwayland")),
            ("foreign_toplevel_identifier", json!("")),
            ("foreign_toplevel_identifier", json!("b c")),
            ("foreign_toplevel_identifier", json!("a".repeat(33))),
            ("nodes", json!([surface()])),
            ("floating_nodes", json!([surface()])),
            ("window_rect", json!({"x":1,"y":0,"width":300,"height":240})),
        ] {
            let mut value = surface();
            value[field] = bad;
            assert!(select(value).is_none(), "{field}");
        }
    }

    #[test]
    fn subscription_rejects_events_and_unbounded_trees() {
        for (kind, len) in [(4_u32, 0_u32), (4, 65537), (0x80000003, 10)] {
            let (a, mut b) = UnixStream::pair().unwrap();
            b.write_all(b"i3-ipc").unwrap();
            b.write_all(&len.to_ne_bytes()).unwrap();
            b.write_all(&kind.to_ne_bytes()).unwrap();
            b.shutdown(std::net::Shutdown::Write).unwrap();
            assert!(Window::read(&a, 141).is_none());
        }
    }
}
