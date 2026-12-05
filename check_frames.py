"""Check a numbered PNG render sequence for gaps, corruption, and size changes."""

import argparse
from pathlib import Path
import struct
import zlib


def read_exact(stream, length):
    chunk = stream.read(length)
    if len(chunk) != length:
        raise ValueError("truncated PNG")
    return chunk


def png_dimensions(path):
    with path.open("rb") as stream:
        if read_exact(stream, 8) != b"\x89PNG\r\n\x1a\n":
            raise ValueError("invalid PNG signature")

        length, kind = struct.unpack(">I4s", read_exact(stream, 8))
        if (length, kind) != (13, b"IHDR"):
            raise ValueError("missing PNG header")
        header = read_exact(stream, length)
        width, height = struct.unpack(">II", header[:8])
        if not width or not height:
            raise ValueError("invalid PNG dimensions")
        header_crc = struct.unpack(">I", read_exact(stream, 4))[0]
        if header_crc != zlib.crc32(header, zlib.crc32(kind)):
            raise ValueError("invalid IHDR checksum")

        data_seen = False
        while True:
            length, kind = struct.unpack(">I4s", read_exact(stream, 8))
            remaining = length
            checksum = zlib.crc32(kind)
            while remaining:
                payload = read_exact(stream, min(remaining, 1 << 20))
                checksum = zlib.crc32(payload, checksum)
                remaining -= len(payload)
            if struct.unpack(">I", read_exact(stream, 4))[0] != checksum:
                raise ValueError(f"invalid {kind.decode('ascii', 'replace')} checksum")

            if kind == b"IDAT":
                data_seen = True
            if kind == b"IEND":
                if length or not data_seen or stream.read(1):
                    raise ValueError("invalid PNG end")
                return width, height


def frame_range(numbers):
    if not numbers:
        return ""
    runs = []
    start = end = numbers[0]
    for number in numbers[1:]:
        if number == end + 1:
            end = number
            continue
        runs.append(str(start) if start == end else f"{start}–{end}")
        start = end = number
    runs.append(str(start) if start == end else f"{start}–{end}")
    return ", ".join(runs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--prefix", default="shot_")
    parser.add_argument("--digits", type=int, default=4)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    args = parser.parse_args()

    if not args.directory.is_dir():
        parser.error("directory does not exist")
    if args.first < 0 or args.last < args.first or not 1 <= args.digits <= 12:
        parser.error("use a non-negative frame range and 1–12 padding digits")
    if any(separator in args.prefix for separator in ("/", "\\")):
        parser.error("prefix must be part of a file name")
    if (args.width, args.height) != (None, None) and (
        not args.width or not args.height or args.width < 1 or args.height < 1
    ):
        parser.error("supply both width and height as positive integers")

    dimensions = (args.width, args.height) if args.width else None
    missing = []
    invalid = {}
    valid = 0
    for frame in range(args.first, args.last + 1):
        path = args.directory / f"{args.prefix}{frame:0{args.digits}d}.png"
        try:
            size = png_dimensions(path)
            if dimensions is None:
                dimensions = size
            if size != dimensions:
                raise ValueError(f"{size[0]}x{size[1]}, expected {dimensions[0]}x{dimensions[1]}")
            valid += 1
        except FileNotFoundError:
            missing.append(frame)
        except (OSError, ValueError) as error:
            invalid[frame] = str(error)

    total = args.last - args.first + 1
    size_label = f" at {dimensions[0]}x{dimensions[1]}" if dimensions else ""
    print(f"{valid}/{total} valid PNG frames{size_label}.")
    if missing:
        print(f"Missing frames: {frame_range(missing)}")
    if invalid:
        print(f"Invalid frames: {frame_range(list(invalid))}")
        for frame, error in list(invalid.items())[:8]:
            print(f"  {frame}: {error}")
    return int(bool(missing or invalid))


if __name__ == "__main__":
    raise SystemExit(main())
