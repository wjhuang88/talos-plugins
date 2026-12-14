//! Check the source-dependent responses before packaging each language.

#![cfg(any(feature = "rust", feature = "python"))]

use serde_json::{Value, json};
use talos_language_guest::{Analysis, Span, analyze, respond};

#[cfg(feature = "rust")]
#[test]
fn rust_requests() {
    for name in ["greet", "\u{4e2d}\u{6587}"] {
        let source = format!("// fn fake() {{}}\nuse std::fmt;\nfn {name}() {{ {name}(); }}\n");
        check("rust", &source, name, "std::fmt", |s| analyze("rust", s));
    }
}

#[cfg(feature = "python")]
#[test]
fn python_requests() {
    for name in ["greet", "\u{4e2d}\u{6587}"] {
        let source = format!("# def fake():\nimport math\ndef {name}():\n    {name}()\n");
        check("python", &source, name, "math", |s| analyze("python", s));
    }
}

fn check(
    language: &str,
    source: &str,
    name: &str,
    import: &str,
    parser: fn(&str) -> Result<Analysis, String>,
) {
    let request = |input: Value| -> Value {
        let bytes = serde_json::to_vec(&input).expect("request");
        serde_json::from_slice(&respond(&bytes, language, parser)).expect("response")
    };
    let highlight = request(json!({"language": language, "source": source}));
    let spans: Vec<Span> = serde_json::from_value(highlight["Spans"].clone()).expect("spans");
    assert!(
        spans.iter().any(|(start, end, tag)| {
            tag == "function" && source.get(*start..*end) == Some(name)
        }),
        "{highlight}"
    );

    let query = |operation: Value| {
        let mut reply = request(json!({
            "language": language, "source": source, "abi_version": 1, "operation": operation
        }));
        assert!(reply.get("Result").is_some(), "{reply}");
        reply["Result"].take()
    };
    let symbols = query(json!({"operation": "list_symbols", "kind": "function"}));
    assert_eq!(symbols.as_array().expect("symbols").len(), 1);
    assert_eq!(symbols[0]["name"], name);
    assert_eq!(symbols[0]["file"], "");
    let found = query(json!({"operation": "find_symbol", "name": name}));
    assert_eq!(found["name"], name);
    assert_eq!(
        found["definition"],
        json!({"file": "", "line": 3, "column": 0})
    );
    let references = query(json!({"operation": "find_references", "name": name}));
    let expected: Vec<_> = source
        .lines()
        .enumerate()
        .flat_map(|(line, text)| {
            text.match_indices(name).map(move |(column, _)| {
                json!({
                    "file": "", "line": line + 1, "column": column + 1
                })
            })
        })
        .collect();
    assert_eq!(references, json!(expected));
    let imports = query(json!({"operation": "list_imports"}));
    assert_eq!(imports[0]["symbols"], json!([import]));
    assert_eq!(imports[0]["line"], 2);
    assert_eq!(imports[0]["file"], "");

    let other = if language == "rust" { "python" } else { "rust" };
    let wrong = request(json!({"language": other, "source": source}));
    assert!(wrong["Unavailable"].is_string(), "{wrong}");
}
