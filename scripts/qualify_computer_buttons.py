"""Independent in-memory checks for the masked Unix fixtures."""
import struct
import time
import uuid
import zlib

from check_computer_session import require
from qualify_computer_actions import Session, change, line, visual_sequence

MAC_CASES = ("deny", "secure-before", "cover-before", "click", "margin", "stale", "relist",
             "unsupported", "rename", "duplicate", "move", "move-window", "disable",
             "focus", "resize", "secure", "cover", "lost")


def rgb(png, width, height):
    """Validate one bounded RGB PNG. Never echo or save the data."""
    require(0 < width <= 2048 and 0 < height <= 2048 and width * height <= 4_000_000
            and 45 <= len(png) <= 2 * 1024**2 and png[:8] == b"\x89PNG\r\n\x1a\n", "bad PNG envelope")
    offset = 8
    for kind in (b"IHDR", b"IDAT", b"IEND"):
        require(offset + 12 <= len(png), "short PNG chunk")
        length = int.from_bytes(png[offset:offset+4], "big")
        end = offset + 8 + length
        require(png[offset+4:offset+8] == kind and end + 4 <= len(png)
                and zlib.crc32(png[offset+4:end]) == int.from_bytes(png[end:end+4], "big"),
                "bad PNG chunk")
        data = png[offset+8:end]
        if kind == b"IHDR":
            require(data == struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0), "bad RGB header")
        elif kind == b"IDAT":
            decoder = zlib.decompressobj()
            size = (width*3 + 1) * height
            pixels = decoder.decompress(data, size + 1)
            require(len(pixels) == size and decoder.eof and not decoder.unused_data
                    and not decoder.unconsumed_tail, "unexpected PNG payload")
        else:
            require(not data and end + 4 == len(png), "trailing PNG metadata")
        offset = end + 4
    return pixels


def verify_mask(png, width, height, areas):
    """Coordinates come from the target, independently of the helper."""
    data = rgb(png, width, height)
    stride = width*3 + 1
    for y in range(height):
        row = bytearray(data[y*stride:(y+1)*stride])
        for left, top, right, bottom in areas:
            require(0 <= left < right <= width and 0 <= top < bottom <= height, "invalid fixture geometry")
            if top <= y < bottom:
                row[1+3*left:1+3*right] = bytes(3*(right-left))
        require(not any(row), "unexpected pixels outside approved interiors")
    require(len(areas) in (2, 3), "unexpected regions")
    if len(areas) == 3:
        left, top, right, bottom = areas[2]
        values = set(data[y*stride + 1 + 3*x] for y in range(top, bottom) for x in range(left, right))
        require(max(values)-min(values) >= 16, "missing scrollbar")
    for (left, top, right, bottom), channel in zip(areas[:2], (2, 1), strict=True):
        offset = ((top+bottom)//2)*stride + 1 + 3*(left + (right-left)//4)
        color = data[offset:offset+3]
        require(color[channel] > 160 and max(v for i, v in enumerate(color) if i != channel) < 100,
                "button color or orientation mismatch")


def observe(client, width, height, scale, areas):
    start = time.monotonic()
    result = client.call({"observe": client.window})
    view = result["observed"]
    obs = view["observation"]
    client.fresh(obs["observation"])
    identity = uuid.UUID(obs["observation"])
    size = view["png_bytes"]
    require(type(size) is int and 45 <= size <= 2 * 1024**2
            and set(result) == {"observed"} and obs == dict(window=client.window, observation=str(identity))
            and identity.version == 4 and identity not in client.observations
            and all(type(view[k]) is int for k in ("width", "height", "scale_milli"))
            and view == dict(observation=obs, width=width, height=height, scale_milli=scale*1000,
                             elements=[], png_bytes=size), "bad observation receipt")
    client.observations.add(identity)
    data = client.child.stdout.read(size)
    require(len(data) == size and time.monotonic() - start < 15, "incomplete or late PNG")
    verify_mask(data, width, height, areas)
    return obs


def unix_sample(app, client, image, scroll_at, click_at, pair, *, appkit=False):
    """The fixture reads its own scrollbar, receiver, editor and protected neighbor."""
    def confirm(name):
        if name == "scroll":
            change(app, "check-scroll")
        elif name == "click":
            require(line(app) == ("INVOKED 1" if appkit else "CLICK 1"), "wrong visual effect")
        elif name == "press_key":
            pair(app, "right", 1)
            if appkit:
                change(app, "edit")
        else:
            change(app, "check-insert")

    visual_sequence(client, lambda _: image(), scroll_at, click_at, confirm)
    return "1 0 1 1 6 1 1 3"


def drive(client, app, case, width, height, scale, areas):
    if case == "deny":
        client.stop()
        return 0
    if case in ("cover-before", "secure-before"):
        change(app, case.removesuffix("-before"))
        client.call({"observe": client.window}, error=True)
        client.stop(close=False)
        return 0
    obs = observe(client, width, height, scale, areas)
    left, top, right, bottom = areas[0]
    x, y = (left+right)//2, (top+bottom)//2
    if case == "margin":
        x, y = 0, 0
    target = dict(pixel=dict(observation=obs, x=x, y=y))
    click = {"click": {"target": target}}
    if case == "lost":
        client.discard(click)
        require(line(app) == "INVOKED 1", "missing effect after lost receipt")
        client.child.kill()
        client.child.wait(timeout=5)
        return 1
    if case == "click":
        require(client.call(click) == {"completed": {}} and line(app) == "INVOKED 1", "wrong button effect")
        # A consumed point cannot be repeated.
    elif case == "stale":
        observe(client, width, height, scale, areas)
    elif case == "relist":
        client.call({"list_windows": {"session": client.session}})
    elif case == "unsupported":
        client.call({"scroll": {"target": target, "horizontal": 0, "vertical": 1}}, error="stale_target")
        client.stop(close=False)
        return 0
    elif case != "margin":
        change(app, case)
    client.call(click, error=True)
    client.stop(close=False)
    return int(case == "click")


def exercise_buttons(binary, helper, case):
    from qualify_computer_ax_actions import finish, process
    require(case in MAC_CASES, "unknown AppKit case")
    with process(binary, "--isolated") as app:
        ready = line(app).split()
        require(len(ready) == 5 and ready[:3] == ["READY", str(app.pid), "400"]
                and app.poll() is None, "unrecognized AppKit target")
        h, scale = map(int, ready[3:])
        require(210 <= h <= 260 and scale in (1, 2), "unexpected AppKit size")
        # NSView has a bottom-left origin. AX and the RGB buffer start at the top left.
        areas = [tuple(n*scale for n in (x+4, h-y-44, x+132, h-y-4)) for x, y in [(24, 120), (220, 24)]]
        with process(helper, "--actions", str(app.pid)) as child:
            client = Session(child, require_visual=True)
            count = drive(client, app, case, 400*scale, h*scale, scale, areas)
        finish(app, count, 0)
    print(f"PASS buttons {case} scale={scale} images={len(client.observations)} clicks={count} guard=0", flush=True)
