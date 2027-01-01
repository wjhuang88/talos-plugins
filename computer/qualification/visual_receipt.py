"""Read a local qualification pipe. No process launch, terminal dump or file writes."""
import os
from pathlib import Path
import re
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

from check_computer_session import candidate_report, digest
from test_computer_fixture import COMPUTER, REPO, WINDOWS, check

BUTTONS = ("deny secure-before cover-before click margin stale relist unsupported rename duplicate "
           "move move-window disable focus resize secure cover lost").split()
APPKIT = ("all sample insert masked axis range select move focus plain ignore-scroll ignore-up wrong-key lost").split()
GTK = ("rich-protected rich-hidden tail-protected tail-hidden all sample insert plain masked click-scroll axis "
       "focus select selection move range hidden-key hidden-insert protected-key protected-insert private "
       "ignore divert lost").split()
SEMANTIC = "success deny wrong-role reobserve rename duplicate move resize child disable replace guard lost".split()
VISUAL = ("success sample stop occlusion cover disabled-overlay stale semantic outside button move resize child "
          "disable replace change-focus guard dialog selection password repaint lost exit expires "
          "ignore-wheel ignore-edit").split()
PROBE = "PASS AppKit metadata and filter only, clicks=0 guard=0"
HASH = r"([a-f0-9]{64})"
REFUSALS = ("unexpected capabilities", "missing application event", "unexpected GTK window",
            "inactive or unconfirmed graphical login", "unexpected parallel login",
            "requires a dedicated graphical login", "unexpected local socket",
            "requires a dedicated local user bus and login", "expected dedicated Sway",
            "expected local X11", "no unique eligible window", "missing independent visual effect",
            "unexpected GTK effect", "unexpected editor, key, bar or neighbor effect")
OUTPUTS = {"macos": "tested-mac-full", "windows": "tested-win-full", "windows-second": "tested-win-full",
           "x11": "tested-linux-x11", "wayland": "tested-linux-wayland"}


def projection(route, source):
    # Every expression is built only from closed constants and the validated SHA.
    if route == "macos":
        yield "buttons", rf"Source {source} macOS [0-9.]{{1,20}} (?:aarch64|x86_64)-apple-darwin fixture {HASH}"
        for case in BUTTONS:
            if case == "click":
                yield "metadata", PROBE
            images = 0 if case in BUTTONS[:3] else 2 if case == "stale" else 1
            clicks = int(case in ("click", "lost"))
            yield case, f"PASS buttons {case} scale=([12]) images={images} clicks={clicks} guard=0"
        yield "full", "Local full AppKit fixture SHA-256 " + HASH
        for case in APPKIT:
            images = {"all": 10, "sample": 4}.get(case, 1)
            yield case, f"PASS full AppKit {case} scale=([12]) images={images} guard=0"
    elif route in ("windows", "windows-second"):
        prefix = rf"Source {source} Windows [0-9]{{1,6}}(?:\.[0-9]{{1,8}}){{2,3}} "
        yield "semantic", prefix + "fixture " + HASH
        display = r"session=(?P<session>[1-9][0-9]{0,9}) dpi=(?P<dpi>[1-9][0-9]{1,2})"
        for case in SEMANTIC:
            clicks = int(case in ("success", "lost"))
            edits = int(case == "success")
            events = "[1-9][0-9]{0,6}" if edits else "0"
            yield case, (f"PASS {case} {display} clicks={clicks} edits={edits} "
                         f"notifications={events} other=0 guard=0")
        yield "visual", prefix + "visual fixture " + HASH
        for case in VISUAL + (["other-monitor"] if route == "windows-second" else []):
            pictures = {"success": 4, "sample": 4, "password": 0, "stale": 2}.get(case, 1)
            ones = {"success": 7, "lost": 2, "ignore-wheel": 1}.get(case, 0)
            counts = " ".join(["1"] * ones + ["0"] * (7-ones))
            if case == "sample":
                counts = "0 1 1 1 1 1 1"
            yield case, f"PASS visual {case} {display} pictures={pictures} counts={counts} other=0 guard=0"
    elif route in ("x11", "wayland"):
        yield "build", rf"Source {source} Linux (?:x86_64|aarch64)-unknown-linux-musl {route}"
        yield "gtk", f"Local {route} GTK fixture SHA-256 " + HASH
        for case in GTK:
            images = 0 if case in GTK[:4] else {"all": 10, "sample": 4, "plain": 3}.get(case, 1)
            scale = "([12])" if route == "x11" else "(1)"
            yield case, f"PASS {route} {case} scale={scale} images={images} guard=0"


