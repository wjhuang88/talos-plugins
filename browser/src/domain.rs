//! The local driver consumes the normalized command, after host admission.
//! It can never create a grant or upgrade a protocol version.
use serde::Deserialize;
use serde::de::{self, MapAccess, Visitor};
use serde_json::{Value, json};
use std::{collections::BTreeMap, fmt};

pub(crate) const DOMAIN: &str = "talos.browser.executor/v2";
const MAX_PAYLOAD: usize = 16 * 1024;
pub(crate) const DISABLED: &[&str] = &[
    "open",
    "current-url",
    "screenshot",
    "fill",
    "select",
    "hover",
    "check",
    "uncheck",
    "press",
    "scroll",
    "wait-for-element",
    "wait-milliseconds",
    "tab-new",
    "tab-close",
    "tab-switch",
    "window-close",
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Request {
    domain: String,
    #[serde(deserialize_with = "fields")]
    command: BTreeMap<String, Value>,
}

// All v2 command arguments are scalars. Check each key as it arrives, even
// when two different spellings decode to the same string.
fn fields<'de, D: de::Deserializer<'de>>(d: D) -> Result<BTreeMap<String, Value>, D::Error> {
    struct Fields;
    impl<'de> Visitor<'de> for Fields {
        type Value = BTreeMap<String, Value>;
        fn expecting(&self, fmt: &mut fmt::Formatter<'_>) -> fmt::Result {
            fmt.write_str("a single v2 command")
        }
        fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<Self::Value, A::Error> {
            let mut out = BTreeMap::new();
            while let Some(key) = map.next_key::<String>()? {
                if out.len() >= 6 || out.contains_key(&key) {
                    return Err(de::Error::custom("invalid field"));
                }
                let value = map.next_value::<Value>()?;
                if !value.is_string() && !value.is_u64() {
                    return Err(de::Error::custom("invalid value"));
                }
                out.insert(key, value);
            }
            Ok(out)
        }
    }
    d.deserialize_map(Fields)
}

pub(crate) enum Command {
    Tabs,
    Frames {
        tab: String,
    },
    Read {
        tab: String,
        frame: String,
    },
    Snapshot {
        tab: String,
        frame: String,
    },
    Click {
        tab: String,
        frame: String,
        snapshot: String,
        element: String,
    },
}

impl Command {
    pub(crate) fn operation(&self) -> &'static str {
        match self {
            Self::Tabs => "tab-list",
            Self::Frames { .. } => "frame-tree",
            Self::Snapshot { .. } => "snapshot",
            Self::Read { .. } => "read",
            Self::Click { .. } => "click",
        }
    }

    pub(crate) fn parse(input: &[u8]) -> Result<Self, Failure> {
        let invalid = Failure::new(None, "InvalidRequest");
        if input.len() > MAX_PAYLOAD {
            return Err(Failure::new(None, "ResourceLimit"));
        }
        // Serde can deserialize a named struct from a positional sequence.
        // The wire format only admits maps, including at the top level.
        if !input.trim_ascii_start().starts_with(b"{") {
            return Err(invalid);
        }
        let request: Request = serde_json::from_slice(input).map_err(|_| invalid)?;
        if request.domain != DOMAIN {
            return Err(Failure::new(None, "UnsupportedVersion"));
        }
        let mut args = request.command;
        let op = args.remove("operation").ok_or(invalid)?;
        let mut reference = |key: &str| -> Result<String, Failure> {
            let Some(Value::String(value)) = args.remove(key) else {
                return Err(invalid);
            };
            if !(1..=128).contains(&value.len())
                || !value
                    .bytes()
                    .all(|b| b.is_ascii_alphanumeric() || b == b'_' || b == b'-')
            {
                return Err(invalid);
            }
            Ok(value)
        };
        let command = match op.as_str().ok_or(invalid)? {
            "tab-list" => Self::Tabs,
            "frame-tree" => Self::Frames {
                tab: reference("tabRef")?,
            },
            "read" => Self::Read {
                tab: reference("tabRef")?,
                frame: reference("frameRef")?,
            },
            "snapshot" => Self::Snapshot {
                tab: reference("tabRef")?,
                frame: reference("frameRef")?,
            },
            "click" => Self::Click {
                tab: reference("tabRef")?,
                frame: reference("frameRef")?,
                snapshot: reference("snapshotRef")?,
                element: reference("elementRef")?,
            },
            other => {
                let name = DISABLED
                    .iter()
                    .copied()
                    .find(|&n| n == other)
                    .ok_or(invalid)?;
                return Err(Failure::new(Some(name), "UnsupportedOperation"));
            }
        };
        if !args.is_empty() {
            return Err(invalid);
        }
        Ok(command)
    }
}

