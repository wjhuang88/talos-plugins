"""Read only this fixture's small lossless RGB image. Keep pixels off disk."""
import struct
import zlib


def require(ok):
    if not ok:
        raise ValueError("invalid fixture PNG")


def predict(filter_id, left, above, diagonal):
    if filter_id == 0:
        return 0
    if filter_id == 1:
        return left
    if filter_id == 2:
        return above
    if filter_id == 3:
        return (left + above) // 2
    require(filter_id == 4)
    estimate = left + above - diagonal
    return min((left, above, diagonal), key=lambda sample: abs(sample - estimate))


def decode_png(image, width=400, height=260):
    require((width, height) in {(400, 260), (2, 1)})
    require(45 <= len(image) <= 2 * 1024**2 and image[:8] == b"\x89PNG\r\n\x1a\n")
    position = 8
    compressed = bytearray()
    for index in range(256):
        require(position + 12 <= len(image))
        count, kind = struct.unpack_from(">I4s", image, position)
        end = position + 8 + count
        require(end + 4 <= len(image))
        body = image[position + 8:end]
        require(zlib.crc32(image[position + 4:end]) == struct.unpack_from(">I", image, end)[0])
        position = end + 4
        if index == 0:
            require(kind == b"IHDR" and body == struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        elif kind == b"IDAT":
            compressed += body
        elif kind == b"IEND":
            require(not count and position == len(image))
            break
        else:
            require(not compressed and kind in {b"pHYs", b"sRGB", b"gAMA", b"cHRM"})
    else:
        raise ValueError("missing PNG end")
    stride = width * 3
    size = height * (stride + 1)
    decoder = zlib.decompressobj()
    raw = decoder.decompress(compressed, size + 1)
    require(len(raw) == size and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail)
    pixels = bytearray(stride * height)
    for y in range(height):
        start = (stride + 1) * y
        mode = raw[start]
        for x in range(stride):
            i = y * stride + x
            left = pixels[i - 3] if x >= 3 else 0
            above = pixels[i - stride] if y else 0
            diagonal = pixels[i - stride - 3] if y and x >= 3 else 0
            pixels[i] = (raw[start + 1 + x] + predict(mode, left, above, diagonal)) & 255
    return pixels


def inspect_fixture(image, expected):
    pixels = decode_png(image)

    def color(x, y):
        pos = (y * 400 + x) * 3
        return bytes(pixels[pos:pos + 3])

    # Real pixels under the magenta shield must still show the selected app.
    require(all(color(x, y) == expected for x in range(68, 100) for y in range(124, 148)))
    require(all(color(x, y) == bytes(3) for x in range(24, 332) for y in range(208, 219)))
    require(all(color(i % 400, i // 400) != b"\xff\x00\xff" for i in range(400 * 260)))
