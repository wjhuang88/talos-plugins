"""Build an isolated compositor locally. Never install, launch or download it."""
import argparse
import hashlib
import io
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

REVISION = "88869399f421d9180dd8b6ed0b5a1f4a3585d252"
ARCHIVE = "ce99acaba09282e565313699636f767a62c4d6aa772c036b3dd26762be8e0676"
LICENSE = "bd35722bff46327f5eded1d211207277bbe043d2a22048b282c42ef801593b8b"
IPC = "9745a98ebc60fa828516e40e2ba38d2e5d0df0387be3a91953b10fb16f4f84a8"
EVENTS = "2af7f2449cf42474ab17678133fe5425fb80f5ed749234ae0022b3761a4a4d9c"
SERVER = "3b7d2c5a6c85a000e3f953fef6b4886b1341c7e8189cf74098d53382b2edd318"


def verified(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise SystemExit(f"Unexpected source bytes in {path.name}")
    return data


def change(path, digest, key, replacement, *extra):
    text = verified(path, digest).decode()
    if digest == IPC:
        # libinput 1.33 adds two values after the 1.12 release. Preserve
        # Sway's "unknown" default for these read-only input descriptions.
        for selector in ("tap_get_button_map", "scroll_get_method"):
            switch = f"switch (libinput_device_config_{selector}(device)) {{"
            if text.count(switch) != 1:
                raise SystemExit("Unexpected libinput selector")
            text = text.replace(switch, switch + "\n\t\tdefault: break;")
    for name, value in ((key, replacement), *extra):
        if text.count(name) != 1:
            raise SystemExit("Sway source drift")
        text = text.replace(name, value)
    path.write_text(text)


def build(archive, dest):
    if dest.exists():
        raise SystemExit("Use a fresh output directory")
    data = verified(archive, ARCHIVE)
    if subprocess.check_output(["pkg-config", "--modversion", "wlroots-0.20"]).strip() != b"0.20.3":
        raise SystemExit("Expected wlroots 0.20.3")
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            tar.extractall(tmp, filter="data")
        source = Path(tmp) / f"sway-{REVISION}"
        license_text = verified(source / "LICENSE", LICENSE)
        header = Path(__file__).with_name("talos-view.h")
        shutil.copyfile(header, source / "sway/talos-view.h")
        start = "static void ipc_json_describe_view(struct sway_container *c, json_object *object) {"
        change(source / "sway/ipc-json.c", IPC, start,
               '#include "talos-view.h"\n\n' + start + "\n\ttalos_describe_scene(c, object);")
        hook = "\tif (!wlr_subcompositor_create(server->wl_display)) {"
        after_lock_init = "\tif (!sway_ext_workspace_init()) {"
        change(source / "sway/server.c", SERVER, hook,
               "\textern void talos_watch(struct wlr_compositor *);\n"
               "\ttalos_watch(server->compositor);\n" + hook,
               (after_lock_init,
                "\textern void talos_watch_lock(struct wlr_session_lock_manager_v1 *);\n"
                "\ttalos_watch_lock(server->session_lock.manager);\n" + after_lock_init))
        events = header.with_name("talos-event.h")
        shutil.copyfile(events, source / "sway/talos-event.h")
        before = "void ipc_event_workspace("
        release = "list_free(ipc_client_list);"
        first = 'if (strcmp(event_type, "workspace") == 0) {'
        change(source / "sway/ipc-server.c", EVENTS, before, '#include "talos-event.h"\n' + before,
               (release, release + "\n\tipc_client_list = NULL;"),
               (first, 'if (strcmp(event_type, "talos_scene_v1") == 0) {\n'
                       '\t\t\t\tclient->subscribed_events |= event_mask(TALOS_SCENE_EVENT);\n'
                       '\t\t\t} else ' + first))
        out = Path(tmp) / "out"
        subprocess.run(["meson", "setup", "--wrap-mode=nofallback", "-Dswaynag=false",
                        "-Dswaybar=false", "-Dman-pages=disabled", out, source], check=True)
        subprocess.run(["ninja", "-C", out, "sway/sway"], check=True)
        dest.mkdir(mode=0o700)
        (dest / "LICENSE").write_bytes(license_text)
        program = dest / "sway"
        shutil.copy(out / "sway/sway", program)
        print(f"Sway {REVISION} with read-only talos_scene_v1")
        for item in (archive, header, events, Path(__file__), program):
            print(hashlib.sha256(item.read_bytes()).hexdigest(), item.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    build(args.archive, args.dest)
