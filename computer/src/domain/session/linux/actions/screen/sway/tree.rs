//! Sway GET_TREE. Never use titles, app IDs, or guessed rectangle matches
//! to select pixels. Accept only a single currently visible native toplevel
//! in the isolated compositor. An IPC subscription watches the whole binding.
use serde::Deserialize;
use std::{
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
    #[serde(rename = "type")]
    kind: String,
    name: Option<String>,
    active: Option<bool>,
    power: Option<bool>,
    scale: Option<f64>,
    transform: Option<String>,
    talos_scene_v2: Option<u64>,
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
    generation: u64,
    output: (u64, Box2D),
}

pub(super) fn valid(id: &str) -> bool {
    (1..=32).contains(&id.len()) && id.bytes().all(|b| b.is_ascii_graphic())
}

impl Box2D {
    fn contains(&self, inner: &Self) -> bool {
        fn axis(a: i32, w: u32, b: i32, size: u32) -> Option<bool> {
            let end = a.checked_add(w.try_into().ok()?)?;
            let right = b.checked_add(size.try_into().ok()?)?;
            Some(a <= b && right <= end)
        }
        axis(self.x, self.width, inner.x, inner.width) == Some(true)
            && axis(self.y, self.height, inner.y, inner.height) == Some(true)
    }
}

impl Node {
    fn branch(&self, kind: &str) -> bool {
        self.kind == kind
            && !self.focused
            && self.pid.is_none()
            && self.shell.is_none()
            && self.foreign_toplevel_identifier.is_none()
            && self.talos_scene_v2.is_none()
    }

    fn scratch(&self) -> bool {
        let [workspace] = &self.nodes[..] else {
            return false;
        };
        self.branch("output")
            && self.name.as_deref() == Some("__i3")
            && self.id == i32::MAX as u64
            && self.active.is_none()
            && self.power.is_none()
            && self.floating_nodes.is_empty()
            && workspace.branch("workspace")
            && workspace.name.as_deref() == Some("__i3_scratch")
            && workspace.id == self.id - 1
            && workspace.nodes.is_empty()
            && workspace.floating_nodes.is_empty()
    }
}

impl Window {
    pub(super) fn size(&self) -> (u32, u32) {
        (self.rect.width, self.rect.height)
    }

    fn select(root: Node, pid: u32) -> Option<Self> {
        // Private compositor only. Sway also reports its virtual
        // scratchpad as an output. It must be exactly the empty sentinel.
        if !root.branch("root") || !root.floating_nodes.is_empty() {
            return None;
        }
        let [first, second] = &root.nodes[..] else {
            return None;
        };
        let output = match (first.scratch(), second.scratch()) {
            (true, false) => second,
            (false, true) => first,
            _ => return None,
        };
        if !output.branch("output")
            || output.active != Some(true)
            || output.power != Some(true)
            || output.scale != Some(1.0)
            || output.transform.as_deref() != Some("normal")
            || output.rect != root.rect
            || !output.floating_nodes.is_empty()
        {
            return None;
        }
        let [workspace] = &output.nodes[..] else {
            return None;
        };
        if !workspace.branch("workspace") {
            return None;
        }
        let node = match (&workspace.nodes[..], &workspace.floating_nodes[..]) {
            ([n], []) if n.kind == "con" => n,
            ([], [n]) if n.kind == "floating_con" => n,
            _ => return None,
        };
        let ids = [root.id, output.id, workspace.id, node.id];
        if ids
            .iter()
            .enumerate()
            .any(|(i, id)| !(1..(i32::MAX as u64 - 1)).contains(id) || ids[..i].contains(id))
            || node.pid != Some(pid)
            || !node.focused
            || node.visible != Some(true)
            || node.shell.as_deref() != Some("xdg_shell")
            || !node.nodes.is_empty()
            || !node.floating_nodes.is_empty()
            || !output.rect.contains(&node.rect)
            || !workspace.rect.contains(&node.rect)
        {
            return None;
        }
        // GET_TREE by itself cannot prove that no non-focusing surface
        // obscures the target. The compositor must check both scenes.
        let generation = node.talos_scene_v2?;
        let handle = node.foreign_toplevel_identifier.as_ref()?;
        let Box2D {
            x,
            y,
            width,
            height,
        } = node.rect;
        if !(1..=i64::MAX as u64).contains(&generation)
            || !valid(handle)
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
        Some(Self {
            id: node.id,
            rect: node.rect.clone(),
            handle: handle.clone(),
            generation,
            output: (output.id, output.rect.clone()),
        })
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
        br#"["window","workspace","output","shutdown","mode","talos_scene_v2"]"#,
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
        json!({"id":12,"type":"floating_con","talos_scene_v2":2,"pid":141,"focused":true,"visible":true,"shell":"xdg_shell",
               "foreign_toplevel_identifier":"Aa1","rect":rect,"window_rect":rect,"nodes":[],"floating_nodes":[]})
    }

