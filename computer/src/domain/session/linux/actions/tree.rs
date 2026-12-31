//! The first qualified profile is deliberately small. One GTK frame, one
//! content panel and direct controls. No recursive name or text discovery.
use super::{Control, DesktopBus, Role};
use crate::{
    atspi::inventory::{ROOT, accessible, child_count},
    domain::session::actions::{MAX_CONTROLS, MAX_LABEL},
};
use std::collections::{HashMap, HashSet};
use zbus::{
    Proxy, names::OwnedUniqueName, proxy::CacheProperties, zvariant::OwnedObjectPath as Path,
};

const COMPONENT: &str = "org.a11y.atspi.Component";
pub(super) const ACTION: &str = "org.a11y.atspi.Action";
pub(super) const EDIT: &str = "org.a11y.atspi.EditableText";

// Numeric ATSPI roles and state positions. In particular GTK reports the
// localized role "text box" for both PASSWORD_TEXT (40) and TEXT (61).
const FRAME: u32 = 23;
const LABEL: u32 = 29;
const PANEL: u32 = 39;
const PASSWORD: u32 = 40;
const BUTTON: u32 = 43;
const TEXT: u32 = 61;
const SCROLL_BAR: u32 = 48;
const HORIZONTAL: u64 = 1 << 14;
const VERTICAL: u64 = 1 << 29;
const APPLICATION: u32 = 75;
const ACTIVE: u64 = 1 << 1;
const EDITABLE: u64 = 1 << 7;
const FOCUSABLE: u64 = 1 << 11;
const FOCUSED: u64 = 1 << 12;
const MULTI_LINE: u64 = 1 << 17;
const SENSITIVE: u64 = 1 << 24;
const SHOWING: u64 = 1 << 25;
const VISIBLE: u64 = 1 << 30;
// Invalid, busy, defunct, iconified, modal, stale, transient, managed
// descendants, indeterminate, truncated, popup and read-only.
const UNSAFE: u64 = 1
    | 1 << 3
    | 1 << 6
    | 1 << 15
    | 1 << 16
    | 1 << 27
    | 1 << 28
    | 1 << 31
    | 1 << 32
    | 1 << 34
    | 1 << 42
    | 1 << 43;

type Bounds = (i32, i32, i32, i32);

fn inside((x, y, w, h): Bounds, (px, py, pw, ph): Bounds) -> bool {
    x >= px
        && y >= py
        && w > 0
        && h > 0
        && x.checked_add(w)
            .is_some_and(|end| end <= px.saturating_add(pw))
        && y.checked_add(h)
            .is_some_and(|end| end <= py.saturating_add(ph))
}

#[derive(Clone, PartialEq, Eq)]
pub(crate) struct Node {
    pub(super) path: Path,
    role: u32,
    bits: u64,
    rect: Bounds,
}

impl Node {
    #[cfg(feature = "linux-visual")]
    pub(super) fn bounds(&self) -> Option<[u32; 4]> {
        let (x, y, w, h) = self.rect;
        Some([
            x.try_into().ok()?,
            y.try_into().ok()?,
            w.try_into().ok()?,
            h.try_into().ok()?,
        ])
    }

    #[cfg(feature = "linux-visual")]
    pub(super) fn size(&self) -> Option<(u32, u32)> {
        let [_, _, w, h] = self.bounds()?;
        Some((w, h))
    }
    #[cfg(feature = "linux-visual")]
    pub(super) fn focused(&self) -> bool {
        self.bits & FOCUSED != 0
    }

    fn eligible(&self, required: u64) -> bool {
        let required = SENSITIVE | SHOWING | VISIBLE | required;
        self.bits & required == required && self.bits & UNSAFE == 0
    }
}

#[derive(PartialEq, Eq)]
pub(crate) struct Child {
    pub(super) node: Node,
    pub(super) panel: Node,
    label: Option<Path>,
}

#[derive(PartialEq, Eq)]
pub(super) enum Kind {
    Control(Role),
    Scrollbar { horizontal: bool },
}

#[derive(PartialEq, Eq)]
pub(super) struct Item {
    pub(super) kind: Kind,
    pub(super) handle: Child,
}

