use super::{Span, analyze, captures, identifier_path, lang_swift, plan};
use arborium::{
    Highlighter,
    tree_sitter::{Language, Query},
};

#[test]
fn only_five_named_paths_change_execution() {
    let language: Language = lang_swift::language().into();
    let original = lang_swift::HIGHLIGHTS_QUERY;
    let (planned, paths) = plan();
    let query = Query::new(&language, original).unwrap();
    let other = Query::new(&language, &planned).unwrap();
    assert_eq!(query.pattern_count(), 69);
    assert_eq!(other.pattern_count(), query.pattern_count());
    assert_eq!(original.split("\n\n").count(), query.pattern_count());
    let mut offset = 0;
    for (index, block) in original.split("\n\n").enumerate() {
        let start = query.start_byte_for_pattern(index);
        assert!((offset..offset + block.len()).contains(&start));
        offset += block.len() + 2;
    }
    assert_eq!(
        paths
            .iter()
            .map(|p| (p.index, p.capture))
            .collect::<Vec<_>>(),
        [
            (7, "function.method"),
            (21, "variable.member"),
            (26, "function.call"),
            (27, "function.call"),
            (28, "function.call"),
        ]
    );
    for path in paths {
        assert!(query.is_pattern_rooted(path.index as usize));
        for name in path.parents.into_iter().chain(["simple_identifier"]) {
            let id = language.id_for_node_kind(name, true);
            assert_eq!(language.node_kind_for_id(id), Some(name));
            assert!(language.node_kind_is_visible(id), "{name}");
            assert!(!language.node_kind_is_supertype(id), "{name}");
        }
    }
    for other in [
        "(call_expression\n name: (simple_identifier) @function.call)",
        "(call_expression\n (simple_identifier)? @function.call)",
        "(call_expression\n (simple_identifier) @function.call\n (#eq? @function.call \"x\"))",
        "(call_expression\n (simple_identifier) @function.call @other)",
        "(unknown\n (simple_identifier) @function.call)",
    ] {
        assert!(identifier_path(other, 26).is_none());
    }
}

fn ordered(mut spans: Vec<Span>) -> Vec<Span> {
    spans.sort_by_key(|s| (s.start, s.end, s.pattern_index, s.capture.clone()));
    spans
}

#[test]
fn raw_captures_and_flat_tokens_match_the_full_query() {
    let mut reference = Highlighter::new();
    let (_, mut remaining) = plan();
    for source in [
        "",
        "42",
        "let number = 42\n",
        "import Foundation\nfunc sample() { print(\"雪\") }\nsample()\n",
        "func add(_ a: Int, to b: Int) -> Int { a + b }\nadd(1, to: 2)",
        "/// API\nprotocol Demo { var name: String { get }\n func call(_ n: Int) }",
        "@MainActor class Box { var value = 2; func f() { self.run() } }",
        "let value = foo.bar()\nlet other = Foo.bar.baz(label: value)",
        "enum Kind { case foo(Int) }\nlet kind: Kind = .foo(2)",
        "let x = 雪 == 1 ? 42 : 0",
        "let pattern = /[0-9]+/\n/* comment */\nlet s = \"Hello \\(name)\"",
        "func broken( { let x = \n",
        "@MainActor class A { var v: Int; func f(_ x: Int) { print(x == 0 ? a.f(x) : x) } }",
        include_str!("mixed.swift"),
    ] {
        let full = reference.highlight_spans("swift", source).unwrap();
        remaining.retain(|path| !full.iter().any(|s| s.pattern_index == path.index));
        assert_eq!(
            ordered(captures(source).unwrap()),
            ordered(full),
            "{source:?}"
        );
        let normal = crate::analyze("swift", source).unwrap();
        assert_eq!(analyze(source).unwrap().spans, normal.spans, "{source:?}");
    }
    assert!(
        remaining.is_empty(),
        "every optimized pattern needs a positive fixture"
    );
}

#[test]
fn respects_the_original_parse_depth_limit() {
    let source = format!("let a = {}0{}", "[".repeat(150), "]".repeat(150));
    assert_eq!(captures(&source).unwrap_err(), "parse budget exceeded");
}