def summarize(stream, route, source):
    if route not in OUTPUTS or not re.fullmatch(r"[a-f0-9]{40}", source):
        return None
    expected = list(projection(route, source))
    count = done = 0
    error = exit_seen = False
    display = target = session = windows_version = None
    for raw in stream:
        if not raw.endswith(b"\n") or exit_seen:
            error = True
            continue
        line = raw[:-1].removesuffix(b"\r").decode("ascii", errors="replace")
        if line.startswith("Qualification exit="):
            exit_seen = True
            error |= line != "Qualification exit=0"
        elif line.startswith("ValueError: AppKit metadata probe stopped at containing-layer"):
            print("Stopped at containing-layer", flush=True)
            error = True
        elif line.startswith("ValueError: ") and line[12:] in REFUSALS:
            print("Stopped at", line[12:], flush=True)
            error = True
        elif reason := re.fullmatch(r"ValueError: fixture request [0-9]{1,3} failed with "
                                    r"(stale_target|unsupported|cancelled_before_effect|indeterminate|partial_effect)", line):
            print("Stopped at", reason[1], flush=True)
            error = True
        elif line.startswith(("ValueError:", "Traceback (most recent call last):")):
            error = True
        elif line.startswith(("PASS ", "Source ", "Local full AppKit ", "Local x11 ", "Local wayland ")):
            if error or done == len(expected):
                error = True
                continue
            stage, pattern = expected[done]
            match = re.fullmatch(pattern, line)
            if not match:
                error = True
                continue
            if line.startswith("Source "):
                target = WINDOWS if route.startswith("windows") else line.split()[4 if route == "macos" else 3]
                if target == WINDOWS:
                    version = line.split()[3]
                    if windows_version not in (None, version):
                        error = True
                        continue
                    windows_version = version
                if stage == "visual":
                    # The semantic process uses Graphics.DpiX, which can
                    # be virtualized. The visual form is Per-Monitor V2.
                    print(f"Checked semantic dpi={display}", flush=True)
                    display = None
            if line.startswith("PASS ") and line != PROBE:
                if target == WINDOWS:
                    observed = int(match["dpi"])
                    low, high = (96, 480) if line.startswith("PASS visual ") else (48, 768)
                    if not low <= observed <= high or session not in (None, match["session"]):
                        error = True
                        continue
                    session = match["session"]
                else:
                    observed = int(match[1])
                if display not in (None, observed):
                    error = True
                    continue
                display = observed
                count += 1
                print(f"Checked {count} {stage}", flush=True)
            elif line == PROBE:
                print("Checked AppKit metadata", flush=True)
            elif match.groups():
                print(f"Checked {stage} fixture SHA-256 {match[1]}", flush=True)
            done += 1
    if error or not exit_seen or done != len(expected):
        stage = expected[done][0] if done < len(expected) else "exit"
        print(f"Incomplete after {count} cases, pending {stage}. No retry.")
        return None
    return target, display, count


def artifacts(route, source, target):
    # Independently check only the local producer's files after the run.
    visual = target != WINDOWS
    folder = REPO / "target" / OUTPUTS[route]
    archive, data, _ = candidate_report(folder, target, source, None, None, actions=True, visual=visual)
    name = "talos-computer-helper" + ("" if visual else ".exe")
    helper = COMPUTER / "target" / target / "release" / name
    if (helper.is_symlink() or helper.stat().st_size != data["helper_bytes"]
            or digest(helper) != data["helper_sha256"]
            or check(archive, target, helper, session=True, actions=True, visual=visual) != data["sha256"]):
        raise ValueError
    for key in ("sha256", "helper_sha256", "lock_sha256", "notices_sha256"):
        print(key, data[key])


def main():
    if len(sys.argv) != 2 or not sys.flags.isolated or sys.stdin.isatty():
        return 2
    route, source = sys.argv[1], os.environ.get("SOURCE", "")
    result = summarize(sys.stdin.buffer, route, source)
    if result is None:
        return 1
    target, display, count = result
    try:
        artifacts(route, source, target)
    except Exception:
        print("Local package verification failed. No retry.")
        return 1
    unit = "dpi" if target == WINDOWS else "scale"
    print(f"Complete {source} {target} {route} {unit}={display} cases={count} guard=0")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
