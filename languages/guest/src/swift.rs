//! Tree-sitter's structural analysis of the full Swift highlight query alone
//! exceeds the host's instruction budget, even for empty input. Compile the
//! original patterns in order, omitting only those with an impossible match.

use arborium::{GrammarStore, Highlighter, lang_swift};
use arborium_highlight::tree_sitter::{CompiledGrammar, GrammarConfig};
use std::sync::Arc;

// Each of these patterns in Arborium 2.18.2 requires this direct, visible
// parent/child pair. The tests check the original query boundaries, node
// types and captures. A missing child constraint tests just the parent.
const REQUIRED: &[(usize, &str, Option<&str>)] = &[
    (7, "function_declaration", Some("simple_identifier")),
    (
        8,
        "protocol_function_declaration",
        Some("simple_identifier"),
    ),
    (19, "class_body", Some("property_declaration")),
    (20, "protocol_property_declaration", Some("pattern")),
    (21, "navigation_expression", Some("navigation_suffix")),
    (22, "value_argument", Some("value_argument_label")),
    (25, "modifiers", Some("attribute")),
    (26, "call_expression", Some("simple_identifier")),
    (27, "call_expression", Some("navigation_expression")),
    (28, "call_expression", Some("prefix_expression")),
    (29, "navigation_expression", Some("simple_identifier")),
    (43, "ternary_expression", None),
];

fn applicable(source: &str) -> Result<String, String> {
    let tree = super::parse_builtin("swift", source)?;
    let mut cursor = tree.walk();
    let mut ancestors = Vec::new();
    let mut present = [false; REQUIRED.len()];
    'walk: loop {
        let node = cursor.node();
        let kind = node.kind();
        for (seen, &(pattern, parent, child)) in present.iter_mut().zip(REQUIRED) {
            if *seen {
                continue;
            }
            *seen = match child {
                None => kind == parent,
                Some(name) => {
                    kind == name && ancestors.last() == Some(&parent)
                        // This capture also requires (#match? @type "^[A-Z]").
                        && (pattern != 29 || source.as_bytes().get(node.start_byte())
                            .is_some_and(u8::is_ascii_uppercase))
                }
            };
        }
        if cursor.goto_first_child() {
            ancestors.push(kind);
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                break 'walk;
            }
            ancestors.pop();
        }
    }
    Ok(lang_swift::HIGHLIGHTS_QUERY
        .split("\n\n")
        .enumerate()
        .filter_map(|(index, block)| {
            let possible = REQUIRED
                .iter()
                .zip(present)
                .all(|(&(pattern, _, _), seen)| index != pattern || seen);
            possible.then_some(block)
        })
        .collect::<Vec<_>>()
        .join("\n\n"))
}

fn highlighter(source: &str) -> Result<Highlighter, String> {
    let query = applicable(source)?;
    let grammar = CompiledGrammar::new(GrammarConfig {
        language: lang_swift::language().into(),
        highlights_query: &query,
        injections_query: lang_swift::INJECTIONS_QUERY,
        locals_query: lang_swift::LOCALS_QUERY,
    })
    .map_err(|e| e.to_string())?;
    let store = Arc::new(GrammarStore::new());
    store.insert("swift", Arc::new(grammar));
    Ok(Highlighter::with_store(store))
}

/// Use the standard Swift grammar, capture normalization and ABI vocabulary.
pub fn analyze(source: &str) -> Result<super::Analysis, String> {
    super::guarded(|| {
        let spans = highlighter(source)?
            .highlight_spans("swift", source)
            .map_err(|e| e.to_string())?;
        let spans = arborium_highlight::spans_to_flat_tokens(source, spans)
            .into_iter()
            .map(|token| {
                let tag = arborium_theme::tag_to_name(token.tag).unwrap_or(token.tag);
                (token.start as usize, token.end as usize, tag.to_owned())
            })
            .collect();
        Ok(super::Analysis { spans })
    })
}

#[cfg(test)]
mod tests;
