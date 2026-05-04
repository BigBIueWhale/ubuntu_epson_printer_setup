# /// script
# requires-python = ">=3.12"
# dependencies = ["cairosvg", "pillow"]
# ///
"""Render a pelican-on-bicycle SVG to a 1-bit PNG sized for an 80 mm receipt
printer (TM-T20III: 576 dots wide @ 203 dpi -> 72 mm print width)."""
from pathlib import Path
import cairosvg
from PIL import Image

PRINT_WIDTH_DOTS = 576
SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 576 432">
  <rect width="576" height="432" fill="white"/>

  <!-- ground -->
  <line x1="20" y1="395" x2="556" y2="395" stroke="black" stroke-width="2"/>

  <!-- rear wheel -->
  <circle cx="170" cy="335" r="58" fill="none" stroke="black" stroke-width="4"/>
  <circle cx="170" cy="335" r="6" fill="black"/>
  <line x1="170" y1="277" x2="170" y2="393" stroke="black" stroke-width="1"/>
  <line x1="112" y1="335" x2="228" y2="335" stroke="black" stroke-width="1"/>
  <line x1="129" y1="294" x2="211" y2="376" stroke="black" stroke-width="1"/>
  <line x1="211" y1="294" x2="129" y2="376" stroke="black" stroke-width="1"/>

  <!-- front wheel -->
  <circle cx="450" cy="335" r="58" fill="none" stroke="black" stroke-width="4"/>
  <circle cx="450" cy="335" r="6" fill="black"/>
  <line x1="450" y1="277" x2="450" y2="393" stroke="black" stroke-width="1"/>
  <line x1="392" y1="335" x2="508" y2="335" stroke="black" stroke-width="1"/>
  <line x1="409" y1="294" x2="491" y2="376" stroke="black" stroke-width="1"/>
  <line x1="491" y1="294" x2="409" y2="376" stroke="black" stroke-width="1"/>

  <!-- frame: chain stay, seat tube, top tube, seat stay, down tube, fork -->
  <line x1="170" y1="335" x2="310" y2="325" stroke="black" stroke-width="5"/>
  <line x1="310" y1="325" x2="290" y2="205" stroke="black" stroke-width="5"/>
  <line x1="290" y1="205" x2="395" y2="225" stroke="black" stroke-width="5"/>
  <line x1="290" y1="205" x2="170" y2="335" stroke="black" stroke-width="5"/>
  <line x1="310" y1="325" x2="395" y2="225" stroke="black" stroke-width="5"/>
  <line x1="395" y1="225" x2="450" y2="335" stroke="black" stroke-width="5"/>

  <!-- bottom bracket -->
  <circle cx="310" cy="325" r="7" fill="black"/>

  <!-- seat -->
  <ellipse cx="285" cy="200" rx="22" ry="5" fill="black"/>

  <!-- handlebars (stem + bars) -->
  <line x1="395" y1="225" x2="430" y2="170" stroke="black" stroke-width="5"/>
  <line x1="430" y1="170" x2="475" y2="165" stroke="black" stroke-width="5"/>
  <line x1="475" y1="165" x2="478" y2="180" stroke="black" stroke-width="5"/>
  <line x1="430" y1="170" x2="395" y2="178" stroke="black" stroke-width="5"/>

  <!-- crank arms + pedals -->
  <line x1="310" y1="325" x2="290" y2="358" stroke="black" stroke-width="4"/>
  <line x1="310" y1="325" x2="332" y2="292" stroke="black" stroke-width="4"/>
  <rect x="276" y="354" width="28" height="8" fill="black"/>
  <rect x="320" y="286" width="28" height="8" fill="black"/>

  <!-- pelican legs (behind body) -->
  <line x1="270" y1="180" x2="290" y2="358" stroke="black" stroke-width="4"/>
  <line x1="298" y1="180" x2="332" y2="292" stroke="black" stroke-width="4"/>

  <!-- pelican body -->
  <ellipse cx="275" cy="145" rx="72" ry="48" fill="white" stroke="black" stroke-width="4"/>

  <!-- tail feathers -->
  <path d="M 208 138 L 175 118 L 188 152 Z" fill="white" stroke="black" stroke-width="3"/>

  <!-- wing -->
  <path d="M 240 110 Q 290 95 325 138 Q 285 158 240 110 Z"
        fill="white" stroke="black" stroke-width="3"/>
  <path d="M 258 130 Q 285 122 310 142" fill="none" stroke="black" stroke-width="2"/>
  <path d="M 268 118 Q 295 110 318 130" fill="none" stroke="black" stroke-width="2"/>

  <!-- neck -->
  <path d="M 322 122 Q 348 90 365 70" fill="none" stroke="black" stroke-width="5"/>
  <path d="M 312 138 Q 342 105 358 78" fill="none" stroke="black" stroke-width="5"/>

  <!-- head -->
  <circle cx="370" cy="65" r="24" fill="white" stroke="black" stroke-width="4"/>

  <!-- eye -->
  <circle cx="380" cy="58" r="3.5" fill="black"/>

  <!-- beak: upper mandible -->
  <path d="M 388 60 L 478 70 L 478 76 L 390 72 Z"
        fill="white" stroke="black" stroke-width="3"/>
  <!-- beak: lower mandible / pouch -->
  <path d="M 388 72 Q 425 112 478 78 L 478 73 L 388 70 Z"
        fill="white" stroke="black" stroke-width="3"/>

  <!-- webbed feet on pedals -->
  <path d="M 278 358 L 308 358 L 293 372 Z" fill="black"/>
  <path d="M 318 290 L 348 290 L 333 304 Z" fill="black"/>

  <!-- caption -->
  <text x="288" y="425" font-family="monospace" font-size="14"
        text-anchor="middle" fill="black">PELICAN  EXPRESS</text>
</svg>
"""


def main() -> None:
    out = Path(__file__).resolve().parent
    svg_path = out / "pelican.svg"
    png_path = out / "pelican_preview.png"
    receipt_path = out / "pelican.png"

    svg_path.write_text(SVG)

    cairosvg.svg2png(
        bytestring=SVG.encode("utf-8"),
        write_to=str(png_path),
        output_width=PRINT_WIDTH_DOTS,
    )

    rgba = Image.open(png_path).convert("RGBA")
    white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    flat = Image.alpha_composite(white_bg, rgba).convert("L")
    bw = flat.convert("1", dither=Image.FLOYDSTEINBERG)
    bw.save(receipt_path, optimize=True)

    w, h = bw.size
    print(f"SVG     : {svg_path}")
    print(f"PNG     : {png_path}  size={Image.open(png_path).size}")
    print(f"1-bit   : {receipt_path}  size={(w, h)}  mode={bw.mode}")
    print(f"On paper: {w/8:.1f} mm wide × {h/8:.1f} mm long  @ 203 dpi")


if __name__ == "__main__":
    main()
