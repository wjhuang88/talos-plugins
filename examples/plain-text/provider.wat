(module
  (memory (export "memory") 1)
  (func (export "talos_language_abi_version") (result i32) i32.const 2)
  ;; The probe writes a small JSON request into the reserved input region.
  (func (export "talos_language_alloc") (param $size i32) (result i32)
    local.get $size
    i32.const 61440
    i32.gt_u
    if unreachable end
    i32.const 4096)
  (data (i32.const 1024) "\22PlainText\22")
  (func (export "talos_language_run") (param i32 i32) (result i64)
    ;; Upper 32 bits hold the byte offset, lower 32 bits the JSON length.
    i64.const 1024
    i64.const 32
    i64.shl
    i64.const 11
    i64.or))
