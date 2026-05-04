# /// script
# requires-python = ">=3.12"
# dependencies = ["cairosvg", "pillow"]
# ///
"""Render an Epson TM-T20III thermal receipt printer (front view) as a 1-bit
PNG sized for 80 mm receipt paper at 203 dpi (576 dots wide -> 72 mm).
"""
from pathlib import Path
import cairosvg
from PIL import Image

PRINT_WIDTH_DOTS = 576

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 432">
  <rect width="576" height="432" fill="white"/>

  <!-- ground line -->
  <line x1="110" y1="402" x2="466" y2="402" stroke="black" stroke-width="2"/>

  <!-- sloped top lid (trapezoid: narrower at the top) -->
  <polygon points="128,222 178,182 398,182 448,222"
           fill="black" stroke="black" stroke-width="2"/>

  <!-- main printer body -->
  <rect x="128" y="220" width="320" height="178" rx="10" ry="10"
        fill="black" stroke="black" stroke-width="2"/>

  <!-- subtle lid/body seam highlight -->
  <line x1="132" y1="222" x2="444" y2="222" stroke="white" stroke-width="1"/>

  <!-- paper exit slot in lid -->
  <rect x="208" y="192" width="160" height="6"
        fill="white" stroke="black" stroke-width="1.5"/>

  <!-- receipt paper protruding upward from slot, with torn top edge -->
  <path d="M 230 195
           L 230 60
           L 234 55 L 238 60 L 242 55 L 246 60 L 250 55 L 254 60
           L 258 55 L 262 60 L 266 55 L 270 60 L 274 55 L 278 60
           L 282 55 L 286 60 L 290 55 L 294 60 L 298 55 L 302 60
           L 306 55 L 310 60 L 314 55 L 318 60 L 322 55 L 326 60
           L 330 55 L 334 60 L 338 55 L 342 60 L 346 55 L 350 60
           L 350 195"
        fill="white" stroke="black" stroke-width="2" stroke-linejoin="miter"/>

  <!-- "print" lines on receipt -->
  <line x1="240" y1="80"  x2="340" y2="80"  stroke="black" stroke-width="3"/>
  <line x1="240" y1="94"  x2="332" y2="94"  stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="106" x2="324" y2="106" stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="118" x2="338" y2="118" stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="130" x2="320" y2="130" stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="144" x2="335" y2="144" stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="156" x2="325" y2="156" stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="168" x2="340" y2="168" stroke="black" stroke-width="1.5"/>
  <line x1="240" y1="182" x2="330" y2="182" stroke="black" stroke-width="1.5"/>

  <!-- EPSON wordmark on the front face (white reverse) -->
  <text x="288" y="318" font-family="Arial, Helvetica, sans-serif"
        font-size="54" font-weight="bold" text-anchor="middle"
        fill="white" letter-spacing="4">EPSON</text>

  <!-- status LEDs (small circles, top-right of front face) -->
  <circle cx="400" cy="250" r="5" fill="white"/>
  <circle cx="418" cy="250" r="5" fill="white"/>

  <!-- power button (rounded rect outline, left) -->
  <rect x="148" y="244" width="30" height="14" rx="4" ry="4"
        fill="none" stroke="white" stroke-width="2.5"/>
  <circle cx="163" cy="251" r="3" fill="white"/>

  <!-- caption -->
  <text x="288" y="425" font-family="monospace" font-size="14"
        text-anchor="middle" fill="black">EPSON TM-T20III</text>
</svg>
"""


def main() -> None:
    out = Path(__file__).resolve().parent
    svg_path = out / "epson.svg"
    png_path = out / "epson_preview.png"
    bw_path = out / "epson.png"

    svg_path.write_text(SVG)
    cairosvg.svg2png(bytestring=SVG.encode("utf-8"),
                     write_to=str(png_path),
                     output_width=PRINT_WIDTH_DOTS)

    rgba = Image.open(png_path).convert("RGBA")
    flat = Image.alpha_composite(
        Image.new("RGBA", rgba.size, (255, 255, 255, 255)), rgba).convert("L")
    bw = flat.convert("1", dither=Image.FLOYDSTEINBERG)
    bw.save(bw_path, optimize=True)

    w, h = bw.size
    print(f"SVG    : {svg_path}")
    print(f"PNG    : {png_path}  size={Image.open(png_path).size}")
    print(f"1-bit  : {bw_path}  size={(w, h)}  mode={bw.mode}")
    print(f"Paper  : {w/8:.1f} mm × {h/8:.1f} mm @ 203 dpi")


if __name__ == "__main__":
    main()
