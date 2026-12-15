//! Build the author's binary input from the plain-text example.
use std::{error::Error, fs::File, io::Write};

fn main() -> Result<(), Box<dyn Error>> {
    let args: Vec<_> = std::env::args_os().skip(1).collect();
    let [output] = args.as_slice() else {
        return Err("expected one new WASM file path".into());
    };
    let module = wat::parse_str(include_str!("../../examples/plain-text/provider.wat"))?;
    File::create_new(output)?.write_all(&module)?;
    Ok(())
}
