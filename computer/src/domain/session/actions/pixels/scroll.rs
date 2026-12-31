//! One signed change to a verified native scrollbar. Refuse partial steps.
#[derive(Clone, Copy, PartialEq)]
pub(crate) struct Range {
    pub(crate) min: f64,
    pub(crate) max: f64,
    pub(crate) now: f64,
    pub(crate) step: f64,
}

impl Range {
    pub(crate) fn valid(self) -> bool {
        [self.min, self.max, self.now, self.step]
            .into_iter()
            .all(f64::is_finite)
            && self.min < self.max
            && self.min <= self.now
            && self.now <= self.max
            && self.step > 0.
    }

    pub(crate) fn after(self, horizontal: bool, h: i16, v: i16) -> Option<Self> {
        // Positive wheel units mean right or up, as on the Windows path.
        let delta = match (horizontal, h, v) {
            (true, -3..=-1 | 1..=3, 0) => h,
            (false, 0, -3..=-1 | 1..=3) => -v,
            _ => return None,
        };
        let now = self.now + f64::from(delta) * self.step;
        let next = Self { now, ..self };
        (self.valid() && next.valid() && now != self.now).then_some(next)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn axis_sign_units_and_range_are_not_guessed() {
        let r = Range {
            min: 0.,
            max: 6.,
            now: 4.,
            step: 1.,
        };
        assert_eq!(r.after(true, 1, 0).unwrap().now, 5.);
        assert_eq!(r.after(false, 0, 2).unwrap().now, 2.);
        assert_eq!(
            Range { step: 0.5, ..r }.after(false, 0, -3).unwrap().now,
            5.5
        );
        for (h, v) in [(0, 0), (1, 0), (1, 1), (0, -3), (0, 4), (0, i16::MIN)] {
            assert!(r.after(false, h, v).is_none());
        }
        for step in [f64::NAN, f64::INFINITY, 0., -1., f64::MIN_POSITIVE] {
            assert!(Range { step, ..r }.after(true, 1, 0).is_none());
        }
    }
}
