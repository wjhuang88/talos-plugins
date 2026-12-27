use super::{REQUIRED, analyze, applicable, lang_swift};
use arborium::tree_sitter::{Language, Query};

#[test]
fn filters_only_at_verified_pattern_boundaries() {
    let language: Language = lang_swift::language().into();
    let source = lang_swift::HIGHLIGHTS_QUERY;
    let query = Query::new(&language, source).unwrap();
    let blocks: Vec<_> = source.split("\n\n").collect();
    assert_eq!(blocks.len(), 69);
    assert_eq!(blocks.len(), query.pattern_count());
    let mut offset = 0;
    for (index, block) in blocks.iter().enumerate() {
        let start = query.start_byte_for_pattern(index);
        let end = query.end_byte_for_pattern(index);
        // Every block starts exactly one pattern. Tree-sitter may include
        // the next block's leading comment in the preceding end offset.
        assert!((offset..offset + block.len()).contains(&start));
        assert!(end > start);
        offset += block.len() + 2;
    }

    for &(index, parent, child) in REQUIRED {
        assert!(query.is_pattern_rooted(index));
        let mut lines = blocks[index]
            .lines()
            .map(str::trim)
            .filter(|line| !line.starts_with(';'));
        let first = lines.next().unwrap();
        assert_eq!(first.trim_start_matches('('), parent);
        if let Some(child) = child {
            let line = lines.next().unwrap();
            let edge = line.strip_prefix("name: ").unwrap_or(line);
            assert!(
                edge == format!("({child}") || edge.starts_with(&format!("({child}) @")),
                "pattern {index}: {edge}"
            );
        }
        for name in std::iter::once(parent).chain(child) {
            let id = language.id_for_node_kind(name, true);
            assert_eq!(language.node_kind_for_id(id), Some(name));
            assert!(language.node_kind_is_visible(id), "{name}");
            assert!(!language.node_kind_is_supertype(id), "{name}");
        }
    }
    assert!(blocks[29].contains(r#"(#match? @type "^[A-Z]")"#));
    assert_eq!(
        applicable("").unwrap().split("\n\n").count(),
        blocks.len() - REQUIRED.len()
    );
}

#[test]
fn filtered_and_full_swift_highlighting_agree() {
    let mut exercised = [false; REQUIRED.len()];
    let original: Vec<_> = lang_swift::HIGHLIGHTS_QUERY.split("\n\n").collect();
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
    ] {
        let filtered = applicable(source).unwrap();
        for (seen, &(index, _, _)) in exercised.iter_mut().zip(REQUIRED) {
            *seen |= filtered.split("\n\n").any(|block| block == original[index]);
        }
        let full = crate::analyze("swift", source).unwrap();
        assert_eq!(analyze(source).unwrap().spans, full.spans, "{source:?}");
    }
    for (seen, &(index, _, _)) in exercised.iter().zip(REQUIRED) {
        assert!(seen, "missing a positive fixture for Swift pattern {index}");
    }
}

#[test]
fn respects_parse_depth_limit_before_compiling_highlights() {
    let source = format!("let a = {}0{}", "[".repeat(150), "]".repeat(150));
    assert_eq!(applicable(&source).unwrap_err(), "parse budget exceeded");
}
