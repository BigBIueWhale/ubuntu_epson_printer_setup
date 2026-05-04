# /// script
# requires-python = ">=3.12"
# dependencies = ["pillow"]
# ///
"""Build ESC/POS bytes for the pelican image and submit via CUPS raw mode.

We bypass the (wrong) HP-DesignJet PPD's filter chain with `lp -o raw`,
relying on the CUPS USB backend to forward bytes unmodified to the
TM-T20III, which natively interprets ESC/POS.

ESC/POS commands used (from the Epson FS Command Reference):
  ESC @                  init printer
  GS v 0 m xL xH yL yH … print raster bit image (m=0 normal)
  ESC d n                feed n lines
  GS V 1                 partial cut
"""
from __future__ import annotations
import subprocess
import sys
from pathlib import Path
from PIL import Image

HERE = Path(__file__).resolve().parent
SRC = HERE / "pelican.png"
BIN = HERE / "pelican.escpos"
QUEUE = "TM-T20III"


def build_payload(img_path: Path) -> bytes:
    img = Image.open(img_path)
    if img.mode != "1":
        img = img.convert("1")
    w, h = img.size
    if w % 8 != 0:
        raise SystemExit(f"image width {w} is not a multiple of 8")

    # PIL mode "1" packs MSB-first, but with 1 = white. ESC/POS wants 1 = black.
    raw = img.tobytes()
    inverted = bytes(b ^ 0xFF for b in raw)

    xL, xH = (w // 8) & 0xFF, (w // 8) >> 8
    yL, yH = h & 0xFF, h >> 8

    return (
        b"\x1b\x40"                           # ESC @
        + b"\x1d\x76\x30\x00"                 # GS v 0, m=0
        + bytes([xL, xH, yL, yH])
        + inverted
        + b"\x1b\x64\x06"                     # ESC d 6  (feed)
        + b"\x1d\x56\x01"                     # GS V 1   (partial cut)
    )


def main() -> int:
    payload = build_payload(SRC)
    BIN.write_bytes(payload)
    print(f"payload: {len(payload):,} bytes  -> {BIN}")

    cmd = ["lp", "-d", QUEUE, "-o", "raw", "-t", "pelican-escpos", str(BIN)]
    print("submitting:", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.stdout:
        print("stdout:", r.stdout.rstrip())
    if r.stderr:
        print("stderr:", r.stderr.rstrip())
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
