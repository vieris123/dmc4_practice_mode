r"""build_pause_labels.py: the practice menu's own labels on the pause sheet, in the game's lettering.

The pause sheet (rom_pc\id\<language>\pause.arc -> id\pause\main01_NOMIP_BM.tex, DXT5 1024 x 544, frames in
id\pause\main01.anm; Vibed\RE\pause_menu.md) holds the cut practice mode's labels (D.T. GAUGE, NORMAL, INFINITY, NO
DAMAGE) but not all the practice menu needs. LABELS are drawn with tools\font (the menus' metal lettering cut out of
the game's own sheets, label.py), put on unused spots of the sheet (SLOTS) and become new frames appended to the .anm
from 45 on (the .anm has no sequences: its groups are the whole file). Only the DXT5 blocks of the slots are encoded
again; every other byte of both files stays the game's. The plugin (src\practice_menu.cpp) refers to the frames by
number.

The files have to go back into the arc: HDD File Priority skips every id\ path, so loose copies are never read. The
arc's entries are xmem-compressed, so ARCtool both ways, keeping the file order:
    ARCtool -pc -dmc4 -x -txt -xmem -noxmemmagic -allowDuplicateExt -texRE5 pause.arc
    build_pause_labels.py pause\id\pause <out>   then copy <out>\id\pause\* over pause\id\pause
    ARCtool -pc -dmc4 -c -txt -xmem -noxmemmagic -alwayscomp -allowDuplicateExt -texRE5 -v 17 pause pause.arc.txt
The result is the package's nativePC\rom_pc\id\USA\pause.arc. The DXT5 encoder is Albam's (lib\dxt.py).

usage: build_pause_labels.py <extracted id\pause folder (the game's own files)> <out folder> [preview.png]
"""
import io, os, struct, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'font'))
sys.path.insert(0, r"E:\DMC mod stuffs\blender_addon\addons\albam\lib")
import label   # noqa: E402
import dxt     # noqa: E402

W = 1024                          # the sheet's width (DXT blocks a row: W / 4)
FIRST_FRAME = 45                  # the .anm has 0-44
LABEL_FRAME_LIKE = 30             # D.T. GAUGE: the frame whose fields the new ones copy (anchor, CBA)
# unused spots: x0, y0, x1, y1, 4-aligned. 512, 0 holds a PS3 prompt (ポーズ解除) no frame shows; the sheet has no
# empty 200 x 40 spot.
SLOTS = [(512, 0, 744, 40)]
# frame 45 on, in order: (text, slot); upper case = capital, lower case = small cap (label.py)
LABELS = [
    ('H.p.', 0),                  # 45: PLAYER SETTING's HP row
]


def decode(tex):
    """(offset of the pixels, RGBA image) of a DXT5 .tex"""
    assert tex[:4] == b'TEX\0' and tex[0x14:0x18] == b'DXT5'
    w, h = struct.unpack_from('<HH', tex, 0x0C)
    off = struct.unpack_from('<I', tex, 0x28)[0]
    dds = bytearray(128)
    struct.pack_into('<4sIIIIIII', dds, 0, b'DDS ', 124, 0x81007, h, w, w * h, 0, 1)
    struct.pack_into('<II4s', dds, 76, 32, 4, b'DXT5')
    struct.pack_into('<I', dds, 108, 0x1000)
    return off, Image.open(io.BytesIO(bytes(dds) + tex[off:off + w * h])).convert('RGBA')


def main(src, dst, preview=None):
    tex = open(os.path.join(src, 'main01_NOMIP_BM.tex'), 'rb').read()
    anm = open(os.path.join(src, 'main01.anm'), 'rb').read()
    off, _ = decode(tex)
    ident, ver, flag, groups, seqs = struct.unpack_from('<BBHHH', anm, 0)
    assert (ident, groups, seqs) == (0x21, FIRST_FRAME, 0), 'not the game\'s own main01.anm: %r' % ((ident, groups, seqs),)
    p, like = 8, None
    for g in range(groups):
        n = struct.unpack_from('<I', anm, p)[0]
        if g == LABEL_FRAME_LIKE: like = bytes(anm[p + 4:p + 4 + 0x14])
        p += 4 + 0x14 * n
    assert p == len(anm)

    areas = {i: Image.new('RGBA', (s[2] - s[0], s[3] - s[1]), (0, 0, 0, 0)) for i, s in enumerate(SLOTS)}
    used = {i: 0 for i in areas}
    new_anm = bytearray(anm)
    for k, (text, slot) in enumerate(LABELS):
        x0, y0, x1, y1 = SLOTS[slot]
        lab = label.render(text)
        if used[slot] + lab.width > x1 - x0:
            raise SystemExit('%r (%d px) doesn\'t fit slot %d (%d px left)' % (text, lab.width, slot, x1 - x0 - used[slot]))
        x = x0 + used[slot]
        areas[slot].alpha_composite(lab, (used[slot], 0))
        used[slot] += lab.width + 4
        fr = bytearray(like)
        fr[0], fr[1] = x & 0xFF, y0 & 0xFF
        struct.pack_into('<hh', fr, 8, lab.width, y1 - y0)
        struct.pack_into('<H', fr, 0x0E, ((x >> 8) & 3) | (((y0 >> 8) & 3) << 2))
        new_anm += struct.pack('<I', 1) + fr
        print('frame %d: %r, %d x %d at %d, %d' % (FIRST_FRAME + k, text, lab.width, y1 - y0, x, y0))
    struct.pack_into('<H', new_anm, 4, groups + len(LABELS))

    data = bytearray(tex)
    for i, (x0, y0, x1, y1) in enumerate(SLOTS):
        blocks = dxt.encode(np.asarray(areas[i]), b'DXT5')      # (x1 - x0) / 4 blocks a row, 16 bytes each
        row_bytes = (x1 - x0) // 4 * 16
        for by in range((y1 - y0) // 4):
            at = off + ((y0 // 4 + by) * (W // 4) + x0 // 4) * 16
            data[at:at + row_bytes] = blocks[by * row_bytes:(by + 1) * row_bytes]
    assert len(data) == len(tex)

    os.makedirs(os.path.join(dst, 'id', 'pause'), exist_ok=True)
    open(os.path.join(dst, 'id', 'pause', 'main01_NOMIP_BM.tex'), 'wb').write(data)
    open(os.path.join(dst, 'id', 'pause', 'main01.anm'), 'wb').write(new_anm)
    if preview:
        _, back = decode(bytes(data))
        pv = Image.new('RGBA', (512, 40 * (len(SLOTS) + 1)), (40, 30, 40, 255))
        for i, (x0, y0, x1, y1) in enumerate(SLOTS):
            pv.alpha_composite(back.crop((x0, y0, x1, y1)), (0, 40 * i))
        pv.alpha_composite(back.crop((768, 200, 1024, 240)), (0, 40 * len(SLOTS)))   # D.T. GAUGE, to compare
        pv.resize((pv.width * 3, pv.height * 3), Image.LANCZOS).save(preview)


if __name__ == '__main__':
    main(*sys.argv[1:4])
