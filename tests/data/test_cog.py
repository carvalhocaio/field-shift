import struct
import zlib
from array import array
from itertools import pairwise

import httpx

from field_shift.data.cog import read_header, read_window

TILE = 4
WIDTH = HEIGHT = 8


def _tile(values: list[int]) -> bytes:
    """A 4x4 int16 tile with horizontal differencing, Deflate-compressed."""
    rows = []
    for r in range(TILE):
        row = values[r * TILE : (r + 1) * TILE]
        diffs = [row[0]] + [(b - a) & 0xFFFF for a, b in pairwise(row)]
        rows.extend(v & 0xFFFF for v in diffs)
    return zlib.compress(array("H", rows).tobytes())


def _cog(image: list[list[int]]) -> bytes:
    tiles = []
    for tr in range(HEIGHT // TILE):
        for tc in range(WIDTH // TILE):
            tiles.append(
                _tile(
                    [
                        image[tr * TILE + r][tc * TILE + c]
                        for r in range(TILE)
                        for c in range(TILE)
                    ]
                )
            )
    entries = []
    extra = b""
    body_at = 1024

    def inline(tag, kind, values):
        code = {3: "H", 4: "I"}[kind]
        raw = array(code, values).tobytes().ljust(4, b"\0")
        entries.append(struct.pack("<HHI", tag, kind, len(values)) + raw)

    def outside(tag, kind, raw, count):
        nonlocal extra
        at = 512 + len(extra)
        extra += raw
        entries.append(struct.pack("<HHII", tag, kind, count, at))

    offsets, at = [], body_at
    for blob in tiles:
        offsets.append(at)
        at += len(blob)
    inline(256, 3, [WIDTH])
    inline(257, 3, [HEIGHT])
    inline(258, 3, [16])
    inline(259, 3, [8])
    inline(317, 3, [2])
    inline(322, 3, [TILE])
    inline(323, 3, [TILE])
    outside(324, 4, array("I", offsets).tobytes(), len(offsets))
    outside(325, 4, array("I", [len(t) for t in tiles]).tobytes(), len(tiles))
    inline(339, 3, [2])
    outside(33550, 12, struct.pack("<3d", 30.0, 30.0, 0.0), 3)
    outside(33922, 12, struct.pack("<6d", 0, 0, 0, 499980.0, -1399980.0, 0), 6)
    outside(34735, 3, array("H", [1, 1, 0, 1, 3072, 0, 1, 32621]).tobytes(), 8)
    entries.sort(key=lambda e: struct.unpack_from("<H", e)[0])
    ifd = struct.pack("<H", len(entries)) + b"".join(entries) + b"\0\0\0\0"
    head = b"II*\0" + struct.pack("<I", 8) + ifd
    return head.ljust(512, b"\0") + extra.ljust(body_at - 512, b"\0") + b"".join(tiles)


async def test_a_window_across_tiles_reads_only_those_tiles() -> None:
    image = [
        [(r * 100 + c) * (-1 if c % 3 == 0 else 1) for c in range(WIDTH)]
        for r in range(HEIGHT)
    ]
    data = _cog(image)
    asked: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        start, end = map(
            int, request.headers["Range"].removeprefix("bytes=").split("-")
        )
        asked.append(request.headers["Range"])
        return httpx.Response(206, content=data[start : end + 1])

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        header = await read_header(http, "https://example.test/band.tif")
        window = await read_window(http, header, range(2, 6), range(3, 5))

    assert header.grid.epsg == 32621
    assert header.grid.pixel_of(499980 + 3 * 30 + 1, -1399980 - 2 * 30 - 1) == (2, 3)
    assert window == [row[3:5] for row in image[2:6]]
    assert len(asked) == 1 + 4  # the header, then the four tiles under the window