async fn role(proxy: &Proxy<'_>) -> Option<u32> {
    proxy.call("GetRole", &()).await.ok()
}

async fn gtk(proxy: &Proxy<'_>) -> Option<()> {
    let attributes: HashMap<String, String> = proxy.call("GetAttributes", &()).await.ok()?;
    (attributes.get("toolkit")? == "GTK").then_some(())
}

// GetDefaultAttributes describes the widget, not the runs in its buffer.
// GTK InsertText itself checks only the widget's editable flag. Never let
// that write through an invisible or read-only tag. Restrict this adapter
// to writable, plain text on both sides of the caret. An empty editor
// must prove the same defaults at offset 0. A whole-field replacement
// must also check positions outside the caret's immediate neighborhood.
async fn plain_editor(text: &Proxy<'_>) -> Option<()> {
    let count: i32 = text.get_property("CharacterCount").await.ok()?;
    let at: i32 = text.get_property("CaretOffset").await.ok()?;
    if !(0..=count).contains(&at) {
        return None;
    }
    for offset in [Some(at), (at > 0).then_some(at - 1)].into_iter().flatten() {
        let (attrs, start, end): (HashMap<String, String>, i32, i32) =
            text.call("GetAttributeRun", &(offset, true)).await.ok()?;
        if (start, end) != (0, count)
            || attrs.get("invisible")? != "false"
            || attrs.get("editable")? != "true"
        {
            return None;
        }
    }
    // GtkTextBuffer.get_text() skips paintables. GetCharacterExtents
    // uses the buffer iterator instead. In a qualified plain GtkTextView
    // the offset just past the last character must be the empty end
    // rectangle. Reject a live glyph or embedded object there. Never ask
    // for text. This cannot certify arbitrary rich or private editors.
    let end: Bounds = text
        .call("GetCharacterExtents", &(count, 1u32))
        .await
        .ok()?;
    (end.2 == 0 && end.3 == 0).then_some(())
}

impl DesktopBus {
    // In GTK an untagged offset can report a default run covering the
    // entire buffer even when a different character has a protected tag.
    // GetAttributeRun(false) returns an empty map and zero bounds for
    // unstyled text. Count can omit invisible characters, so probe the
    // endpoint too. The first hidden character cannot follow that offset
    // in a plain text-only buffer. No text, name or selection is fetched.
    pub(super) async fn replaceable(&self, node: &Node, live: impl Fn() -> bool) -> Option<()> {
        let text = self.interface(&node.path, "org.a11y.atspi.Text").await?;
        let position = || async {
            let count: i32 = text.get_property("CharacterCount").await.ok()?;
            let at: i32 = text.get_property("CaretOffset").await.ok()?;
            ((0..=16384).contains(&count) && (0..=count).contains(&at)).then_some((count, at))
        };
        let before = position().await?;
        for offset in 0..=before.0 {
            live().then_some(())?;
            let (attrs, start, end): (HashMap<String, String>, i32, i32) =
                text.call("GetAttributeRun", &(offset, false)).await.ok()?;
            if !attrs.is_empty() || (start, end) != (0, 0) {
                return None;
            }
        }
        (live() && position().await? == before && live()).then_some(())
    }

    async fn object<'a>(&'a self, path: &'a str) -> Option<Proxy<'a>> {
        accessible(&self.atspi, self.owner.as_str(), path)
            .await
            .ok()
    }

