use super::*;
use crate::domain::session::actions::pixels::Region;
use values::{Cursor, Scroll};

#[derive(PartialEq)]
pub(super) enum Kind {
    Control(Role, Option<Cursor>),
    Scrollbar(Scroll),
}

#[derive(PartialEq)]
pub(super) struct Widget {
    pub(super) handle: Child,
    pub(super) kind: Kind,
    pub(super) keys: Option<keys::Pair>,
}

impl Widget {
    pub(super) fn read(
        app: &Application,
        state: &State,
        child: &Element,
        live: impl Fn() -> bool,
    ) -> Option<Self> {
        let parent = &state.parent;
        if !live() || !leaf(child)? || child.pid()? != app.process.pid {
            return None;
        }
        if child.matches(kAXRoleAttribute, kAXScrollBarRole)? {
            if !live()
                || child.related(kAXWindowAttribute)? != *parent
                || child.related(kAXParentAttribute)? != *parent
                || *child == state.focused
            {
                return None;
            }
            let bounds = child.bounds()?;
            let (x, y) = bounds.center_in(state.bounds)?;
            if !live() || app.root.as_ref()?.hit(x, y)? != *child || !live() {
                return None;
            }
            let kind = Kind::Scrollbar(Scroll::read(child)?);
            return Some(Self {
                handle: Child {
                    element: child.clone(),
                    bounds,
                    window: state.clone(),
                },
                kind,
                keys: None,
            });
        }
        let Control { handle, role } = app.inspect(parent, child, state, &live)??;
        let caret = if role == Role::Edit && *child == state.focused {
            live().then_some(())?;
            Some(Cursor::read(child)?)
        } else {
            None
        };
        // Query only the focused button. Ordinary controls without the
        // opt-in retain the same click, insert and semantic behavior.
        let keys = if matches!(role, Role::Button(_)) && *child == state.focused && live() {
            keys::Pair::read(child, parent)
        } else {
            None
        };
        live().then_some(Self {
            keys,
            handle,
            kind: Kind::Control(role, caret),
        })
    }

    pub(super) fn region(&self) -> Region<'_> {
        match &self.kind {
            Kind::Control(role, _) => Region::Control(role),
            Kind::Scrollbar(_) => Region::Scrollbar,
        }
    }
}
