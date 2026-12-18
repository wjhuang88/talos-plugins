//! Offline comparison of two public trial plans under decision 013.
use super::{Plan, Policy, Publisher, Result, assets, hash, input};
use crate::candidate::read_unlinked;
use jiff::Timestamp;
use serde_json::{Value, json};
use std::{collections::BTreeSet, ffi::OsString, path::Path};

const DAY: i64 = 86_400;

fn utc(raw: &str) -> Result<Timestamp> {
    if raw.len() == 20
        && let Ok(t) = raw.parse::<Timestamp>()
        && t.to_string() == raw
    {
        return Ok(t);
    }
    Err("expected a UTC timestamp in whole seconds".into())
}

fn calendar(plan: &Plan, signed: Timestamp, now: Timestamp) -> Result<Value> {
    if signed > now {
        return Err("trial signing time is in the future".into());
    }
    let expiry = Timestamp::from_second(signed.as_second() + 30 * DAY)?;
    for role in ["targets", "snapshot", "timestamp"] {
        if utc(&plan.roles[role].expires)? != expiry {
            return Err("expected three matching 30-day expirations".into());
        }
    }
    let root = utc(&plan.roles["root"].expires)?;
    let root_lifetime = root.as_second() - signed.as_second();
    if root_lifetime > 365 * DAY || (plan.previous.is_none() && root_lifetime != 365 * DAY) {
        return Err("unexpected trial root lifetime".into());
    }
    let effective = expiry.min(root);
    if effective <= now {
        return Err("a trial role has expired".into());
    }
    let renewal = Timestamp::from_second(signed.as_second() + 14 * DAY)?;
    let prepare = Timestamp::from_second(root.as_second() - 90 * DAY)?;
    Ok(json!({
        "bundle_id": plan.bundle_id,
        "signed_at": signed.to_string(),
        "renew_at": renewal.to_string(),
        "renewal_due": now >= renewal,
        "prepare_root_at": prepare.to_string(),
        "root_preparation_due": now >= prepare,
        "root_expiry": root.to_string(),
        "metadata_expiry": expiry.to_string(),
        "effective_expiry": effective.to_string(),
    }))
}

pub(super) fn check(args: &[OsString], now: Timestamp) -> Result<Value> {
    let [rust, rust_utc, python, python_utc] = args else {
        return Err("expected RUST_PLAN RUST_UTC PYTHON_PLAN PYTHON_UTC".into());
    };
    let mut report = json!({});
    let mut keys = BTreeSet::new();
    for (language, path, time) in [("rust", rust, rust_utc), ("python", python, python_utc)] {
        let path = Path::new(path);
        if let Some(dir) = path.parent() {
            assets::check_dirs(dir)?;
        }
        let bytes = read_unlinked(path, input::MIB)?;
        let plan: Plan = input::decode(bytes.strip_suffix(b"\n").unwrap_or(&bytes))?;
        Publisher::Release.check(&plan)?;
        if plan.language != language {
            return Err("expected Rust first and Python second".into());
        }
        input::versions(&plan.versions, 256)?;
        if let Some(previous) = &plan.previous {
            input::hex32(previous)?;
        }
        // Check all four roles and canonical public keys before comparing languages.
        Policy::new(&plan)?;
        let signed = utc(time.to_str().ok_or("invalid signing time")?)?;
        let mut item = calendar(&plan, signed, now)?;
        for key in plan.roles.into_values().flat_map(|role| role.keys) {
            if !keys.insert(key) {
                return Err("shared public key across language plans".into());
            }
        }
        item["plan_sha256"] = json!(hash(&bytes));
        report[language] = item;
    }
    Ok(report)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::author::Role;

    #[test]
    fn trial_boundaries_use_one_utc_clock_and_the_first_expiry() {
        let signed = utc("2028-02-15T00:00:00Z").unwrap();
        let mut plan = Plan {
            bundle_id: "talos-language-rust".into(),
            language: "rust".into(),
            previous: Some("a".repeat(64)),
            versions: Default::default(),
            roles: super::super::ROLES
                .into_iter()
                .map(|name| {
                    (
                        name.into(),
                        Role {
                            keys: vec![],
                            threshold: 1,
                            expires: if name == "root" {
                                "2028-05-29T00:00:00Z"
                            } else {
                                "2028-03-16T00:00:00Z"
                            }
                            .into(),
                        },
                    )
                })
                .collect(),
        };
        let check = |p: &Plan, day: &str| calendar(p, signed, utc(day).unwrap());
        let before = check(&plan, "2028-02-28T23:59:59Z").unwrap();
        assert_eq!(before["renewal_due"], false);
        assert_eq!(before["root_preparation_due"], false);
        let on = check(&plan, "2028-02-29T00:00:00Z").unwrap();
        assert_eq!(on["renewal_due"], true);
        assert_eq!(on["root_preparation_due"], true);
        assert_eq!(on["effective_expiry"], "2028-03-16T00:00:00Z");
        assert!(check(&plan, "2028-03-16T00:00:00Z").is_err());
        assert!(check(&plan, "2028-02-14T23:59:59Z").is_err());
        plan.roles.get_mut("root").unwrap().expires = "2028-02-16T00:00:00Z".into();
        let short = check(&plan, "2028-02-15T23:59:59Z").unwrap();
        assert_eq!(short["effective_expiry"], "2028-02-16T00:00:00Z");
        assert_eq!(short["renewal_due"], false);
        assert!(check(&plan, "2028-02-16T00:00:00Z").is_err());
    }
}
