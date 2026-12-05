"""Check a numbered PNG render sequence for gaps, corruption, and size changes."""

import argparse
import json
from pathlib import Path
import struct
import zlib


class FrameIssue(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def read_exact(stream, length):
    chunk = stream.read(length)
    if len(chunk) != length:
        raise FrameIssue("truncated_png", "truncated PNG")
    return chunk


def png_dimensions(path):
    with path.open("rb") as stream:
        if read_exact(stream, 8) != b"\x89PNG\r\n\x1a\n":
            raise FrameIssue("bad_signature", "invalid PNG signature")

        length, kind = struct.unpack(">I4s", read_exact(stream, 8))
        if (length, kind) != (13, b"IHDR"):
            raise FrameIssue("bad_header", "missing PNG header")
        header = read_exact(stream, length)
        width, height = struct.unpack(">II", header[:8])
        if not width or not height:
            raise FrameIssue("bad_dimensions", "invalid PNG dimensions")
        header_crc = struct.unpack(">I", read_exact(stream, 4))[0]
        if header_crc != zlib.crc32(header, zlib.crc32(kind)):
            raise FrameIssue("bad_checksum", "invalid IHDR checksum")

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
                raise FrameIssue("bad_checksum", f"invalid {kind.decode('ascii', 'replace')} checksum")

            if kind == b"IDAT":
                data_seen = True
            if kind == b"IEND":
                if length or not data_seen or stream.read(1):
                    raise FrameIssue("bad_end", "invalid PNG end")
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


def issue_record(frame, error):
    if isinstance(error, FrameIssue):
        return {"frame": frame, "code": error.code, "message": str(error)}
    # Raw OSError text can include the full local path of the input frame.
    message = f"read failed (errno {error.errno})" if error.errno is not None else "read failed"
    return {"frame": frame, "code": "read_error", "message": message}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--first", type=int, default=1)
    parser.add_argument("--last", type=int, required=True)
    parser.add_argument("--prefix", default="shot_")
    parser.add_argument("--digits", type=int, default=4)
    parser.add_argument("--width", type=int)
    parser.add_argument("--height", type=int)
    parser.add_argument("--json", action="store_true", help="write one JSON report to stdout")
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
                raise FrameIssue(
                    "unexpected_dimensions",
                    f"{size[0]}x{size[1]}, expected {dimensions[0]}x{dimensions[1]}",
                )
            valid += 1
        except FileNotFoundError:
            missing.append(frame)
        except (OSError, FrameIssue) as error:
            invalid[frame] = error

    if args.json:
        resolution = {"width": dimensions[0], "height": dimensions[1]} if dimensions else None
        print(json.dumps({
            "first_frame": args.first,
            "last_frame": args.last,
            "valid_frames": valid,
            "resolution": resolution,
            "missing_frames": missing,
            "invalid_frames": [issue_record(frame, error) for frame, error in invalid.items()],
        }, indent=2))
        return int(bool(missing or invalid))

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
