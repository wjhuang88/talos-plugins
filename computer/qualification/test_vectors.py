"""Offline contract data. Never import this test as a package or permission policy."""
from hashlib import sha256
from io import BytesIO
from itertools import combinations
import json
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import patch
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


def negotiate(payload, visual, tail=b""):
    # Real framed client over synthetic pipes. Leave the open/list replies untouched on refusal.
    replies = frame(type="ready", **actions.HELLO) + frame(type="result", id=1, payload=payload)
    setup = b"".join(frame(type="result", id=i, payload=json.dumps(SAMPLE[i-1]["result"])) for i in (2, 3))
    child = SimpleNamespace(stdin=BytesIO(), stdout=BytesIO(replies + setup + tail))
    with patch.object(actions.uuid, "uuid4", return_value=NONCE):
        try:
            return actions.Session(child, require_visual=visual)
        except ValueError:
            if child.stdout.tell() != len(replies):
                raise AssertionError("unexpected setup exchange") from None
            raise


def select(doc, case, offers):
    # The selected tuple is fixed before a reply. Only vary one property of an observed file.
    if case["select"] is None or not case.get("app_consent", True):
        return "no_exchange"
    chosen = doc["selections"][case["select"]]
    batch = doc["batches"][chosen["batch"]]
    actual = doc["batches"][case.get("actual_batch", chosen["batch"])]
    target, route = chosen["target"], chosen["route"]
    if (target != case.get("actual_target", target) or route != case.get("actual_route", route)
            or actual["tbnd_sha256"].get(target) != batch["tbnd_sha256"][target]):
        return "no_exchange"
    reply = offers[case["offer"]]
    if chosen["selector"] not in reply["matches"]:
        return "reject_offer"
    ceiling = offers[batch["ceilings"][route]]["result"]["capabilities"]
    if not set(reply["result"]["capabilities"]) <= set(ceiling):
        return "over_ceiling"
    return "matched"


class VectorTests(unittest.TestCase):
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
                for visual, selector in ((True, "visual"), (False, "windows_actions")):
                    if selector in matches:
                        client = negotiate(payload, visual)
                        self.assertEqual(client.images, caps == ACTION_CAPABILITIES)
                    else:
                        with self.assertRaises(ValueError):
                            negotiate(payload, visual)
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
        with self.assertRaisesRegex(ValueError, "unexpected reply at request 1"):
            negotiate(exact + " ", True)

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
        records = WORKSPACE.parent / "docs"
        ledger = (records / "tasks/computer-actions.md").read_text(encoding="utf-8")
        ledger += (records / "releases/computer-0.2.0-windows.md").read_text(encoding="utf-8")
        self.assertEqual(doc["batches"]["visual"]["ceilings"], dict.fromkeys(("x11", "sway", "macos", "windows"), "full"))
        self.assertEqual(doc["batches"]["buttons"]["ceilings"], dict(x11="click", wayland="actions", macos="click"))
        self.assertEqual(set(doc["batches"]["visual"]["tbnd_sha256"]), set(TARGETS))
        digests = set()
        for batch in doc["batches"].values():
            self.assertIn(batch["source"], ledger)
            for target, digest in batch["tbnd_sha256"].items():
                self.assertIn(target, TARGETS)
                self.assertRegex(digest, "^[0-9a-f]{64}$")
                self.assertTrue(any(target in line and digest in line for line in ledger.splitlines()))
                digests.add(digest)
        self.assertEqual(len(digests), 15)
        for case in doc["cases"]:
            with self.subTest(case=case):
                self.assertEqual(select(doc, case, offers), case["expect"])

    def test_projection_is_an_intersection_without_substitutions(self):
        doc = vectors("access")
        offers = {case["id"]: case["result"]["capabilities"] for case in vectors("offers")["offers"]}
        filters = doc["filters"]
        self.assertEqual(filters["all"], [name for name in ACTION_CAPABILITIES
                                          if name not in ("capabilities", "open_session", "list_windows", "close_session")])
        for case in doc["projection"]:
            with self.subTest(case=case):
                eligible = set(doc["eligible"][case["state"]])
                if set(case["image"]) != {"capture", "disclose", "compatible"}:
                    eligible.difference_update(filters["visual"])
                for field in ("intent", "grant", "model"):
                    eligible.intersection_update(filters[case[field]])
                self.assertEqual(case["shown"], [op for op in offers[case["offer"]] if op in eligible])

    def test_button_review_covers_the_same_effect_once(self):
        doc = vectors("access")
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
            can_click = all("click" in doc["filters"][now[k]] for k in ("grant", "model"))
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
        self.assertEqual(len({c["id"] for c in doc["cases"]}), 41)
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
    if len(body) != size or case.get("attachment_ms", 0) >= 15_000:
        return "discard"
    try:
        rgb(body, width, height)
    except ValueError:
        return "discard"
    remaining = min(30_000, 180_000 - case.get("inventory_age_ms", 0))
    now = approved | case.get("at_send", {})
    if case.get("elapsed_ms", 0) >= remaining or now != approved:
        return "discard"
    return "once"
