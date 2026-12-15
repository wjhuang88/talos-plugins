//! Optional source-only python provider using the existing Arborium grammar.

talos_language_guest::export_provider!("python", crate::analyze);

/// Highlight source with the same grammar and captures as the built-in provider.
pub fn analyze(source: &str) -> Result<talos_language_guest::Analysis, String> {
    talos_language_guest::analyze("python", source)
}

#[cfg(test)]
mod tests {
    #[test]
    fn highlights_the_function_after_a_comment() {
        let source = "# def fake():\ndef \u{4e2d}\u{6587}():\n    pass";
        let analysis = super::analyze(source).expect("valid python source");
        let functions: Vec<_> = analysis
            .spans
            .iter()
            .filter(|(_, _, tag)| tag == "function")
            .map(|(start, end, _)| &source[*start..*end])
            .collect();
        assert_eq!(functions, ["\u{4e2d}\u{6587}"]);
    }
}
