//! Explicit local packages. Keep release and signing inputs separate.

pub(super) struct LocalLanguage {
    pub(super) version: &'static str,
    pub(super) notices: &'static [&'static str],
}

pub(super) fn lookup(language: &str) -> Option<LocalLanguage> {
    // Each entry names one provider and all its parser and query notices.
    // The producer checks these against that package's isolated Cargo tree.
    macro_rules! languages {
        ($($id:literal $([$($extra:literal),+])?),+ $(,)?) => {
            match language {
                $($id => Some(LocalLanguage {
                    version: include_str!(concat!("../../languages/", $id, "/BUNDLE_VERSION")).trim(),
                    notices: &[
                        include_str!("../language-notices/common.txt"),
                        include_str!(concat!("../language-notices/", $id, ".txt")),
                        $($(include_str!(concat!("../language-notices/", $extra, ".txt")),)+)?
                    ],
                }),)+
                _ => None,
            }
        };
    }
    languages!("go")
}
