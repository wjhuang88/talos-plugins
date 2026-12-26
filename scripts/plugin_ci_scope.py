"""Select independent plugin checks from a trusted base. Ambiguity selects all."""
import re
import subprocess
import sys

COMPONENTS = ("language", "computer", "browser")
SHARED = {"browser/THIRD-PARTY-NOTICES.txt", "languages/rust/BUNDLE_VERSION",
          "languages/python/BUNDLE_VERSION"}


def select(diff):
    """Read git diff --raw -z --no-renames. A rename includes a deletion."""
    fields = diff.split(b"\0")
    if not diff or fields[-1] or len(fields) % 2 != 1:
        return set(COMPONENTS)
    selected = set()
    for header, raw in zip(fields[:-1:2], fields[1::2], strict=True):
        if not re.fullmatch(rb":(?:000000 100644 [0-9a-f]+ [0-9a-f]+ A|100644 100644 [0-9a-f]+ [0-9a-f]+ M)", header):
            return set(COMPONENTS)
        path = raw.decode("utf-8", "surrogateescape")
        if (not path.isprintable() or "\\" in path or path in SHARED
                or any(part in {"", ".", ".."} for part in path.split("/"))):
            return set(COMPONENTS)
        if path in {"README.md", "AGENTS.md"} or (path.startswith("docs/") and path.endswith(".md")):
            continue
        if path.startswith("computer/"):
            selected.add("computer")
        elif path.startswith("browser/"):
            selected.add("browser")
        elif path.startswith(("languages/", "examples/")):
            selected.add("language")
        else:
            return set(COMPONENTS)
    return selected


def changes(base):
    if not re.fullmatch("[0-9a-f]{40}", base):
        return set(COMPONENTS)
    try:
        diff = subprocess.check_output(
            ["git", "diff", "--raw", "-z", "--no-renames", f"{base}...HEAD"], timeout=30)
    except (OSError, subprocess.SubprocessError):
        return set(COMPONENTS)
    return select(diff)


if __name__ == "__main__":
    required = changes(sys.argv[1])
    for component in COMPONENTS:
        print(f"{component}={str(component in required).lower()}")
