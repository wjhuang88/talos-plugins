//! Compiling all of Swift's structural highlight patterns exceeds the host
//! budget even on empty input. Evaluate five simple identifier paths while
//! walking the bounded tree. Keep the original captures and their priorities.

use arborium::{GrammarStore, Highlighter, lang_swift};
use arborium_highlight::{
    Span,
    tree_sitter::{CompiledGrammar, GrammarConfig},
};
use std::sync::Arc;

struct PathCapture {
    parents: Vec<&'static str>,
    capture: &'static str,
    index: u32,
}

// Recognize only a chain of named nodes ending in one captured identifier.
// Fields, alternatives, predicates and any other syntax stay in Tree-sitter.
fn identifier_path(block: &'static str, index: u32) -> Option<PathCapture> {
    let mut lines = block
        .lines()
        .map(|line| {
            line.split_once(';')
                .map_or(line, |(prefix, _)| prefix)
                .trim()
        })
        .filter(|line| !line.is_empty())
        .collect::<Vec<_>>();
    let tail = lines.pop()?.strip_prefix("(simple_identifier) @")?;
    let capture = tail.trim_end_matches(')');
    if tail.len() - capture.len() != lines.len()
        || capture.is_empty()
        || !capture.bytes().all(|b| b.is_ascii_lowercase() || b == b'.')
    {
        return None;
    }
    let parents: Vec<_> = lines
        .into_iter()
        .map(|s| s.strip_prefix('('))
        .collect::<Option<_>>()?;
    match parents.as_slice() {
        ["function_declaration"]
        | ["navigation_expression", "navigation_suffix"]
        | ["call_expression"]
        | ["call_expression", "prefix_expression"]
        | [
            "call_expression",
            "navigation_expression",
            "navigation_suffix",
        ] => Some(PathCapture {
            parents,
            capture,
            index,
        }),
        _ => None,
    }
}

fn plan() -> (String, Vec<PathCapture>) {
    let mut paths = Vec::new();
    let mut query = String::new();
    for (index, block) in lang_swift::HIGHLIGHTS_QUERY.split("\n\n").enumerate() {
        if let Some(path) = identifier_path(block, index as u32) {
            // Leave an uncaptured root so later pattern indices do not move.
            query.push('(');
            query.push_str(path.parents[0]);
            query.push(')');
            paths.push(path);
        } else {
            query.push_str(block);
        }
        query.push_str("\n\n");
    }
    (query, paths)
}

fn path_captures(source: &str, paths: &[PathCapture]) -> Result<Vec<Span>, String> {
    let mut spans = Vec::new();
    let tree = super::parse_builtin("swift", source)?;
    let mut cursor = tree.walk();
    let mut ancestors = Vec::new();
    'walk: loop {
        let node = cursor.node();
        let kind = node.kind();
        if kind == "simple_identifier" && node.is_named() {
            for path in paths {
                if ancestors.ends_with(&path.parents) {
                    spans.push(Span {
                        start: node.start_byte() as u32,
                        end: node.end_byte() as u32,
                        capture: path.capture.to_owned(),
                        pattern_index: path.index,
                    });
                }
            }
        }
        if cursor.goto_first_child() {
            ancestors.push(if node.is_named() { kind } else { "" });
            continue;
        }
        while !cursor.goto_next_sibling() {
            if !cursor.goto_parent() {
                break 'walk;
            }
            ancestors.pop();
        }
    }
    Ok(spans)
}

fn captures(source: &str) -> Result<Vec<Span>, String> {
    let (query, paths) = plan();
    let mut spans = path_captures(source, &paths)?;
    let grammar = CompiledGrammar::new(GrammarConfig {
        language: lang_swift::language().into(),
        highlights_query: &query,
        injections_query: lang_swift::INJECTIONS_QUERY,
        locals_query: lang_swift::LOCALS_QUERY,
    })
    .map_err(|e| e.to_string())?;
    let store = Arc::new(GrammarStore::new());
    store.insert("swift", Arc::new(grammar));
    spans.extend(
        Highlighter::with_store(store)
            .highlight_spans("swift", source)
            .map_err(|e| e.to_string())?,
    );
    Ok(spans)
}

/// Use the standard Swift grammar, capture normalization and ABI vocabulary.
pub fn analyze(source: &str) -> Result<super::Analysis, String> {
    super::guarded(|| {
        let spans = arborium_highlight::spans_to_flat_tokens(source, captures(source)?)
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
