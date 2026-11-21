r"""label.py: a menu label in the game's slanted metal lettering, from the glyph sheet extract_glyphs.py made.

    render("Enemy H.p.")  ->  PIL RGBA image, 40 px high, cropped to its ink (+ 2 px)

Upper case = capitals, lower case = small caps, the way the game's labels are set (D.t. Gauge, Skill Up). Digits and
: ; . , ? % / ( ) ' - and the middle dot / x sign (· ×) are there too. The glyphs are upright in the sheet:
they're put side by side, each taking its own width (the room the source word gave it), then the row is slanted
back like the game's.
"""
import json, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
_font = None


def font():
    global _font
    if _font is None:
        meta = json.load(open(os.path.join(HERE, 'glyphs.json'), encoding='utf-8'))
        sheet = np.asarray(Image.open(os.path.join(HERE, 'glyphs.png')).convert('RGBA'))
        _font = meta, sheet
    return _font


def _over(dst, src, x):
    """alpha-composite src onto dst at column x (dst grows as needed)"""
    w = src.shape[1]
    d = dst[:, x:x + w].astype(float); s = src.astype(float)
    a_s = s[..., 3:] / 255; a_d = d[..., 3:] / 255
    a_o = a_s + a_d * (1 - a_s)
    rgb = (s[..., :3] * a_s + d[..., :3] * a_d * (1 - a_s)) / np.maximum(a_o, 1e-6)
    dst[:, x:x + w] = np.concatenate([rgb, a_o * 255], 2).clip(0, 255).astype(np.uint8)


def render(text, tracking=0):
    """tracking: extra pixels between letters"""
    meta, sheet = font()
    row, g = meta['row'], meta['glyphs']
    missing = [c for c in text if c != ' ' and c not in g]
    if missing: raise ValueError('no glyph for %r' % ''.join(sorted(set(missing))))
    width = sum(meta['space'] if c == ' ' else g[c][2] + tracking for c in text) + 4
    out = np.zeros((row, width, 4), np.uint8)
    x = 2
    for c in text:
        if c == ' ': x += meta['space']; continue
        gx, gy, gw = g[c]
        _over(out, sheet[gy:gy + row, gx:gx + gw], x)
        x += gw + tracking
    # slant back: row y moves right by (slant_base - y) x slant, as the game's lettering leans
    s, base = meta['slant'], meta['slant_base']
    pad = int(np.ceil(base * s)) + 2
    sl = np.zeros((row, width + 2 * pad, 4), np.uint8)
    for y in range(row):
        d = int(round((base - y) * s))
        sl[y, pad + d:pad + d + width] = out[y]
    cols = np.nonzero((sl[..., 3] > 8).any(0))[0]
    return Image.fromarray(sl[:, max(0, cols[0] - 2):cols[-1] + 3])


if __name__ == '__main__':
    import sys
    texts = sys.argv[2:] or ['H.p.']
    imgs = [render(t) for t in texts]
    pv = Image.new('RGBA', (max(i.width for i in imgs) + 8, 42 * len(imgs)), (40, 30, 40, 255))
    for k, i in enumerate(imgs): pv.alpha_composite(i, (4, 42 * k + 1))
    pv.resize((pv.width * 2, pv.height * 2), Image.LANCZOS).save(sys.argv[1])