    fn scene(view: Value) -> Value {
        let rect = json!({"x":0,"y":0,"width":1024,"height":768});
        let branch = |id, kind, name| {
            json!({"id":id,"type":kind,"name":name,
            "focused":false,"rect":rect,"window_rect":rect,"nodes":[],"floating_nodes":[]})
        };
        let mut root = branch(1, "root", "root");
        let mut scratch = branch(i32::MAX, "output", "__i3");
        scratch["nodes"] = json!([branch(i32::MAX - 1, "workspace", "__i3_scratch")]);
        let mut output = branch(3, "output", "Test");
        output["power"] = json!(true);
        output["active"] = json!(true);
        output["transform"] = json!("normal");
        output["scale"] = json!(1.0);
        let mut workspace = branch(4, "workspace", "1");
        workspace["floating_nodes"] = json!([view]);
        output["nodes"] = json!([workspace]);
        root["nodes"] = json!([scratch, output]);
        root
    }

    fn read(scene: Value) -> Option<Window> {
        Window::select(serde_json::from_value(scene).ok()?, 141)
    }

    #[test]
    fn require_one_powered_untransformed_output_and_fresh_scene_proof() {
        let original = read(scene(surface())).unwrap();
        let mut newer = surface();
        newer["talos_scene_v2"] = json!(3);
        assert!(read(scene(newer)).unwrap() != original);
        for (name, value) in [
            ("power", json!(false)),
            ("active", json!(false)),
            ("scale", json!(1.25)),
            ("transform", json!("90")),
            ("id", json!(12)),
        ] {
            let mut bad = scene(surface());
            bad["nodes"][1][name] = value;
            assert!(read(bad).is_none(), "{name}");
        }
        let mut extra = scene(surface());
        let other = extra["nodes"][1].clone();
        extra["nodes"].as_array_mut().unwrap().push(other);
        assert!(read(extra).is_none());
        let mut scratch = scene(surface());
        scratch["nodes"][0]["nodes"][0]["floating_nodes"] = json!([surface()]);
        assert!(read(scratch).is_none());
        for (x, y) in [(900, 680), (725, 0), (0, 529), (i32::MAX, 0), (0, -1)] {
            let mut bad = surface();
            bad["rect"]["x"] = json!(x);
            bad["rect"]["y"] = json!(y);
            assert!(read(scene(bad)).is_none());
        }
        let mut unguarded = surface();
        unguarded.as_object_mut().unwrap().remove("talos_scene_v2");
        assert!(read(scene(unguarded.clone())).is_none());
        // The first experimental revision lacked native lock events.
        unguarded["talos_scene_v1"] = json!(2);
        assert!(read(scene(unguarded)).is_none());
    }

    #[test]
    fn only_an_exact_focused_undecorated_window_matches() {
        let select = |v| read(scene(v));
        assert_eq!(select(surface()).unwrap().size(), (300, 240));
        for (field, bad) in [
            ("talos_scene_v2", json!(null)),
            ("talos_scene_v2", json!(0)),
            ("talos_scene_v2", json!(u64::MAX)),
            ("talos_scene_v2", json!(true)),
            ("talos_scene_v2", json!("2")),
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
