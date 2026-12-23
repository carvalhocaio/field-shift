"""Reads a window of a Cloud Optimized GeoTIFF with HTTP range requests.

Only what HLS needs: one band, tiled, Deflate or no compression, optional
horizontal predictor, 8 or 16 bit integers, a north-up grid. The header and
the tiles under the window are fetched; the rest of the file never is.
"""

import asyncio
import struct
import zlib
from array import array
from dataclasses import dataclass
from itertools import accumulate

import httpx

HEADER_BYTES = 16_384
RETRYABLE = {403, 429, 500, 502, 503, 504}

_TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 6: 1, 7: 1, 8: 2, 9: 4, 11: 4, 12: 8, 16: 8}
_TYPE_CODE = {1: "B", 3: "H", 4: "I", 8: "h", 9: "i", 11: "f", 12: "d", 16: "Q"}


@dataclass(frozen=True)
class Grid:
    """A north-up raster grid in a projected coordinate system."""

    origin: tuple[float, float]
    """x, y of the upper-left corner of the upper-left pixel."""
    pixel_size: tuple[float, float]
    width: int
    height: int
    epsg: int | None

    def pixel_of(self, x: float, y: float) -> tuple[int, int]:
        """Row and column holding the projected point."""
        return (
            int((self.origin[1] - y) // self.pixel_size[1]),
            int((x - self.origin[0]) // self.pixel_size[0]),
        )

    def center_of(self, row: int, col: int) -> tuple[float, float]:
        return (
            self.origin[0] + (col + 0.5) * self.pixel_size[0],
            self.origin[1] - (row + 0.5) * self.pixel_size[1],
        )


@dataclass(frozen=True)
class CogHeader:
    url: str
    """Where the bytes are, after the redirect to the signed copy."""
    grid: Grid
    tile_width: int
    tile_height: int
    bits: int
    signed: bool
    compression: int
    predictor: int
    offsets: tuple[int, ...]
    byte_counts: tuple[int, ...]
    nodata: float | None


async def get_range(
    http: httpx.AsyncClient, url: str, start: int, end: int, attempts: int = 5
) -> httpx.Response:
    """Bytes start..end (inclusive), retrying busy answers."""
    for attempt in range(attempts):
        try:
            response = await http.get(url, headers={"Range": f"bytes={start}-{end}"})
        except httpx.TransportError:
            if attempt == attempts - 1:
                raise
        else:
            if response.status_code not in RETRYABLE or attempt == attempts - 1:
                response.raise_for_status()
                if response.status_code != 206 and start > 0:
                    raise ValueError(f"{url} ignored the range request")
                return response
        await asyncio.sleep(1.5 * 2**attempt)
    raise AssertionError("unreachable")


def parse_ifd(data: bytes) -> dict[int, tuple[int, int, int, bytes]]:
    """First IFD of a little-endian classic TIFF: tag -> (type, count,
    offset of the value, inline bytes)."""
    if data[:4] != b"II*\x00":
        raise ValueError(f"not a little-endian classic TIFF: {data[:8]!r}")
    (ifd,) = struct.unpack_from("<I", data, 4)
    (count,) = struct.unpack_from("<H", data, ifd)
    entries = {}
    for i in range(count):
        tag, kind, n, raw = struct.unpack_from("<HHI4s", data, ifd + 2 + 12 * i)
        (at,) = struct.unpack("<I", raw)
        entries[tag] = (kind, n, at, raw)
    return entries


def decode_value(kind: int, blob: bytes) -> tuple:
    if kind == 2:
        return (blob.rstrip(b"\x00").decode("ascii", "replace"),)
    return tuple(array(_TYPE_CODE[kind], blob))


async def read_header(http: httpx.AsyncClient, url: str) -> CogHeader:
    response = await get_range(http, url, 0, HEADER_BYTES - 1)
    data = response.content
    signed_url = str(response.url)
    tags: dict[int, tuple] = {}
    for tag, (kind, n, at, raw) in parse_ifd(data).items():
        size = _TYPE_SIZE.get(kind, 1) * n
        if size <= 4:
            blob = raw[:size]
        elif at + size <= len(data):
            blob = data[at : at + size]
        else:
            blob = (await get_range(http, signed_url, at, at + size - 1)).content
        tags[tag] = decode_value(kind, blob)

    def one(tag: int, default=None):
        return tags[tag][0] if tag in tags else default

    tiepoint, scale = tags[33922], tags[33550]
    geokeys = tags.get(34735, ())
    epsg = next(
        (geokeys[k + 3] for k in range(4, len(geokeys), 4) if geokeys[k] == 3072),
        None,
    )
    nodata = one(42113)
    return CogHeader(
        url=signed_url,
        grid=Grid(
            origin=(
                tiepoint[3] - tiepoint[0] * scale[0],
                tiepoint[4] + tiepoint[1] * scale[1],
            ),
            pixel_size=(scale[0], scale[1]),
            width=one(256),
            height=one(257),
            epsg=epsg,
        ),
        tile_width=one(322),
        tile_height=one(323),
        bits=one(258),
        signed=one(339, 1) == 2,
        compression=one(259, 1),
        predictor=one(317, 1),
        offsets=tags[324],
        byte_counts=tags[325],
        nodata=float(nodata) if nodata not in (None, "") else None,
    )


async def read_window(
    http: httpx.AsyncClient,
    header: CogHeader,
    rows: range,
    cols: range,
) -> list[list[int]]:
    """Values of rows x cols (clipped to the image), row by row."""
    rows = range(max(rows.start, 0), min(rows.stop, header.grid.height))
    cols = range(max(cols.start, 0), min(cols.stop, header.grid.width))
    tw, th = header.tile_width, header.tile_height
    across = -(-header.grid.width // tw)
    tiles = [
        (tr, tc)
        for tr in range(rows.start // th, (rows.stop - 1) // th + 1)
        for tc in range(cols.start // tw, (cols.stop - 1) // tw + 1)
    ]

    async def fetch(tile: tuple[int, int]) -> tuple[tuple[int, int], bytes]:
        index = tile[0] * across + tile[1]
        start, size = header.offsets[index], header.byte_counts[index]
        if size == 0:
            return tile, b""
        response = await get_range(http, header.url, start, start + size - 1)
        return tile, response.content

    raw = dict(await asyncio.gather(*(fetch(t) for t in tiles)))
    out = [[0] * len(cols) for _ in rows]
    for (tr, tc), blob in raw.items():
        if not blob:
            continue
        decoded = decode_tile(header, blob)
        for r in range(max(rows.start, tr * th), min(rows.stop, (tr + 1) * th)):
            line = tile_row(header, decoded, r - tr * th)
            for c in range(max(cols.start, tc * tw), min(cols.stop, (tc + 1) * tw)):
                out[r - rows.start][c - cols.start] = line[c - tc * tw]
    return out


def decode_tile(header: CogHeader, blob: bytes) -> bytes:
    if header.compression in (8, 32946):
        return zlib.decompress(blob)
    if header.compression == 1:
        return blob
    raise ValueError(f"unsupported TIFF compression {header.compression}")


def tile_row(header: CogHeader, tile: bytes, row: int) -> list[int]:
    """One row of a decoded tile, with the predictor undone."""
    width, bits = header.tile_width, header.bits
    step = bits // 8
    chunk = tile[row * width * step : (row + 1) * width * step]
    values = list(array("H" if step == 2 else "B", chunk))
    if header.predictor == 2:
        mask = (1 << bits) - 1
        values = [v & mask for v in accumulate(values)]
    elif header.predictor != 1:
        raise ValueError(f"unsupported TIFF predictor {header.predictor}")
    if header.signed:
        half = 1 << (bits - 1)
        values = [v - (1 << bits) if v >= half else v for v in values]
    return values
