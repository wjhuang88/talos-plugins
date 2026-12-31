//! Optional GTK 4 in-process delivery. An ordinary GTK window has no such
//! binding. Never synthesize keys for a seat, focus another widget or
//! substitute an edit for a key. See integrations/gtk4.
use super::{DesktopBus, Node, tree::ACTION};
use crate::domain::session::actions::{input::Key, receipt::Receipt};
use zbus::{Proxy, zvariant::OwnedObjectPath};

const PREFIX: &str = "talos-key.";

#[derive(PartialEq, Eq)]
pub(super) struct Keys {
    ordered: [Key; 8],
    receipt: Receipt,
}

type Actions = Vec<(String, String, String)>;

async fn list(bus: &DesktopBus, path: &OwnedObjectPath) -> Option<Actions> {
    let proxy = bus.interface(path, ACTION).await?;
    let count: i32 = proxy.get_property("NActions").await.ok()?;
    (1..=32).contains(&count).then_some(())?;
    let actions: Actions = proxy.call("GetActions", &()).await.ok()?;
    (actions.len() == count as usize).then_some(actions)
}

fn actions(raw: &Actions) -> Option<[Key; 8]> {
    let mut keys = [Key::Enter; 8];
    if raw.len() != keys.len() {
        return None;
    }
    for (i, (action, desc, binding)) in raw.iter().enumerate() {
        let key = Key::named(action.strip_prefix(PREFIX)?)?;
        if desc != action || !binding.is_empty() || keys[..i].contains(&key) {
            return None;
        }
        keys[i] = key;
    }
    Some(keys)
}

impl Keys {
    pub(super) async fn read(bus: &DesktopBus, window: &Node, panel: &Node) -> Option<Self> {
        // Never activate anything on the window. The immutable panel
        // action set is separate so that receipts cannot change its indices.
        let ordered = actions(&list(bus, &panel.path).await?)?;
        let frame = list(bus, &window.path).await?;
        let mut found = frame
            .iter()
            .filter(|(action, _, _)| action.starts_with(PREFIX));
        let (receipt, desc, binding) = found.next()?;
        if found.next().is_some() || desc != receipt || !binding.is_empty() {
            return None;
        }
        Some(Self {
            ordered,
            receipt: Receipt::parse(receipt)?,
        })
    }

    pub(super) async fn index(&self, target: &Proxy<'_>, key: Key) -> Option<i32> {
        self.receipt.next(key)?;
        let index = self.ordered.iter().position(|k| *k == key)? as i32;
        let actual: String = target.call("GetName", &(index,)).await.ok()?;
        (actual.strip_prefix(PREFIX) == Some(key.name())).then_some(index)
    }

    pub(super) fn handled(&self, key: Key, after: &Self) -> bool {
        self.ordered == after.ordered && self.receipt.next(key) == Some(after.receipt)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_unrelated_verbs_duplicates_or_reordered_index_after_dispatch() {
        let ordered = [
            Key::Enter,
            Key::Escape,
            Key::Tab,
            Key::Backspace,
            Key::Left,
            Key::Right,
            Key::Up,
            Key::Down,
        ];
        let mut raw: Actions = ordered
            .iter()
            .map(|&k| {
                let a = format!("{PREFIX}{}", k.name());
                (a.clone(), a, String::new())
            })
            .collect();
        raw.swap(0, 7);
        let keys = Keys {
            ordered: actions(&raw).unwrap(),
            receipt: Receipt::parse("talos-key.receipt-0-none").unwrap(),
        };
        let mut next = Keys {
            ordered: keys.ordered,
            receipt: Receipt::parse("talos-key.receipt-1-left").unwrap(),
        };
        assert!(keys.handled(Key::Left, &next));
        assert!(!keys.handled(Key::Right, &next));
        assert!(!keys.handled(Key::Left, &keys));
        next.ordered = ordered;
        assert!(!keys.handled(Key::Left, &next));
        raw[1] = raw[0].clone();
        assert!(actions(&raw).is_none());
        raw[1].0 = "window.close".into();
        assert!(actions(&raw).is_none());
    }
}
