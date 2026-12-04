#!/usr/bin/env python3
"""
Convert Windows-1252 characters (0x91, 0x92, 0x93, 0x94, 0x96, 0x97, ...) to UTF-8.

Handles the two situations you normally run into:

  cp1252  The file really is Windows-1252 encoded (a lone byte 0x92 on disk).
          -> decode as cp1252, write as UTF-8.

  c1      The file is already valid UTF-8, but contains stray control characters
          U+0080..U+009F (cp1252 bytes that were wrongly decoded as Latin-1 and
          re-encoded). -> map each one to what cp1252 says it should be
          (U+0092 -> ’, U+0096 -> –, ...).

  auto    (default) Valid UTF-8 input -> c1 mode, otherwise -> cp1252 mode.

Usage:
  python cp1252_to_utf8.py input.txt                # writes input.utf8.txt
  python cp1252_to_utf8.py input.txt -o clean.txt
  python cp1252_to_utf8.py input.txt --in-place
  python cp1252_to_utf8.py input.txt --mode cp1252
"""
import argparse
import codecs
import os
import sys
import tempfile

CHUNK = 1 << 20  # 1 MiB, so large files are streamed rather than loaded whole

# Bytes 0x81, 0x8D, 0x8F, 0x90, 0x9D have no cp1252 mapping; keep them as the
# equivalent C1 code point instead of failing.
codecs.register_error(
    "cp1252_keep",
    lambda e: (chr(e.object[e.start]), e.start + 1),
)

# U+0080..U+009F -> the character cp1252 assigns to that byte.
C1_TABLE = {}
for _b in range(0x80, 0xA0):
    try:
        C1_TABLE[_b] = bytes([_b]).decode("cp1252")
    except UnicodeDecodeError:
        C1_TABLE[_b] = chr(_b)
C1_TABLE = str.maketrans(C1_TABLE)


def is_valid_utf8(path):
    dec = codecs.getincrementaldecoder("utf-8")()  # strict
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(CHUNK), b""):
                dec.decode(chunk)
        dec.decode(b"", final=True)
        return True
    except UnicodeDecodeError:
        return False


def convert(src, dst, mode):
    if mode == "auto":
        mode = "c1" if is_valid_utf8(src) else "cp1252"

    if mode == "cp1252":
        dec = codecs.getincrementaldecoder("cp1252")(errors="cp1252_keep")
        fix = lambda s: s
    else:  # c1
        dec = codecs.getincrementaldecoder("utf-8")()
        fix = lambda s: s.translate(C1_TABLE)

    with open(src, "rb") as fin, open(dst, "wb") as fout:
        for chunk in iter(lambda: fin.read(CHUNK), b""):
            fout.write(fix(dec.decode(chunk)).encode("utf-8"))
        fout.write(fix(dec.decode(b"", final=True)).encode("utf-8"))
    return mode


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--in-place", action="store_true", help="overwrite the input file")
    ap.add_argument("--mode", choices=["auto", "cp1252", "c1"], default="auto")
    args = ap.parse_args()

    if args.in_place:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(args.input)))
        os.close(fd)
        try:
            used = convert(args.input, tmp, args.mode)
            os.replace(tmp, args.input)
        except Exception:
            os.unlink(tmp)
            raise
        out = args.input
    else:
        root, ext = os.path.splitext(args.input)
        out = args.output or f"{root}.utf8{ext}"
        used = convert(args.input, out, args.mode)

    print(f"Converted using '{used}' mode -> {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