#[derive(Clone, Copy)]
pub(crate) struct Failure {
    operation: Option<&'static str>,
    code: &'static str,
}
impl Failure {
    pub(crate) fn new(operation: Option<&'static str>, code: &'static str) -> Self {
        Self { operation, code }
    }
    pub(crate) fn output(self) -> Value {
        json!({"kind":"Failure","operation":self.operation,"code":self.code,
            "outcome":if self.code=="IndeterminateExecution" {"unknown"} else {"notExecuted"}})
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn closed_raw_commands_only() {
        for bad in [
            r#"[]"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list"},"command":{}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list","oper\u0061tion":"tab-list"}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"frame-tree","tabRef":"a","tab\u0052ef":"b"}}"#,
            r#"{"domain":"talos.browser.executor/v1","command":{"operation":"tab-list"}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list","tabRef":null}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list","protocolVersion":2}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"snapshot","frameRef":"a"}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"frame-tree","tabRef":""}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"frame-tree","tabRef":"a/b"}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list"}}{}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"bogus"}}"#,
            r#"{"domain":"talos.browser.executor/v2","command":{"operation":"tab-list"},"grant":true}"#,
        ] {
            assert!(Command::parse(bad.as_bytes()).is_err());
        }
        let request =
            json!({"domain":DOMAIN,"command":{"operation":"frame-tree","tabRef":"a".repeat(129)}});
        assert!(Command::parse(request.to_string().as_bytes()).is_err());
        let mut valid = json!({"domain":DOMAIN,"command":{"operation":"tab-list"}})
            .to_string()
            .into_bytes();
        valid.resize(MAX_PAYLOAD, b' ');
        assert!(Command::parse(&valid).is_ok());
        valid.push(b' ');
        assert!(Command::parse(&valid).is_err());
    }

    #[test]
    fn explicitly_refuse_every_disabled_branch() {
        let element = json!({"tabRef":"a","frameRef":"b","snapshotRef":"c","elementRef":"d"});
        let frame = json!({"tabRef":"a","frameRef":"b"});
        let mut cases = vec![
            (
                "open",
                json!({"tabRef":"a","url":"https://example.invalid","visibility":"background"}),
            ),
            ("current-url", frame.clone()),
            ("screenshot", frame.clone()),
            ("fill", element.clone()),
            ("select", element.clone()),
            ("hover", element.clone()),
            ("check", element.clone()),
            ("uncheck", element.clone()),
            ("press", frame.clone()),
            ("scroll", frame.clone()),
            ("wait-for-element", element),
            ("wait-milliseconds", json!({"milliseconds":1})),
            ("tab-new", json!({})),
            ("tab-close", json!({"tabRef":"a"})),
            ("tab-switch", json!({"tabRef":"a"})),
            ("window-close", json!({})),
        ];
        assert_eq!(cases.len(), 16);
        for (name, cmd) in &mut cases {
            cmd["operation"] = json!(*name);
            match *name {
                "fill" => cmd["text"] = json!("private"),
                "select" => cmd["option"] = json!("item"),
                "press" => cmd["key"] = json!("Enter"),
                "scroll" => {
                    cmd["direction"] = json!("down");
                    cmd["amount"] = json!(500);
                }
                _ => {}
            }
            let request = json!({"domain":DOMAIN,"command":cmd});
            let err = Command::parse(request.to_string().as_bytes())
                .err()
                .unwrap()
                .output();
            assert_eq!(
                err,
                json!({"kind":"Failure","code":"UnsupportedOperation","operation":*name,"outcome":"notExecuted"})
            );
        }
    }
}
