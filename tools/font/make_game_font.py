r"""make_game_font.py: the glyph sheet (glyphs.png / glyphs.json) as a game font, so the hook can print any text in the
menus' slanted metal lettering (dmc4_hook sdk\Menus label fonts; the practice menu's text rows).

Writes <out>\label_font.tex and <out>\label_font.msg (the package's nativePC\practice\, loaded by the plugin's
dmc4_pause_row.font = "practice\\label_font"):

  .tex  DXT5, 1024 x 256, no mips: one 64 x 48 cell a glyph, 16 a row. Each cell holds its glyph already slanted (as
        label.py slants a row), the glyph's pen origin BEARING px from the cell's left, the 40-px row at the cell's top.
  .msg  an rMessage (Vibed\RE\menus.md, "Message files"): font 32 x 48 (code = 2 x cell, as moji00's), sheet 1024 x 256.
        Message 0 = the ASCII table sMessage::printf reads (chars 0x20-0x7E, entry = cell code + the width it shows in
        1/128 of 64 px; at most 120); message 1 = the metrics the hook draws with: per char, code = the pen advance (px),
        advance byte = the bearing (px the cell starts left of the pen). Characters without a glyph are spaces;
        '*' is the x sign.

The game cuts each printed character to its own width and puts the next one after it (sMessage::getCharVramRect
0x49A620, printf 0x49A990), so slanted letters, which lean over their neighbours, can't be printed as one string: the
hook prints them one at a time at pen + advance (sdk\Menus.cpp label fonts).

usage: make_game_font.py <out folder>
"""
import json, os, struct, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, r"E:\DMC mod stuffs\blender_addon\addons\albam\lib")
import dxt     # noqa: E402

CELL_W, CELL_H, PER_ROW = 64, 48, 16
SHEET_W, SHEET_H = CELL_W * PER_ROW, 256
FONT_W, FONT_H = CELL_W // 2, CELL_H
BEARING = 4                      # room left of the pen: the slant moves the bottom rows 1 px left, the side room 2
ALIASES = {'*': '\u00d7'}
END = (0, 1, 4)                  # the end of a message (flag 4, control 1), as every game .msg


def cells(meta, sheet):
    """{char: slanted 64 x 48 cell image (uint8 RGBA)}"""
    row, s, base = meta['row'], meta['slant'], meta['slant_base']
    out = {}
    for ch, (gx, gy, gw) in meta['glyphs'].items():
        up = np.zeros((CELL_H, CELL_W, 4), np.uint8)
        up[:row, BEARING:BEARING + gw] = sheet[gy:gy + row, gx:gx + gw]
        cell = np.zeros_like(up)
        for y in range(row):
            d = int(round((base - y) * s))
            src = up[y]
            if d >= 0: cell[y, d:] = src[:CELL_W - d]
            else: cell[y, :d] = src[-d:]
        out[ch] = cell
    return out


def used_width(cell):
    cols = np.nonzero((cell[..., 3] > 0).any(0))[0]
    return int(cols[-1]) + 1 if len(cols) else 1


def main(out):
    meta = json.load(open(os.path.join(HERE, 'glyphs.json'), encoding='utf-8'))
    sheet = np.asarray(Image.open(os.path.join(HERE, 'glyphs.png')).convert('RGBA'))
    cs = cells(meta, sheet)
    order = [' '] + sorted(cs)                                   # cell 0 = empty (the space)
    assert len(order) <= PER_ROW * (SHEET_H // CELL_H), len(order)
    img = np.zeros((SHEET_H, SHEET_W, 4), np.uint8)
    code = {}
    for i, ch in enumerate(order):
        x, y = (i % PER_ROW) * CELL_W, (i // PER_ROW) * CELL_H
        if ch in cs: img[y:y + CELL_H, x:x + CELL_W] = cs[ch]
        code[ch] = 2 * i
    table, metrics = [], []
    for c in range(0x20, 0x7F):
        ch = ALIASES.get(chr(c), chr(c))
        if ch not in cs: ch = ' '
        if ch == ' ':
            pen, shown = meta['space'], 1
        else:
            pen = meta['glyphs'][ch][2]
            shown = used_width(cs[ch])
            assert shown <= 60, (ch, shown)                      # getCharVramRect caps the width at 120 / 128
        table.append((code[ch], min(120, 2 * shown), 0))
        metrics.append((pen, BEARING, 0))
    body = b''.join(struct.pack('<HBB', *e) for e in table + [END] + metrics + [END])
    head = struct.pack('<3sBIIBBBBHHHHIHBBI28s', b'MSG', 0x32, 0x40, 0x40 + len(body), 0, 0, 8, 0,
                       SHEET_W, SHEET_H, FONT_W, FONT_H, 0, 2, 1, 0, 0, bytes(28))
    os.makedirs(out, exist_ok=True)
    open(os.path.join(out, 'label_font.msg'), 'wb').write(head + body)

    # .tex as the pause sheet's (id\pause\main01_NOMIP_BM.tex): version 0x70, one mip, DXT5, pixels at 0x2C
    tex = bytearray(0x2C)
    tex[0:4] = b'TEX\0'
    struct.pack_into('<HHBBH', tex, 4, 0x70, 0x22, 1, 1, 0)
    struct.pack_into('<HHI4s4fI', tex, 0x0C, SHEET_W, SHEET_H, 0, b'DXT5', 1, 1, 1, 1, 0x2C)
    tex += dxt.encode(img, b'DXT5')
    assert len(tex) == 0x2C + SHEET_W * SHEET_H
    open(os.path.join(out, 'label_font.tex'), 'wb').write(tex)
    Image.fromarray(img).save(os.path.join(out, 'label_font_preview.png')) if '--preview' in sys.argv else None
    print('%d glyphs, %d x %d sheet, msg %d bytes' % (len(order) - 1, SHEET_W, SHEET_H, len(head + body)))


if __name__ == '__main__':
    main(sys.argv[1])
