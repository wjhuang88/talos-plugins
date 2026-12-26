use crate::{Error, Result};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
pub(crate) const ORIGIN: &str = "http://127.0.0.1:18080";
pub(crate) const ROOT: &str = "http://127.0.0.1:18080/";
pub(crate) const SAME: &str = "http://127.0.0.1:18080/same";
pub(crate) const CROSS_ORIGIN: &str = "http://127.0.0.1:18081";
pub(crate) const CROSS: &str = "http://127.0.0.1:18081/child";
const PAGE: &str = include_str!("counter.html");
const FRAMES: &str = r#"<iframe name="panel" src="/same"></iframe><iframe name="panel" src="http://127.0.0.1:18081/child"></iframe>"#;
const POLICY: &str = "default-src 'none'; script-src 'nonce-local-counter'; frame-src 'self' http://127.0.0.1:18081; base-uri 'none'; form-action 'none'; object-src 'none'";
pub(crate) fn respond(p: &Value) -> Result<(&'static str, Value)> {
    let id = p["requestId"].as_str().ok_or(Error::Protocol)?;
    let req = &p["request"];
    let body = match req["url"].as_str() {
        Some(ROOT) => {
            #[cfg(feature = "qualification")]
            let extra = crate::qualification::page_script();
            #[cfg(not(feature = "qualification"))]
            let extra = "";
            Some(format!("{PAGE}{FRAMES}{extra}"))
        }
        Some(CROSS) => Some(format!("{PAGE}<p>private-other-content</p>")),
        Some(SAME) => Some(format!("{PAGE}<p>private-child-content</p>")),
        _ => None,
    };
    if let Some(body) = body.filter(|_| {
        req["method"] == "GET"
            && p["resourceType"] == "Document"
            && p.get("redirectedRequestId").is_none()
    }) {
        Ok((
            "Fetch.fulfillRequest",
            json!({"requestId":id,"responseCode":200,
        "responseHeaders":[{"name":"Content-Type","value":"text/html; charset=utf-8"},
        {"name":"Content-Security-Policy","value":POLICY}],
        "body":STANDARD.encode(body)}),
        ))
    } else {
        Ok((
            "Fetch.failRequest",
            json!({"requestId":id,"errorReason":"BlockedByClient"}),
        ))
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_fallthrough() {
        for (url, method, kind) in [
            (ROOT, "POST", "Document"),
            (ROOT, "GET", "Script"),
            ("http://127.0.0.1:18080/?x", "GET", "Document"),
            ("https://example.invalid", "GET", "Document"),
        ] {
            let (name, p) = respond(
                &json!({"requestId":"x","resourceType":kind,"request":{"url":url,"method":method}}),
            )
            .unwrap();
            assert_eq!(name, "Fetch.failRequest");
            assert!(p.get("body").is_none());
        }
    }
}
