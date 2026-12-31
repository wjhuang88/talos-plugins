"""Only the read-only Sway and private login1 peers of verify.sh."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
import struct

from check_computer_session import require
from driver import MODE, until
from qualify_computer_actions import change, line
from qualify_computer_buttons import observe
from wayland import connect, decode


def captures():
    data = Path("/tmp/captures").read_bytes()
    require(data == b"capture()\n" * data.count(b"\n"), "unrecognized capture trace")
    return data.count(b"\n")


def message(reader, event):
    magic, size, kind = struct.unpack("=6sII", reader.read(14))
    require(magic == b"i3-ipc" and kind == event and 0 < size <= 256, "unexpected scene message")
    return decode(reader.read(size))


@contextmanager
def events(server):
    with connect(server.path, server.pid) as sock, sock.makefile("rb") as reader:
        body = b'["talos_scene_v1"]'
        sock.sendall(struct.pack("=6sII", b"i3-ipc", len(body), 2) + body)
        require(message(reader, 2) == {"success": True}, "missing scene subscription")
        yield reader


def late_popup(server, app, client, request, checkpoint):
    # Map AND remove the popup during the last asynchronous lock query.
    # The observation must be refused even when the final tree looks clear.
    marker = Path("/tmp/queried")
    marker.unlink(missing_ok=True)
    with events(server) as reader, ThreadPoolExecutor(max_workers=1) as worker:
        MODE.write_text(f"after-{checkpoint}-hold")
        response = worker.submit(client.call, request, error=True)
        try:
            until(marker.exists)
            for op in ("popup", "dismiss"):
                change(app, op)
                require(message(reader, 0x80000016) == {}, "missing scene invalidation")
        finally:
            MODE.write_text("normal")
        response.result(timeout=5)


def race(server, app, client, login, case, areas):
    stage, effect = case.split("-")
    start = captures()
    count = {"capture": 0, "write": 1, "handoff": 1}[stage]
    if stage == "write":
        ref = observe(client, 400, 224, 1, areas)
        until(lambda: captures() == start + 1)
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
        late_popup(server, app, client, request, checkpoint + 1)
    client.stop(close=False)
    until(lambda: captures() == start + count)
    print(f"PASS barrier {case} captures={count} late_images=0", flush=True)
    return 0
