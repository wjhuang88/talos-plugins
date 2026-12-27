//! Swift uses the same source queries with a bounded highlight compilation pass.

pub use talos_language_guest::swift::analyze;
talos_language_guest::export_provider!("swift", crate::analyze);
