//! Check the static ELF64 build profile of the two Computer Linux packages.
//! Only the reviewed build record can identify the source, features and libc.

const ET_EXEC: u16 = 2;
const ET_DYN: u16 = 3;
const PT_LOAD: u32 = 1;
const PT_DYNAMIC: u32 = 2;
const PT_INTERP: u32 = 3;
const PF_X: u32 = 1;
const DT_NULL: u64 = 0;
const DT_NEEDED: u64 = 1;
const DT_FLAGS_1: u64 = 0x6fff_fffb;
const DF_1_PIE: u64 = 0x0800_0000;

fn field<const N: usize>(data: &[u8], offset: usize) -> Option<[u8; N]> {
    data.get(offset..)?.first_chunk().copied()
}

fn range(data: &[u8], offset: u64, size: u64) -> Option<&[u8]> {
    data.get(usize::try_from(offset).ok()?..)?
        .get(..usize::try_from(size).ok()?)
}

// Static PIE uses PT_DYNAMIC for relocations, without an interpreter or shared libraries.
fn static_pie(table: &[u8]) -> Option<bool> {
    let (items, tail) = table.as_chunks::<16>();
    if table.len() > 65536 || !tail.is_empty() {
        return None;
    }
    let mut pie = false;
    for item in items {
        match u64::from_le_bytes(field(item, 0)?) {
            DT_NULL => return Some(pie),
            DT_NEEDED => return None,
            DT_FLAGS_1 => pie = u64::from_le_bytes(field(item, 8)?) & DF_1_PIE != 0,
            _ => {}
        }
    }
    None
}

pub(super) fn static_executable(data: &[u8], machine: u16) -> Option<()> {
    let kind = u16::from_le_bytes(field(data, 16)?);
    let entry = u64::from_le_bytes(field(data, 24)?);
    let offset = u64::from_le_bytes(field(data, 32)?);
    let count = u16::from_le_bytes(field(data, 56)?);
    if !data.starts_with(b"\x7fELF\x02\x01\x01")
        || !matches!(data.get(7)?, 0 | 3)
        || !matches!(kind, ET_EXEC | ET_DYN)
        || u16::from_le_bytes(field(data, 18)?) != machine
        || u32::from_le_bytes(field(data, 20)?) != 1
        || entry == 0
        || offset < 64
        || u16::from_le_bytes(field(data, 52)?) != 64
        || u16::from_le_bytes(field(data, 54)?) != 56
        || !(1..=1024).contains(&count)
    {
        return None;
    }
    let headers = range(data, offset, u64::from(count) * 56)?;
    let mut executable_entry = false;
    let mut pie = None;
    for header in headers.as_chunks::<56>().0 {
        let start = u64::from_le_bytes(field(header, 8)?);
        let size = u64::from_le_bytes(field(header, 32)?);
        let payload = range(data, start, size)?;
        match u32::from_le_bytes(field(header, 0)?) {
            PT_INTERP => return None,
            PT_DYNAMIC if pie.is_some() => return None,
            PT_DYNAMIC => pie = Some(static_pie(payload)?),
            PT_LOAD => {
                if size > u64::from_le_bytes(field(header, 40)?) {
                    return None;
                }
                let address = u64::from_le_bytes(field(header, 16)?);
                executable_entry |= u32::from_le_bytes(field(header, 4)?) & PF_X != 0
                    && entry.checked_sub(address).is_some_and(|n| n < size);
            }
            _ => {}
        }
    }
    (executable_entry && (kind == ET_EXEC || pie == Some(true))).then_some(())
}