    pub(super) async fn interface<'a>(
        &'a self,
        path: &'a Path,
        name: &'static str,
    ) -> Option<Proxy<'a>> {
        zbus::proxy::Builder::new(&self.atspi)
            .destination(self.owner.as_str())
            .ok()?
            .path(path.as_str())
            .ok()?
            .interface(name)
            .ok()?
            .cache_properties(CacheProperties::No)
            .build()
            .await
            .ok()
    }

    async fn child(&self, parent: &Proxy<'_>, index: usize) -> Option<Path> {
        let (owner, path): (OwnedUniqueName, Path) = parent
            .call("GetChildAtIndex", &(i32::try_from(index).ok()?,))
            .await
            .ok()?;
        if owner != self.owner
            || path.as_str().len() > 512
            || path.as_str() == ROOT
            || path.as_str() == parent.path().as_str()
        {
            return None;
        }
        let object = self.object(path.as_str()).await?;
        let (owner, up): (OwnedUniqueName, Path) = object.get_property("Parent").await.ok()?;
        (owner == self.owner && up.as_str() == parent.path().as_str()).then_some(path)
    }

    async fn only_child(&self, parent: &Proxy<'_>) -> Option<Path> {
        if child_count(parent, 1).await.ok()? != 1 {
            return None;
        }
        self.child(parent, 0).await
    }

    async fn node(&self, path: Path) -> Option<Node> {
        let object = self.object(path.as_str()).await?;
        let role = role(&object).await?;
        let words: Vec<u32> = object.call("GetState", &()).await.ok()?;
        let [lo, hi] = *words.as_slice() else {
            return None;
        };
        let bits = u64::from(lo) | u64::from(hi) << 32;
        // ATSPI_COORD_TYPE_WINDOW, never a global input coordinate.
        let component = self.interface(&path, COMPONENT).await?;
        let rect: Bounds = component.call("GetExtents", &(1u32,)).await.ok()?;
        Some(Node {
            path,
            role,
            bits,
            rect,
        })
    }

    pub(super) async fn frame(&self) -> Option<Node> {
        let app = self.object(ROOT).await?;
        gtk(&app).await?;
        if role(&app).await? != APPLICATION {
            return None;
        }
        let window = self.node(self.only_child(&app).await?).await?;
        (window.role == FRAME
            && window.eligible(ACTIVE)
            && window.rect.0 == 0
            && window.rect.1 == 0
            && inside(window.rect, (0, 0, 32768, 32768)))
        .then_some(window)
    }

    async fn button(&self, node: &Node, object: &Proxy<'_>) -> Option<(Role, Path)> {
        let label = self.only_child(object).await?;
        let leaf = self.object(label.as_str()).await?;
        if role(&leaf).await? != LABEL || child_count(&leaf, 0).await.ok()? != 0 {
            return None;
        }
        let action = self.interface(&node.path, ACTION).await?;
        if action.get_property::<i32>("NActions").await.ok()? != 1 {
            return None;
        }
        let verb: String = action.call("GetName", &(0i32,)).await.ok()?;
        if verb != "click" {
            return None;
        }
        // No Name reads on the window, on labels or on any text box.
        let name: String = object.get_property("Name").await.ok()?;
        (name.len() <= MAX_LABEL).then_some((Role::Button(name), label))
    }

    pub(super) async fn controls(
        &self,
        window: &Node,
        live: &impl Fn() -> bool,
    ) -> Option<Vec<Control<Child>>> {
        self.project(window, live, false)
            .await?
            .into_iter()
            .map(|item| {
                let Kind::Control(role) = item.kind else {
                    return None;
                };
                Some(Control {
                    role,
                    handle: item.handle,
                })
            })
            .collect()
    }

    #[cfg(feature = "linux-visual")]
    pub(super) async fn visual(
        &self,
        window: &Node,
        live: &impl Fn() -> bool,
    ) -> Option<Vec<Item>> {
        self.project(window, live, true).await
    }

    #[cfg(feature = "linux-visual")]
    pub(super) async fn hit(&self, target: &Child, x: i32, y: i32) -> Option<()> {
        let panel = self.interface(&target.panel.path, COMPONENT).await?;
        let (owner, path): (OwnedUniqueName, Path) = panel
            .call("GetAccessibleAtPoint", &(x, y, 1u32))
            .await
            .ok()?;
        (owner == self.owner && (path == target.node.path || Some(&path) == target.label.as_ref()))
            .then_some(())
    }

    async fn project(
        &self,
        window: &Node,
        live: &impl Fn() -> bool,
        visual: bool,
    ) -> Option<Vec<Item>> {
        let frame = self.object(window.path.as_str()).await?;
        let panel = self.node(self.only_child(&frame).await?).await?;
        if panel.role != PANEL || !panel.eligible(0) || !inside(panel.rect, window.rect) {
            return None;
        }
        let container = self.object(panel.path.as_str()).await?;
        let count = child_count(&container, MAX_CONTROLS).await.ok()?;
        let mut seen = HashSet::from([window.path.clone(), panel.path.clone()]);
        let mut controls = Vec::new();
        let mut focused = false;
        for index in 0..count {
            live().then_some(())?;
            let node = self.node(self.child(&container, index).await?).await?;
            if !seen.insert(node.path.clone()) {
                return None;
            }
            let focus = node.bits & FOCUSED != 0;
            if focus && focused {
                return None;
            }
            focused |= focus;
            let bar = visual && node.role == SCROLL_BAR;
            if !node.eligible(if bar { 0 } else { FOCUSABLE }) || !inside(node.rect, panel.rect) {
                if visual || focus {
                    return None;
                }
                continue;
            }
            let object = self.object(node.path.as_str()).await?;
            let (kind, label) = match node.role {
                BUTTON if node.bits & EDITABLE == 0 => {
                    let (role, label) = self.button(&node, &object).await?;
                    if !seen.insert(label.clone()) {
                        return None;
                    }
                    (Kind::Control(role), Some(label))
                }
                SCROLL_BAR if bar && node.bits & (EDITABLE | FOCUSABLE | FOCUSED) == 0 => {
                    let horizontal = match node.bits & (HORIZONTAL | VERTICAL) {
                        HORIZONTAL => true,
                        VERTICAL => false,
                        _ => return None,
                    };
                    // GTK 4 exposes exactly one range under the scrollbar.
                    let path = self.only_child(&object).await?;
                    let slider = self.node(path.clone()).await?;
                    if slider.role != PANEL
                        || !slider.eligible(0)
                        || slider.rect != node.rect
                        || slider.bits & (EDITABLE | FOCUSED | FOCUSABLE | HORIZONTAL | VERTICAL)
                            != node.bits & (HORIZONTAL | VERTICAL)
                        || !seen.insert(path.clone())
                        || child_count(&self.object(path.as_str()).await?, 0)
                            .await
                            .ok()?
                            != 0
                    {
                        return None;
                    }
                    (Kind::Scrollbar { horizontal }, Some(path))
                }
                // GtkEntry with visibility=false can report ordinary TEXT.
                // Restrict writes to editable multi-line views with an explicit
                // visible default style. Never read text to infer its sensitivity.
                TEXT if node.eligible(EDITABLE | MULTI_LINE) => {
                    let text = self.interface(&node.path, "org.a11y.atspi.Text").await?;
                    let attrs: HashMap<String, String> =
                        text.call("GetDefaultAttributes", &()).await.ok()?;
                    if attrs.get("invisible")? != "false" || attrs.get("editable")? != "true" {
                        return None;
                    }
                    plain_editor(&text).await?;
                    if child_count(&object, 0).await.ok()? != 0 {
                        return None;
                    }
                    let interfaces: Vec<String> = object.call("GetInterfaces", &()).await.ok()?;
                    if !interfaces.iter().any(|s| s == EDIT) {
                        return None;
                    }
                    (Kind::Control(Role::Edit), None)
                }
                PASSWORD if focus => return None,
                _ if !visual && !focus => continue,
                _ => return None,
            };
            controls.push(Item {
                kind,
                handle: Child {
                    node,
                    panel: panel.clone(),
                    label,
                },
            });
        }
        (focused && live() && child_count(&container, MAX_CONTROLS).await.ok()? == count)
            .then_some(controls)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn bounded_geometry_and_required_states() {
        let bounds = (0, 0, 320, 100);
        assert!(inside(bounds, bounds));
        for rect in [
            (-1, 0, 1, 2),
            (1, 1, 0, 2),
            (1, 2, 5, 99),
            (1, 0, i32::MAX, 4),
        ] {
            assert!(!inside(rect, bounds));
        }
        let mut node = Node {
            path: Path::try_from("/candidate").unwrap(),
            role: BUTTON,
            bits: VISIBLE | SHOWING | FOCUSABLE | SENSITIVE,
            rect: bounds,
        };
        assert!(node.eligible(FOCUSABLE));
        for bit in [
            SENSITIVE,
            SHOWING,
            VISIBLE,
            FOCUSABLE,
            1 << 6,
            1 << 15,
            1 << 27,
            1 << 43,
        ] {
            node.bits ^= bit;
            assert!(!node.eligible(FOCUSABLE));
            node.bits ^= bit;
        }
    }
}
