use super::{
    DesktopBus, Gesture, Node,
    keys::Keys,
    tree::{ACTION, EDIT, Item, Kind},
    values::{Cursor, Range, VALUE},
};
use crate::domain::session::actions::{Role, input::Key, pixels::Region};
use zbus::Proxy;

#[derive(PartialEq)]
pub(super) struct Widget {
    pub(super) item: Item,
    cursor: Option<Cursor>,
    keys: Option<Keys>,
    range: Option<Range>,
}

impl Widget {
    pub(super) async fn read(
        bus: &DesktopBus,
        window: &Node,
        live: &impl Fn() -> bool,
    ) -> Option<Vec<Self>> {
        let mut widgets = Vec::new();
        for item in bus.visual(window, live).await? {
            live().then_some(())?;
            let node = &item.handle.node;
            let (cursor, keys, range) = match &item.kind {
                Kind::Control(Role::Edit) if node.focused() => (
                    Some(Cursor::read(bus, node).await?),
                    Keys::read(bus, window, &item.handle.panel).await,
                    None,
                ),
                Kind::Control(_) => (None, None, None),
                Kind::Scrollbar { .. } => (None, None, Some(Range::read(bus, node).await?)),
            };
            widgets.push(Self {
                item,
                cursor,
                keys,
                range,
            });
        }
        live().then_some(widgets)
    }

    pub(super) fn region(&self) -> (Region<'_>, Option<[u32; 4]>) {
        let region = match &self.item.kind {
            Kind::Control(role) => Region::Control(role),
            Kind::Scrollbar { .. } => Region::Scrollbar,
        };
        (region, self.item.handle.node.bounds())
    }

    pub(super) async fn prepare<'a>(
        &'a self,
        bus: &'a DesktopBus,
        gesture: Gesture<'a>,
    ) -> Option<(Proxy<'a>, Delivery<'a>)> {
        let handle = &self.item.handle;
        let (path, interface, delivery) = match (&self.item.kind, gesture) {
            (Kind::Control(Role::Button(_)), Gesture::Click(..)) => {
                (&handle.node.path, ACTION, Delivery::Click)
            }
            (Kind::Scrollbar { horizontal }, Gesture::Scroll(_, _, h, v)) => (
                &handle.node.path,
                VALUE,
                Delivery::Scroll(self.range?.after(*horizontal, h, v)?),
            ),
            (Kind::Control(Role::Edit), Gesture::Insert(text)) => {
                let cursor = self.cursor?;
                let after = cursor.after(text)?;
                (
                    &handle.node.path,
                    EDIT,
                    Delivery::Insert(
                        cursor.position,
                        text,
                        i32::try_from(text.len()).ok()?,
                        after,
                    ),
                )
            }
            (Kind::Control(Role::Edit), Gesture::Press(key)) if self.cursor?.collapsed() => (
                &handle.panel.path,
                ACTION,
                Delivery::Press(self.keys.as_ref()?, key),
            ),
            _ => return None,
        };
        Some((bus.interface(path, interface).await?, delivery))
    }
}

pub(super) enum Delivery<'a> {
    Click,
    Scroll(Range),
    Insert(i32, &'a str, i32, Cursor),
    Press(&'a Keys, Key),
}

impl Delivery<'_> {
    pub(super) async fn index(&self, target: &Proxy<'_>) -> Option<i32> {
        match self {
            Self::Press(keys, key) => keys.index(target, *key).await,
            _ => Some(0),
        }
    }

    pub(super) async fn send(&self, target: &Proxy<'_>, index: i32) -> Option<()> {
        let accepted: bool = match *self {
            Self::Click | Self::Press(..) => target.call("DoAction", &(index,)).await.ok()?,
            Self::Scroll(after) => {
                target.set_property("CurrentValue", after.now).await.ok()?;
                true
            }
            // GTK expects a character offset but a UTF-8 byte length.
            Self::Insert(at, text, bytes, _) => {
                target.call("InsertText", &(at, text, bytes)).await.ok()?
            }
        };
        accepted.then_some(())
    }

    pub(super) async fn verify(&self, bus: &DesktopBus, window: &Node, item: &Item) -> Option<()> {
        let child = &item.handle;
        match *self {
            Self::Click => Some(()),
            Self::Scroll(after) => (Range::read(bus, &child.node).await? == after).then_some(()),
            Self::Insert(_, _, _, after) => {
                (Cursor::read(bus, &child.node).await? == after).then_some(())
            }
            Self::Press(keys, key) => keys
                .handled(key, &Keys::read(bus, window, &child.panel).await?)
                .then_some(()),
        }
    }
}
