"""Builds app/static/claudebox-symbols-<version>.woff2: symbols that JetBrains Mono Nerd Font lacks, taken from the Noto
fonts and fitted to its cell width. Phones often have no font for them, Claude Code uses them (for example U+23F5).

  apt-get download fonts-noto-core && dpkg-deb -x fonts-noto-core_*.deb noto
  uvx --from 'fonttools[woff]' python tools/build-symbols.py <base.woff2> noto/usr/share/fonts/truetype/noto <out.woff2>
"""
import sys
import unicodedata

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont

SOURCES = ["NotoSansSymbols2", "NotoSansSymbols", "NotoSansMath", "NotoSans"]
CELL, INK, MIDDLE = 600, 570, 365  # units of a 1000 unit em, as in the base font
# shown as colour emoji by default, leave them to the system
EMOJI = set("⌚⌛⏩⏪⏫⏬⏰⏳◽◾☔☕♿⚓⚡⚪⚫⚽⚾⛄⛅⛎⛔⛪⛲⛳⛵⛺⛽✅✊✋✨❌❎❓❔❕❗➕➖➗➰➿⬛⬜⭐⭕") | set(map(chr, range(0x2648, 0x2654)))

base, noto, out = sys.argv[1:]
known = set(TTFont(base).getBestCmap())
glyphs, metrics, cmap = {".notdef": TTGlyphPen(None).glyph()}, {".notdef": (CELL, 0)}, {}
for source in SOURCES:
    font = TTFont(f"{noto}/{source}-Regular.ttf")
    assert font["head"].unitsPerEm == 1000
    shapes = font.getGlyphSet()
    for code, name in font.getBestCmap().items():
        if not 0x2010 <= code < 0x2C00 or code in known or code in cmap or chr(code) in EMOJI:
            continue
        if unicodedata.category(chr(code))[0] in "ZCM":  # spaces, control characters, combining marks
            continue
        bounds = BoundsPen(shapes)
        shapes[name].draw(bounds)
        if not bounds.bounds:
            continue
        x0, _, x1, _ = bounds.bounds
        if 0x2800 <= code < 0x2900:  # braille: the position of the dots matters
            scale = min(1, CELL / shapes[name].width)
            dx = (CELL - shapes[name].width * scale) / 2
        else:
            scale = min(1, INK / (x1 - x0))
            dx = (CELL - (x0 + x1) * scale) / 2
        shape, pen = DecomposingRecordingPen(shapes), TTGlyphPen(None)
        shapes[name].draw(shape)
        shape.replay(TransformPen(pen, (scale, 0, 0, scale, dx, MIDDLE * (1 - scale))))
        new = f"uni{code:04X}"
        glyphs[new], cmap[code] = pen.glyph(), new
        metrics[new] = (CELL, 0)

builder = FontBuilder(1000, isTTF=True)
builder.setupGlyphOrder(list(glyphs))
builder.setupCharacterMap(cmap)
builder.setupGlyf(glyphs)
builder.setupHorizontalMetrics({n: (CELL, getattr(glyphs[n], "xMin", 0) or 0) for n in glyphs})
builder.setupHorizontalHeader(ascent=1020, descent=-300)
builder.setupNameTable({"familyName": "Claudebox Symbols", "styleName": "Regular",
                        "copyright": "Based on the Noto fonts, Copyright Google LLC",
                        "licenseDescription": "SIL Open Font License, Version 1.1"})
builder.setupOS2(sTypoAscender=1020, sTypoDescender=-300, usWinAscent=1020, usWinDescent=300)
builder.setupPost(isFixedPitch=1)
builder.font.flavor = "woff2"
builder.save(out)
print(len(cmap), "symbols")
