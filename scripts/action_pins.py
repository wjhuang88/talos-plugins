"""Check the repository's single-line Actions syntax using only the standard library."""
import re

# Review the upstream commit, release and action.yml together before editing.
PINS = (
    "actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0",
    "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1",
    "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093 # v4.3.0",
    "actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0",
    "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02 # v4.6.2",
)
PIN = re.compile(r"[\w.-]+/[\w.-]+@[0-9a-f]{40} # (?:v\d+\.\d+\.\d+|master \(\d{4}-\d\d-\d\d\))")
STEP = re.compile(r"      (?:- |  )uses: (.+)")
LOCAL = re.compile(r"    uses: \./\.github/workflows/([\w-]+\.ya?ml)")
# Reserve uses keys, explicit mapping keys and escaped keys for review.
KEY = re.compile(r"""\buses\b(?=['"]?\s*(?:[:#]|$))|^\s*(?:- +)?\?\s|"[^"]*\\[^"]*"\s*:""", re.I)


def check_action_pins(root):
    """Check all direct references, including jobs in local reusable workflows."""
    directory = root / ".github/workflows"
    files = {p.name: p for p in directory.iterdir() if p.suffix.lower() in (".yml", ".yaml")}
    if not PINS or not all(PIN.fullmatch(p) for p in PINS) or len({p.split()[0] for p in PINS}) != len(PINS):
        raise ValueError("Malformed or duplicate Action pin in scripts/action_pins.py")
    if any(path.is_symlink() or not path.is_file() for path in files.values()):
        raise ValueError("Expected regular workflow files")
    sources = {name: path.read_text(encoding="utf-8-sig").splitlines() for name, path in files.items()}
    used = set()
    for name, lines in sorted(sources.items()):
        for number, line in enumerate(lines, 1):
            if line.lstrip().startswith("#") or not KEY.search(line):
                continue
            local = LOCAL.fullmatch(line)
            if local and local[1] != name and "  workflow_call:" in sources.get(local[1], ()):
                continue
            step = STEP.fullmatch(line)
            if not step or step[1] not in PINS:
                raise ValueError(f"{name}:{number}: expected a reviewed Action SHA and version "
                                 "or a local reusable workflow. See scripts/action_pins.py")
            used.add(step[1])
    unused = set(PINS) - used
    if unused:
        raise ValueError(f"Unused Action pins: {sorted(unused)}")
