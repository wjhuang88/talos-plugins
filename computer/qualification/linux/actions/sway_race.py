"""Only the disposable, nested Sway and private login1 of verify.sh."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import os
from pathlib import Path
import struct
import subprocess

from check_computer_session import require
from driver import MODE, until
from qualify_computer_actions import change, line
from qualify_computer_buttons import observe
from wayland import connect, decode


def trace():
    data = Path("/tmp/captures").read_bytes()
    lines = data.splitlines(keepends=True)
    require(set(lines) <= {b"capture()\n", b"destroy()\n"}, "unrecognized capture trace")
    return lines.count(b"capture()\n"), lines.count(b"destroy()\n")


@contextmanager
def lock_client(server, fence=False):
    require(__file__ == "/fixture/sway_race.py" and str(server.pid) == os.environ["FIXTURE_SERVER"]
            and os.readlink(f"/proc/{server.pid}/exe") == "/sway", "not the nested test compositor")
    with connect("/tmp/runtime/wayland-1", server.pid) as display:
        fd = display.fileno()
        with subprocess.Popen(["/scene-check", "--fence" if fence else "--isolated"],
                              env=dict(FIXTURE_SERVER=str(server.pid), WAYLAND_SOCKET=str(fd)),
                              pass_fds=(fd,), stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
            if not fence:
                require(line(child) == "LOCKED", "missing compositor lock")
            try:
                yield
            finally:
                if not fence:
                    child.stdin.write(b"1")
                    child.stdin.flush()
                require(child.wait(timeout=3) == 0, "scene client failed")


def captures(server):
    # Wait for the next fence on the same filtered stream even for zero
    # captures. A lagging trace reader cannot turn a late read into a pass.
    _, previous = trace()
    with lock_client(server, fence=True):
        pass
    until(lambda: trace()[1] == previous + 1)
    return trace()[0]


def message(reader, event):
    magic, size, kind = struct.unpack("=6sII", reader.read(14))
    require(magic == b"i3-ipc" and kind == event and 0 < size <= 256, "unexpected scene message")
    return decode(reader.read(size))


@contextmanager
def events(server):
    with connect(server.path, server.pid) as sock, sock.makefile("rb") as reader:
        body = b'["talos_scene_v2"]'
        sock.sendall(struct.pack("=6sII", b"i3-ipc", len(body), 2) + body)
        require(message(reader, 2) == {"success": True}, "missing scene subscription")
        yield reader


def late_change(server, app, client, request, checkpoint, effect):
    # Invalidate during the last asynchronous login query. In one case
    # a popup also disappears before the reply. In the other Sway locks
    # without mapping any surface, while the private login stays active.
    marker = Path("/tmp/queried")
    marker.unlink(missing_ok=True)
    with events(server) as reader, ThreadPoolExecutor(max_workers=1) as worker:
        MODE.write_text(f"after-{checkpoint}-hold")
        response = worker.submit(client.call, request, error=True)
        try:
            until(marker.exists)
            if effect == "native":
                with lock_client(server):
                    require(message(reader, 0x80000016) == {}, "missing native lock invalidation")
                    MODE.write_text("normal")
                    response.result(timeout=5)
                return
            for op in ("popup", "dismiss"):
                change(app, op)
                require(message(reader, 0x80000016) == {}, "missing scene invalidation")
        finally:
            MODE.write_text("normal")
        response.result(timeout=5)


def race(server, app, client, login, case, areas):
    stage, effect = case.split("-")
    start = captures(server)
    count = {"capture": 0, "write": 1, "handoff": 1}[stage]
    if stage == "write":
        ref = observe(client, 400, 224, 1, areas)
        require(captures(server) == start + 1, "wrong initial capture count")
        request = {"click": {"target": {"pixel": dict(observation=ref, x=200, y=56)}}}
    else:
        request = {"observe": client.window}
    checkpoint = {"capture": 10, "write": 9, "handoff": 23}[stage]
    if effect == "lock":
        # Stop only our private Sway during the final synchronous GET_TREE.
        MODE.write_text(f"after-{checkpoint}-pause")
        client.call(request, error=True)
        require(line(login) == "LOCKED" and line(login) == "RESUMED" and MODE.read_text() == "locked",
                "missing late lock")
    else:
        late_change(server, app, client, request, checkpoint + 1, effect)
    client.stop(close=False)
    require(captures(server) == start + count, "unexpected capture before revocation")
    print(f"PASS barrier {case} captures={count} late_images=0", flush=True)
    return 0
