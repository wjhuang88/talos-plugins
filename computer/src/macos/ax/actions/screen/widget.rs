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
            });
        }
        let Control { handle, role } = app.inspect(parent, child, state, &live)??;
        let caret = if role == Role::Edit && *child == state.focused {
            live().then_some(())?;
            Some(Cursor::read(child)?)
        } else {
            None
        };
        live().then_some(Self {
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

    // The only post-key evidence allowed is a changed label on this
    // very button or a changed caret on this very focused text field.
    pub(super) fn key_target(&self) -> bool {
        self.handle.element == self.handle.window.focused
            && matches!(
                self.kind,
                Kind::Control(Role::Button(_), None) | Kind::Control(Role::Edit, Some(_))
            )
    }

    pub(super) fn same_key_target(&self, other: &Self) -> bool {
        self.handle == other.handle
            && self.key_target()
            && other.key_target()
            && matches!(
                (&self.kind, &other.kind),
                (
                    Kind::Control(Role::Button(_), _),
                    Kind::Control(Role::Button(_), _)
                ) | (Kind::Control(Role::Edit, _), Kind::Control(Role::Edit, _))
            )
    }
}
