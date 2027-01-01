"""Offline contract data. Never import this test as a package or permission policy."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
import re
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import uuid
import zlib

from check_computer_notices import TARGETS, WORKSPACE
from check_computer_session import ACTION_CAPABILITIES, CAPABILITIES, SEMANTIC_ACTIONS, decode
import qualify_computer_actions as actions
from qualify_computer_buttons import rgb, verify_mask


DATA = WORKSPACE / "actions"
SAMPLE = decode((DATA / "visual.json").read_bytes())
NONCE = uuid.UUID("31415926-5358-4979-8323-846264338327")


def vectors(name):
    doc = decode((DATA / f"vectors/{name}.json").read_bytes())
    if doc["fixtures_only"] is not True:
        raise ValueError("expected offline vectors")
    return doc


def frame(**fields):
    body = json.dumps({"session": NONCE.hex, **fields}).encode()
    return len(body).to_bytes(4, "big") + body


def sent_requests(child):
    wire = BytesIO(child.stdin.getvalue())
    requests = []
    while prefix := wire.read(4):
        message = decode(wire.read(int.from_bytes(prefix, "big")))
        if message["type"] == "request":
            requests.append(decode(message["payload"]))
    return requests


def sent_operations(child):
    return [r["operation"] for r in sent_requests(child)]


def negotiate(payload, visual, tail=b"", *, unix_actions=False):
    # Real framed client over synthetic pipes. Leave the open/list replies untouched on refusal.
    replies = frame(type="ready", **actions.HELLO) + frame(type="result", id=1, payload=payload)
    setup = b"".join(frame(type="result", id=i, payload=json.dumps(SAMPLE[i-1]["result"])) for i in (2, 3))
    child = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(replies + setup + tail))
    with patch.object(actions.uuid, "uuid4", return_value=NONCE):
        try:
            return actions.Session(child, require_visual=visual, unix_actions=unix_actions)
        except ValueError:
            if child.stdout.tell() != len(replies) or sent_operations(child) != [{"capabilities": {}}]:
                raise AssertionError("unexpected setup exchange") from None
            raise


def recorded_batches():
    # Bind the first source commit and the TBND column in each specific handoff.
    # The same file names recur in multiple tables, often followed by helper digests.
    docs = WORKSPACE.parent / "docs"
    task = (docs / "tasks/computer-actions.md").read_text(encoding="utf-8")
    preview = (docs / "releases/computer-0.2.0-windows.md").read_text(encoding="utf-8")
    result = {}
    for name, section in {
        "preview": preview.split("## Source and device evidence\n")[1].split("## Public verification\n")[0],
        "i445": task.split("### Unpublished native packages for Talos\n")[1].split("\n#")[0],
        "buttons": task.split("## Unix button handoff for Talos\n")[1].split("\n#")[0],
        "visual": task.split("### Five visual candidates for Talos\n")[1].split("\n#")[0],
    }.items():
        source = re.search(r"\b[0-9a-f]{40}\b", section).group()
        for line in section.splitlines():
            if line.startswith("| ") and (digest := re.search(r"\b[0-9a-f]{64}\b", line)):
                for target in TARGETS:
                    if target in line.split("|")[1]:
                        key = (name, source, target)
                        if key in result:
                            raise ValueError("duplicate package receipt")
                        result[key] = digest.group()
    return result


def select(doc, case, offers):
    # The selected tuple is fixed before a reply. Only vary one property of an observed file.
    if case["select"] is None or not case.get("app_consent", True):
        return "no_exchange"
    chosen = doc["selections"][case["select"]]
    batch = doc["batches"][chosen["batch"]]
    actual = doc["batches"][case.get("actual_batch", chosen["batch"])]
    target, route = chosen["target"], chosen["route"]
    platform = {"windows": "windows", "macos": "apple", "linux": "linux", "x11": "linux",
                "wayland": "linux", "sway": "linux"}[route]
    if (platform not in target.split("-") or target != case.get("actual_target", target)
            or route != case.get("actual_route", route)
            or actual["tbnd_sha256"].get(target) != batch["tbnd_sha256"][target]):
        return "no_exchange"
    reply = offers[case["offer"]]
    if chosen["selector"] not in reply["matches"]:
        return "reject_offer"
    ceiling = offers[batch["ceilings"][route]]["result"]["capabilities"]
    if not set(reply["result"]["capabilities"]) <= set(ceiling):
        return "over_ceiling"
    return "matched"


def projected(doc, case, bindings, offers):
    if select(bindings, case, offers) != "matched":
        return []
    filters = doc["filters"]
    eligible = set(doc["eligible"][case["state"]])
    if set(case["image"]) != {"capture", "disclose", "compatible"}:
        if bindings["selections"][case["select"]]["selector"] == "visual":
            return []
        eligible.difference_update(filters["visual"])
    for field in ("intent", "grant", "model"):
        eligible.intersection_update(filters[case[field]])
    return [op for op in offers[case["offer"]]["result"]["capabilities"] if op in eligible]


class VectorTests(unittest.TestCase):
    def test_only_mask_15_matches_every_explicit_visual_selection(self):
        bindings = vectors("bindings")
        offers = {case["id"]: case for case in vectors("offers")["offers"]}
        selected = {v["route"]: k for k, v in bindings["selections"].items() if v["selector"] == "visual"}
        self.assertEqual(set(selected), {"x11", "sway", "macos", "windows"})
        full = SAMPLE[0]["result"]["capabilities"]
        self.assertEqual(full, ACTION_CAPABILITIES)
        self.assertEqual(len(full), 12)
        for mask in range(16):
            suffix = [name for i, name in enumerate(full[8:]) if mask & (1 << i)]
            result = {"capabilities": full[:8] + suffix}
            name, = [k for k, row in offers.items() if row["result"] == result]
            for route, selector in selected.items():
                with self.subTest(mask=mask, route=route):
                    case = dict(select=selector, offer=name)
                    self.assertEqual(select(bindings, case, offers), "matched" if mask == 15 else "reject_offer")
                    self.assertEqual(select(bindings, case | {"app_consent": False}, offers), "no_exchange")

        # Include every missing name, repeated name and adjacent transposition.
        for i in range(12):
            for caps in (full[:i] + full[i+1:], full[:i] + [full[i]] + full[i:]):
                with self.subTest(index=i, length=len(caps)), self.assertRaises(ValueError):
                    negotiate(json.dumps(dict(capabilities=caps)), True)
        for i in range(11):
            caps = full.copy()
            caps[i:i+2] = reversed(caps[i:i+2])
            with self.subTest(swap=i), self.assertRaises(ValueError):
                negotiate(json.dumps(dict(capabilities=caps)), True)

    def test_visual_sequence_uses_every_request_and_waits_for_independent_effects(self):
        # Use the original mock 2x1 image and opaque handles exactly as written.
        png = bytes.fromhex(vectors("images")["png_hex"])
        replies = bytearray()
        for i, pair in enumerate(SAMPLE[3:], 4):
            replies.extend(frame(type="result", id=i, payload=json.dumps(pair["result"])))
            if "observed" in pair["result"]:
                replies.extend(png)
        replies.extend(frame(type="stopped"))
        for failed in (5, 7, 9, 11, None):
            client = negotiate(json.dumps(SAMPLE[0]["result"]), True, replies)
            child = client.child
            child.wait = Mock(return_value=0)
            child.stderr = BytesIO()
            child.stdin.close = Mock()  # Keep sent frames for the exact comparison below.
            seen = []

            def picture(step):
                view = client.call({"observe": client.window})["observed"]
                self.assertEqual(child.stdout.read(view["png_bytes"]), png)
                obs = view["observation"]
                client.fresh(obs["observation"])
                client.observations.add(uuid.UUID(obs["observation"]))
                return obs

            def confirm(step):
                seen.append((step, client.count))
                if client.count == failed:
                    raise ValueError("missing effect")

            with self.subTest(failure=failed):
                if failed:
                    with self.assertRaisesRegex(ValueError, "missing effect"):
                        actions.visual_sequence(client, picture, (1, 0), (1, 0), confirm)
                    child.wait.assert_not_called()
                    child.stdin.close.assert_not_called()
                else:
                    actions.visual_sequence(client, picture, (1, 0), (1, 0), confirm)
                    child.wait.assert_called_once()
                    child.stdin.close.assert_called_once()
                self.assertEqual(sent_requests(child), [r["request"] for r in SAMPLE[:failed]])
                self.assertEqual(seen, [(next(iter(SAMPLE[i-1]["request"]["operation"])), i)
                                        for i in (5, 7, 9, 11) if not failed or i <= failed])

    def test_full_offer_still_requires_three_distinct_semantic_operations(self):
        semantic = decode((DATA / "semantic.json").read_bytes())
        visual = {next(iter(p["request"]["operation"])) for p in SAMPLE}
        self.assertEqual(set(ACTION_CAPABILITIES) - visual, {"observe_semantic", "invoke_element", "set_value"})
        tail = b"".join(frame(type="result", id=i, payload=json.dumps(p["result"]))
                        for i, p in enumerate(semantic[3:], 4)) + frame(type="stopped")
        client = negotiate(json.dumps(SAMPLE[0]["result"]), True, tail)
        client.child.wait = Mock(return_value=0)
        client.child.stderr = BytesIO()
        client.child.stdin.close = Mock()
        button, _ = client.observe()
        self.assertEqual(client.call({"invoke_element": button}), {"completed": {}})
        _, field = client.observe("已选择")
        self.assertEqual(client.call({"set_value": dict(target=field, value="目标✓")}), {"completed": {}})
        client.stop()
        self.assertEqual(sent_requests(client.child), [r["request"] for r in semantic])
        self.assertFalse(client.observations)

    def test_semantic_binding_cannot_be_reissued_as_an_image_or_element(self):
        pair = decode((DATA / "semantic.json").read_bytes())[3]
        view = pair["result"]["semantic_observed"]
        for duplicate in (view["observation"]["observation"], view["elements"][0]["element"]):
            picture = decode(json.dumps(SAMPLE[3]["result"]))
            picture["observed"]["observation"]["observation"] = duplicate
            picture["observed"].update(width=400, height=260)
            frames = frame(type="result", id=4, payload=json.dumps(pair["result"]))
            frames += frame(type="result", id=5, payload=json.dumps(picture))
            client = negotiate(json.dumps(SAMPLE[0]["result"]), True, frames + b"unread")
            client.observe()
            with self.assertRaisesRegex(ValueError, "reused reference"):
                client.picture(144)
            self.assertEqual(client.child.stdout.read(), b"unread")

    def test_all_receipts_and_existing_selectors(self):
        doc = vectors("offers")
        self.assertEqual(doc["hello"], actions.HELLO)
        self.assertEqual(doc["request"], SAMPLE[0]["request"])
        base = SEMANTIC_ACTIONS
        self.assertEqual(ACTION_CAPABILITIES[:len(base)+1], base + ["observe"])
        effects = ACTION_CAPABILITIES[len(base)+1:]
        proposed = {tuple(base): "actions"}
        for n in range(5):
            for subset in combinations(effects, n):
                label = "full" if n == 4 else "+".join(subset) or "observe"
                proposed[(*base, "observe", *subset)] = label
        self.assertEqual(len(proposed), 17)
        names = set()
        for case in doc["offers"]:
            with self.subTest(offer=case["id"]):
                caps = case["result"]["capabilities"]
                self.assertEqual(case["result"], {"capabilities": caps})
                self.assertNotIn(case["id"], names)
                names.add(case["id"])
                matches = []
                if caps == CAPABILITIES:
                    self.assertEqual(case["id"], "session")
                    matches.append("session")
                if caps == base:
                    matches.append("unix_actions")
                if caps in (base, ACTION_CAPABILITIES):
                    matches.append("windows_actions")
                if tuple(caps) in proposed:
                    matches.append("proposal")
                    self.assertEqual(case["id"], proposed.pop(tuple(caps)))
                if caps == ACTION_CAPABILITIES:
                    matches.append("visual")
                self.assertEqual(matches, case["matches"])
                self.assertTrue(matches)
                payload = json.dumps(case["result"])
                for visual, selector in ((True, "visual"), (False, "windows_actions"), (False, "unix_actions")):
                    if selector in matches:
                        client = negotiate(payload, visual, unix_actions=selector == "unix_actions")
                        self.assertEqual(client.images, visual)
                    else:
                        with self.assertRaises(ValueError):
                            negotiate(payload, visual, unix_actions=selector == "unix_actions")
        self.assertFalse(proposed)
        self.assertEqual(len(names), 18)
        invalid = decode((DATA / "profiles.json").read_bytes())["invalid_suffixes"]
        partial = [c["result"]["capabilities"][len(base):] for c in doc["offers"] if c["matches"] == ["proposal"]]
        self.assertEqual(len(partial), 15)
        for suffix in partial:
            self.assertIn(suffix, invalid)

    def test_payload_limit_counts_utf8_bytes_before_open(self):
        doc = vectors("offers")
        payload = json.dumps(SAMPLE[0]["result"])
        exact = payload.ljust(doc["max_payload_bytes"])
        self.assertTrue(negotiate(exact, True).images)
        for over in (exact + " ", exact.replace("click", "clïck")):
            with self.assertRaisesRegex(ValueError, "unexpected reply at request 1"):
                negotiate(over, True)

    def test_malformed_offers_never_open(self):
        doc = vectors("offers")
        legal = [row["result"] for row in doc["offers"]]
        malformed = dict(doc["reject_payloads"])
        for suffix in decode((DATA / "profiles.json").read_bytes())["invalid_suffixes"]:
            result = {"capabilities": SEMANTIC_ACTIONS + suffix}
            if result not in legal:
                malformed[str(suffix)] = json.dumps(result)
        self.assertEqual(len(malformed), 28)
        for name, payload in malformed.items():
            with self.subTest(name=name):
                try:
                    decoded = decode(payload)
                except ValueError:
                    pass
                else:
                    self.assertNotIn(decoded, legal)
                for visual in (True, False):
                    with self.assertRaises(ValueError):
                        negotiate(payload, visual)

    def test_package_limit_precedes_permission_filtering(self):
        doc = vectors("bindings")
        offers = {case["id"]: case for case in vectors("offers")["offers"]}
        batches = doc["batches"]
        self.assertEqual(batches["visual"]["ceilings"], dict.fromkeys(("x11", "sway", "macos", "windows"), "full"))
        self.assertEqual(batches["buttons"]["ceilings"], dict(x11="click", wayland="actions", macos="click"))
        self.assertEqual(batches["preview"]["ceilings"], dict(windows="full"))
        self.assertEqual(batches["i445"]["ceilings"], dict(linux="actions", macos="actions", windows="full"))
        self.assertEqual(set(batches["visual"]["tbnd_sha256"]), set(TARGETS))
        actual = {(name, batch["source"], target): digest for name, batch in batches.items()
                  for target, digest in batch["tbnd_sha256"].items()}
        self.assertEqual(len(set(actual.values())), 15)
        self.assertEqual(actual, recorded_batches())
        # Swap identical filenames across every pair of batches for that CPU.
        for name, chosen in doc["selections"].items():
            ceiling = batches[chosen["batch"]]["ceilings"][chosen["route"]]
            self.assertEqual(select(doc, dict(select=name, offer=ceiling), offers), "matched")
            for other, batch in batches.items():
                if other != chosen["batch"] and chosen["target"] in batch["tbnd_sha256"]:
                    swapped = dict(select=name, actual_batch=other, offer="full")
                    self.assertEqual(select(doc, swapped, offers), "no_exchange")
        for case in doc["cases"]:
            with self.subTest(case=case):
                self.assertEqual(select(doc, case, offers), case["expect"])

    def test_projection_is_an_intersection_without_substitutions(self):
        doc = vectors("access")
        offers = {case["id"]: case for case in vectors("offers")["offers"]}
        bindings = vectors("bindings")
        filters = doc["filters"]
        self.assertEqual(filters["all"], [name for name in ACTION_CAPABILITIES
                                          if name not in ("capabilities", "open_session", "list_windows", "close_session")])
        for case in doc["projection"]:
            with self.subTest(case=case):
                shown = projected(doc, case, bindings, offers)
                self.assertEqual(case["shown"], shown)
                if select(bindings, case, offers) == "matched" and case["offer"] == "full":
                    png = bytes.fromhex(vectors("images")["png_hex"])
                    reply = frame(type="result", id=4, payload=json.dumps(SAMPLE[3]["result"]))
                    client = negotiate(json.dumps(SAMPLE[0]["result"]), True, reply + png)
                    if "observe" in shown:
                        receipt = client.call({"observe": client.window})
                        self.assertEqual(client.child.stdout.read(receipt["observed"]["png_bytes"]), png)
                    sent = sent_operations(client.child)
                    self.assertEqual(len(sent), 3 + int("observe" in case["shown"]))
                    if set(case["image"]) != {"capture", "disclose", "compatible"}:
                        self.assertFalse(any("observe" in op for op in sent))

    def test_x11_refused_observation_ends_the_visual_exercise(self):
        import runpy

        exercise = runpy.run_path(str(WORKSPACE / "qualification/linux/actions/full.py"))["exercise"]
        for reason in ("unsupported", "stale_target", "cancelled_before_effect"):
            refusal = frame(type="error", id=4, payload=json.dumps(reason))
            client = negotiate(json.dumps(SAMPLE[0]["result"]), True, refusal + b"unread")
            with self.subTest(reason=reason), self.assertRaisesRegex(ValueError, f"request 4 failed with {reason}"):
                exercise(None, client, "insert", 1)
            self.assertEqual(sent_operations(client.child), [pair["request"]["operation"] for pair in SAMPLE[:4]])
            self.assertEqual(client.child.stdout.read(), b"unread")
            self.assertFalse(client.observations)

    def test_button_review_covers_the_same_effect_once(self):
        doc = vectors("access")
        bindings = vectors("bindings")
        offers = {case["id"]: case for case in vectors("offers")["offers"]}
        reviewed = doc["reviewed_button"]
        exercise = decode((DATA / "buttons.json").read_bytes())
        point = exercise[4]["request"]["operation"]["click"]["target"]["pixel"]
        self.assertEqual(reviewed["pixel"], [point["x"], point["y"]])
        self.assertEqual(reviewed["observation"], point["observation"]["observation"])
        self.assertEqual([reviewed["name"], reviewed["bounds"]], vectors("targets")["buttons"][0]["controls"][0])
        self.assertEqual(len(doc["button_dispatch"]), 21)
        for case in doc["button_dispatch"]:
            now = reviewed | case["now"]
            self.assertEqual(now.keys(), reviewed.keys())
            can_click = "click" in projected(doc, now, bindings, offers)
            self.assertEqual(case["deliver"], can_click and now == reviewed)
        for case in doc["after_dispatch"]:
            verified = case["receipt"] == "completed" and case["fresh_check"] == "target_once_guard_zero"
            self.assertEqual(case["outcome"], "verified" if verified else "stop_reconcile")

    def test_private_png_on_one_matched_receipt(self):
        doc = vectors("images")
        png = bytes.fromhex(doc["png_hex"])
        self.assertEqual(sha256(png).hexdigest(), doc["sha256"])
        sample = SAMPLE[doc["pair"]]
        view = sample["result"]["observed"]
        self.assertEqual(view["png_bytes"], len(png))
        self.assertEqual(rgb(png, view["width"], view["height"]), b"\x00\x00\xff\x00\x00\x00\xff")
        self.assertEqual(len({c["id"] for c in doc["cases"]}), 46)
        for case in doc["cases"]:
            with self.subTest(vector=case["id"]):
                self.assertEqual(image_outcome(sample, png, case, doc["approved_request"]), case["expect"])

    def test_only_button_interiors_are_disclosed(self):
        mask = vectors("images")["button_mask"]
        receipt = decode((DATA / "buttons.json").read_bytes())[3]["result"]["observed"]
        width, height = receipt["width"], receipt["height"]
        stride = 1 + 3*width
        raw = bytearray(stride * height)
        areas = mask["white_interiors"]
        for left, top, right, bottom in areas:
            for y in range(top, bottom):
                start = stride*y + 1 + 3*left
                raw[start:start + 3*(right-left)] = b"\xff" * (3*(right-left))
        for x, y, marker in mask["markers"]:
            start = stride*y + 1 + 3*x
            raw[start:start+3] = bytes.fromhex(marker)
        png = button_png(width, height, raw)
        self.assertEqual(len(png), receipt["png_bytes"])
        self.assertEqual(sha256(png).hexdigest(), mask["sha256"])
        verify_mask(png, width, height, areas)
        for x, y in mask["reject_white_pixel"]:
            leak = raw.copy()
            start = stride*y + 1 + 3*x
            leak[start:start+3] = b"\xff"*3
            with self.subTest(pixel=(x, y)), self.assertRaisesRegex(ValueError, "outside approved interiors"):
                verify_mask(button_png(width, height, leak), width, height, areas)


def button_png(width, height, raw):
    # Match the fixed 65535-byte stored blocks in the synthetic Rust fixture on every zlib version.
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    stream = bytearray(b"\x78\x01")
    for position in range(0, len(raw), 65535):
        block = raw[position:position+65535]
        stream.extend(struct.pack("<BHH", position + len(block) == len(raw), len(block), 65535-len(block)))
        stream.extend(block)
    stream.extend(struct.pack(">I", zlib.adler32(raw)))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", stream) + chunk(b"IEND", b"")


def mutated(png, change):
    if change is None:
        return png
    if change == "prepend_u32be":
        return len(png).to_bytes(4, "big") + png
    if change == "remove_last":
        return png[:-1]
    if change == "append_zero":
        return png + b"\0"
    data = bytearray(png)
    if change == "flip_idat_crc":
        data[-13] ^= 1
    else:
        offset, value = {"rgba_header": (25, 6), "interlaced_header": (28, 1)}[change]
        data[offset] = value
        data[29:33] = zlib.crc32(data[12:29]).to_bytes(4, "big")
    return bytes(data)


def image_outcome(sample, png, case, approved):
    expected = sample["result"]["observed"]
    view = expected | case.get("metadata", {})
    if case.get("wrong_window"):
        view["observation"] = view["observation"] | {"window": dict(view["observation"]["window"], window=str(NONCE))}
    reply = frame(type=case.get("frame", "result"), id=case.get("reply_id", 4),
                  session="0"*32 if case.get("wrong_nonce") else NONCE.hex,
                  payload=json.dumps({"observed": view}))
    attachment = mutated(png, case.get("bytes"))
    client = negotiate(json.dumps(SAMPLE[0]["result"]), True, reply + attachment)
    stream = client.child.stdout
    op = {case.get("request", "observe"): client.window}
    try:
        result = client.call(op)
    except ValueError:
        result = None
    if stream.tell() != len(stream.getvalue()) - len(attachment):
        raise AssertionError("frame consumed attachment bytes")
    if op != sample["request"]["operation"] or result is None or set(result) != {"observed"}:
        return "no_read"
    header = result["observed"]
    if (header.keys() != expected.keys() or header["elements"] != [] or case.get("seen")
            or header["observation"] != expected["observation"]
            or any(type(header[k]) is not int for k in ("width", "height", "scale_milli", "png_bytes"))):
        return "no_read"
    width, height, size = header["width"], header["height"], header["png_bytes"]
    if not (1 <= width <= 2048 and 1 <= height <= 2048 and width*height <= 4_000_000
            and 1000 <= header["scale_milli"] <= 5000 and 45 <= size <= 2*1024**2):
        return "no_read"
    body = stream.read(size)
    if len(body) != size:
        return "discard"
    try:
        rgb(body, width, height)
    except ValueError:
        return "discard"
    # One pending image per exchange. Even a refusal consumes the pending item.
    held = [body]
    arrived = case.get("attachment_ms", 0)
    remaining = min(30_000, 180_000 - case.get("inventory_age_ms", 0))

    def take(recipient, elapsed):
        if not held:
            return None
        image = held.pop()
        if (not 0 <= arrived <= elapsed < remaining or arrived >= 15_000
                or recipient != approved or recipient["consumed"] or not recipient["authorized"]
                or not recipient["current"] or recipient["destination"] != "private_request"):
            return None
        return image

    image = take(approved | case.get("at_send", {}), case.get("elapsed_ms", 0))
    if case.get("delivery") == "unknown" and image is None:
        raise AssertionError("uncertainty follows the first transfer")
    # Neither a fresh approval nor a missing transfer receipt can resurrect a spent image.
    if take(approved, arrived) is not None:
        raise AssertionError("attachment survived the first attempt")
    return "discard" if image is None else "once"
