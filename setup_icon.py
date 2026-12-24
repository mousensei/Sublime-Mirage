"""Create a multiresolution Windows icon for the setup executable."""

import struct
import zlib


def chunk(name, data):
    return struct.pack(">I", len(data)) + name + data + struct.pack(">I", zlib.crc32(name + data))


def pixel(x, y):
    if max(0, abs(x - 32) - 19) ** 2 + max(0, abs(y - 32) - 19) ** 2 > 12**2:
        return 0, 0, 0, 0
    for peak in (24, 40):
        a = abs(x - peak)
        t = max(0, min(1, (a * 14 + (y - 20) * 23) / (14**2 + 23**2)))
        if (a - 14 * t) ** 2 + (y - 20 - 23 * t) ** 2 < 2.2**2:
            return 255, 204, 102, 255
    return 31, 36, 48, 255


def png(size):
    raw = bytearray()
    for row in range(size):
        raw.append(0)
        for col in range(size):
            samples = [
                pixel((col + x) * 64 / size, (row + y) * 64 / size)
                for x in (0.25, 0.75)
                for y in (0.25, 0.75)
            ]
            raw.extend(sum(channel) // 4 for channel in zip(*samples))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def write_icon(path):
    sizes = [16, 24, 32, 48, 64, 128, 256]
    entries = bytearray(struct.pack("<HHH", 0, 1, len(sizes)))
    images = bytearray()
    for n in sizes:
        data = png(n)
        entries.extend(
            struct.pack(
                "<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(data), 6 + 16 * len(sizes) + len(images)
            )
        )
        images.extend(data)
    path.write_bytes(entries + images)
