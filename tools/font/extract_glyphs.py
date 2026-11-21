r"""extract_glyphs.py: the menus' slanted metal lettering as a glyph sheet (glyphs.png + glyphs.json, next to this file).

DMC4 draws its menu words as pictures: capitals and small caps, 40 px rows, the capitals 25 px of bright metal on
baseline row 31, small caps 19 px, slanted about 1 px in 7, a dark opaque edge around every letter. There's no font,
so the letters are cut out of the words the game's sheets hold:
  - words: the bright (selected) copies of the pause, mission menu, options, PC settings, Power Up, Systems, game
    options, network and gallery menus (WORDS: sheet, .anm frame, text; upper case = capital, lower case = small cap);
  - K: the library's KEY ITEM (its rows are 64 px, the letters the same size 16 px lower);
  - digits and the x sign: PC settings' gold ones (same lettering as its ON / OFF, a little shorter than the
    capitals), turned silver; : ; , % and the middle dot: the library's number sheet (suji), toned down to the
    silver (its digits are whiter with a heavier edge than the menu words, so they aren't used); . ' - ( ) / ? from
    the words;
  - made up, no menu has them: J and j (a mirrored U's thick stem and bowl), Z and z (an N turned a quarter, which
    puts the thick diagonal where a Z has it), W (two V's run together).

Words are cut into letters in de-slanted space (each row shifted by its height x 1/7, so the letters stand
upright): the cuts go where the metal is darkest between letters, chosen by dynamic programming with each letter's
usual width (the alpha is no help: the dark edges of neighbouring letters run together). Of every letter's copies,
the one with the cleanest cuts and the most usual width is kept (PICK and MANUAL override a few). The glyphs stay
de-slanted in the sheet; label.py lays them out and slants the result back.

usage: extract_glyphs.py <folder with the arcs extracted, one folder per arc named as in SHEETS> [preview.png]
Extract each arc with ARCtool -pc -dmc4 -x -xmem -noxmemmagic -allowDuplicateExt -texRE5 <arc>, then rename its
folder. Only the US English sheets: the words have to be the ones in WORDS.
"""
import collections, io, json, os, struct, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SLANT = 1 / 7.0                   # px right per px up
BASE = 34                         # the row the slant turns about (de-slant and re-slant must agree)
BASELINE = 31                     # metal bottom of capitals and small caps in a 40 px row
ROW = 40

# name: (arc under nativePC, folder it was extracted to, texture, layout, unused, row offset in a frame)
SHEETS = {
    'pause': (r'rom_pc\id\USA\pause.arc', 'pause', r'id\pause\main01_NOMIP_BM.tex', r'id\pause\main01.anm', 0, 0),
    'mm': (r'rom_pc\id\USA\missionSelect.arc', 'missionSelect', r'id\pc\mm_mm01_NOMIP_BM.tex', r'id\pc\mm_mm01.anm', 1, 0),
    'opt': (r'rom_pc\id\option\option_main.arc', 'option_main', r'id\pc\main_pc_NOMIP_BM.tex', r'id\pc\main_pc.anm', 1, 0),
    'set': (r'rom_pc\id\option\option_set.arc', 'option_set', r'id\pc\set_pc_NOMIP_BM.tex', r'id\pc\set_pc.anm', 1, 0),
    'top': (r'rom\id\powerup\top.arc', 'top', r'id\powup\powup_top_NOMIP_BM.tex', r'id\powup\powup_top.anm', 0, 0),
    'sutop': (r'rom\id\powerup\sutop.arc', 'sutop', r'id\powup\powup_sutop_NOMIP_BM.tex', r'id\powup\powup_sutop.anm', 0, 0),
    'style': (r'rom\id\powerup\style.arc', 'style', r'id\powup\powup_style_NOMIP_BM.tex', r'id\powup\powup_style.anm', 0, 0),
    'tuzyo': (r'rom\id\powerup\tuzyo.arc', 'tuzyo', r'id\powup\powup_tuzyo_NOMIP_BM.tex', r'id\powup\powup_tuzyo.anm', 0, 0),
    'majin': (r'rom\id\powerup\majin.arc', 'majin', r'id\powup\powup_majin_NOMIP_BM.tex', r'id\powup\powup_majin.anm', 0, 0),
    'auto': (r'rom\id\powerup\autopac.arc', 'autopac', r'id\powup\powup_autopac_NOMIP_BM.tex', r'id\powup\powup_autopac.anm', 0, 0),
    'sys': (r'rom\id\game_system.arc', 'game_system', r'id\sys\sys01_NOMIP_BM.tex', r'id\sys\sys01.anm', 0, 0),
    'game': (r'rom\id\option\option_game.arc', 'option_game', r'id\option\opt01_NOMIP_BM_HQ.tex', r'id\option\opt01.anm', 1, 0),
    'net': (r'rom\id\network.arc', 'network', r'id\net\network01_NOMIP_BM.tex', r'id\net\network01.anm', 0, 0),
    'gal': (r'rom\id\gallery\top.arc', 'gallery_top', r'id\gallery\gallery01_NOMIP_BM.tex', r'id\gallery\gallery01.anm', 0, 0),
    'libra': (r'rom\id\USA\libra\library.arc', 'library', r'id\libra\libra_00_NOMIP.tex', r'id\libra\libra_00.anm', 0, 16),
    'suji': (r'rom\id\USA\libra\library.arc', 'library', r'id\suji\suji_NOMIP.tex', r'id\suji\suji.anm', 0, 0),
}

WORDS = [
    ('pause', 8, 'Item'), ('pause', 9, 'Skill List'), ('pause', 10, 'Map'), ('pause', 11, 'Systems'),
    ('pause', 12, 'Exit Pause Menu'), ('pause', 22, 'Restart'), ('pause', 25, 'Skill Up'), ('pause', 28, 'Practice End'),
    ('pause', 30, 'D.t. Gauge'), ('pause', 32, 'Exit'), ('pause', 35, 'Cockpit Display'),
    ('mm', 14, 'Human'), ('mm', 15, 'Devil Hunter'), ('mm', 16, 'Son of Sparda'), ('mm', 17, 'Dante Must Die'),
    ('mm', 18, 'Heaven or Hell'), ('mm', 19, 'Bloody Palace'), ('mm', 20, 'Story Theater'), ('mm', 21, 'Total Ranking'),
    ('mm', 22, 'Gallery'), ('mm', 23, 'Library'), ('mm', 24, 'Practice'), ('mm', 25, 'Hell and Hell'),
    ('mm', 26, 'Save / Load'), ('mm', 61, 'My History'), ('mm', 68, 'Xbox LIVE'), ('mm', 72, 'Options'),
    ('opt', 6, 'Game Options'), ('opt', 7, 'PC Settings'), ('opt', 8, 'Sound'), ('opt', 9, 'Brightness'),
    ('opt', 10, 'Control (keyboard)'), ('opt', 11, 'Control (gamepad)'), ('opt', 12, 'Subtitles'),
    ('opt', 13, 'Vibration'), ('opt', 14, 'Default'), ('opt', 15, 'Exit'),
    ('set', 50, 'Resolution'), ('set', 51, 'Msaa'), ('set', 52, 'Full Screen'), ('set', 53, 'Display Frequency'),
    ('set', 54, 'Texture Resolution'), ('set', 55, 'Vsync'), ('set', 56, 'Quality'), ('set', 57, 'Default'),
    ('set', 58, 'Exit'), ('set', 101, 'Frame Rate'), ('set', 109, 'Shadow Quality'),
    ('top', 14, 'Skill Up'), ('top', 15, 'Item'), ('top', 16, 'Exit'),
    ('sutop', 14, 'Guns'), ('sutop', 15, 'Red Queen'), ('sutop', 16, 'Devil Bringer'), ('sutop', 17, 'Auto Skill Up'),
    ('sutop', 18, 'Skill List'), ('sutop', 19, 'Cancel All'), ('sutop', 20, 'Swords'), ('sutop', 21, 'Styles'),
    ('sutop', 32, 'Abilities'), ('sutop', 33, 'Devil Trigger'), ('sutop', 36, 'Blue Rose'), ('sutop', 38, 'Yamato'),
    ('style', 15, 'Trickster'), ('style', 16, 'Swordmaster'), ('style', 17, 'Gunslinger'), ('style', 18, 'Royalguard'),
    ('style', 19, 'Devil Bringer'), ('tuzyo', 14, 'Abilities'), ('majin', 14, 'Devil Trigger'),
    ('auto', 14, 'Orthodox'), ('auto', 15, 'Variety'), ('auto', 16, 'Novice'),
    ('sys', 4, 'Save Data'), ('sys', 5, 'Quit Mission'), ('sys', 6, 'Retry Mission'), ('sys', 7, 'Options'),
    ('sys', 8, 'Exit'),
    ('game', 1, 'Game Options'), ('game', 2, 'Sound'), ('game', 3, 'Brightness'), ('game', 4, 'Subtitles'),
    ('game', 5, 'Control'), ('game', 12, 'Lock - On Display'), ('game', 13, 'Lock - On Type'), ('game', 14, 'Mini - Map'),
    ('game', 15, 'Turbo'), ('game', 31, 'Default'), ('game', 32, 'Exit'), ('game', 43, 'Vibration'),
    ('game', 45, 'Camera'), ('game', 51, 'Tutorial'), ('game', 53, 'Motion Sensor'),
    ('net', 14, 'Ranking'), ('net', 15, 'My History'), ('net', 16, "Friend's History"), ('net', 17, 'Exit'),
    ('net', 23, 'Leaderboard'),
    ('gal', 33, '???'), ('gal', 35, 'Game Clear Bonus Art'), ('gal', 37, 'Character Images'), ('gal', 39, 'Publicity Art'),
    ('gal', 41, 'History of DMC'),
    ('libra', 13, 'Key Item'),
]
# widths the medians get wrong: letters that always run into a neighbour
FIXED_WIDTHS = {'C': 27.0, 'T': 25.0, 'h': 21.0, ')': 11.0, '(': 11.0, '/': 15.0, '.': 8.0, "'": 7.0, ' ': 8.0}
# the word to take a letter from, where the automatic pick is a bad copy
PICK = {'T': ('game', 13), 'K': ('libra', 13), 'c': ('pause', 28), ')': ('opt', 10)}
# letters the cuts split wrongly everywhere: (sheet, frame, first column, end column) in the de-slanted word
MANUAL = {'h': ('opt', 9, 85, 108), 't': ('pause', 30, 46, 66), '.': ('pause', 30, 40, 46)}
# the number sheet's frames: 0-9 : ; . , ? % / ( ) middle dot, x sign (the silver set); only SUJI_TAKE are used
SUJI = '0123456789:;.,?%/()·×'
SUJI_TAKE = ':;,%·'
GOLD = {str(i): i for i in range(10)}            # PC settings' gold digits: frame of each
GOLD['×'] = 42
WORD_PUNCT = "'-()/?."            # punctuation taken from the words
METAL = 110                       # brightness x alpha above which a pixel is the letter's metal


# ---------------------------------------------------------------------------------------------------- sheets
def load_tex(path):
    t = open(path, 'rb').read()
    w, h = struct.unpack_from('<HH', t, 0x0C); off = struct.unpack_from('<I', t, 0x28)[0]
    if struct.unpack_from('<I', t, 0x14)[0] == 21:                  # A8R8G8B8
        return np.asarray(Image.frombytes('RGBA', (w, h), t[off:off + w * h * 4], 'raw', 'BGRA'))
    dds = bytearray(128)
    struct.pack_into('<4sIIIIIII', dds, 0, b'DDS ', 124, 0x81007, h, w, w * h, 0, 1)
    struct.pack_into('<II4s', dds, 76, 32, 4, t[0x14:0x18]); struct.pack_into('<I', dds, 108, 0x1000)
    return np.asarray(Image.open(io.BytesIO(bytes(dds) + t[off:off + w * h])).convert('RGBA'))


def load_frames(path):
    """{frame: (x, y, w, h)} of a .anm (the first sprite of each group)"""
    a = open(path, 'rb').read()
    groups = struct.unpack_from('<H', a, 4)[0]
    p = 8; out = {}
    for g in range(groups):
        n = struct.unpack_from('<I', a, p)[0]; p += 4
        for i in range(n):
            u, v, ox, oy, cba, fl, sw, sh, rot, f2, sx, sy = struct.unpack_from('<BBbbHHhhhHhh', a, p); p += 0x14
            if i == 0: out[g] = (u + 256 * (f2 & 3), v + 256 * ((f2 >> 2) & 3), sw, sh)
    return out


class Sheets:
    def __init__(self, root):
        self.root = root; self.cache = {}

    def get(self, name):
        if name not in self.cache:
            arc, folder, tex, anm, up, yoff = SHEETS[name]
            self.cache[name] = (load_tex(os.path.join(self.root, folder, tex)),
                                load_frames(os.path.join(self.root, folder, anm)))
        return self.cache[name]

    def word(self, name, frame):
        """the frame as a 40 px row on the common baseline"""
        img, frames = self.get(name)
        x, y, w, h = frames[frame]
        yoff = SHEETS[name][5]
        row = img[y + yoff:y + yoff + ROW, x:x + w]
        if row.shape[0] < ROW: row = np.concatenate([row, np.zeros((ROW - row.shape[0],) + row.shape[1:], row.dtype)])
        # the word's own baseline (rows differ, even on one sheet): the commonest bottom of its metal columns
        m = metal(row) > METAL
        bottoms = [int(np.nonzero(m[:, c])[0].max()) for c in range(m.shape[1]) if m[:, c].any()]
        base = collections.Counter(bottoms).most_common(1)[0][0]
        return np.roll(row, BASELINE - base, 0)


# ---------------------------------------------------------------------------------------------------- slant
def deslant(img):
    h, w = img.shape[:2]; pad = int(np.ceil(BASE * SLANT)) + 2
    out = np.zeros((h, w + 2 * pad) + img.shape[2:], img.dtype)
    for y in range(h):
        d = int(round((BASE - y) * SLANT))
        out[y, pad - d:pad - d + w] = img[y]
    return out


def reslant(img):
    h, w = img.shape[:2]; pad = int(np.ceil(BASE * SLANT)) + 2
    out = np.zeros((h, w + 2 * pad) + img.shape[2:], img.dtype)
    for y in range(h):
        d = int(round((BASE - y) * SLANT))
        out[y, pad + d:pad + d + w] = img[y]
    return out


def metal(img):
    return img[..., :3].astype(float).mean(2) * img[..., 3] / 255


# ---------------------------------------------------------------------------------------------------- cutting
def default_width(c):
    if c == ' ': return 8
    if c in ".,'": return 7
    if c in '-/()?': return 11
    if c == 'I': return 15
    if c == 'i': return 11
    if c in 'MW': return 36
    if c in 'mw': return 25
    if c.isupper(): return 28
    return 19


def split(prof, text, widths):
    """cuts 0 = c0 < c1 < ... < cn = len(prof): segment k holds text[k]"""
    L = len(prof); n = len(text); INF = 1e18
    cut = prof / (prof.max() + 1e-9)
    best = np.full((n + 1, L + 1), INF); back = np.zeros((n + 1, L + 1), int); best[0, 0] = 0
    for k in range(1, n + 1):
        ew = widths.get(text[k - 1], default_width(text[k - 1]))
        lo, hi = max(2, int(ew * 0.5)), int(ew * 1.7) + 4
        xs = [L] if k == n else range(1, L)
        for x in xs:
            cc = 0 if x == L else cut[x] * 30
            for wdt in range(lo, min(hi, x) + 1):
                p = best[k - 1, x - wdt]
                if p >= INF: continue
                v = p + cc + ((wdt - ew) / ew) ** 2
                if v < best[k, x]: best[k, x] = v; back[k, x] = x - wdt
    cuts = [L]; x = L
    for k in range(n, 0, -1):
        x = back[k, x]; cuts.append(x)
    return cuts[::-1]


def cut_words(sheets):
    words = []
    for name, frame, text in WORDS:
        row = sheets.word(name, frame)
        cols = np.nonzero((row[..., 3] > 20).any(0))[0]
        row = row[:, max(0, cols[0] - 1):cols[-1] + 2]
        ds = deslant(row)
        lum = metal(ds)
        ink = np.nonzero(ds[..., 3].max(0) > 20)[0]
        x0, x1 = ink[0], ink[-1] + 1
        words.append(dict(sheet=name, frame=frame, text=text, ds=ds, lum=lum, prof=lum[:, x0:x1].sum(0), x0=x0))
    widths = dict(FIXED_WIDTHS)
    for _ in range(3):
        per = collections.defaultdict(list)
        for w in words:
            w['cuts'] = [c + w['x0'] for c in split(w['prof'], w['text'], widths)]
            for k, ch in enumerate(w['text']):
                per[ch].append(w['cuts'][k + 1] - w['cuts'][k])
        widths = {ch: float(np.median(v)) for ch, v in per.items()}
        widths.update(FIXED_WIDTHS)
    return words


def pick(words):
    """{char: (word, first column, end column)}"""
    cands = collections.defaultdict(list)
    for w in words:
        prof, mx, x0, t = w['prof'], w['prof'].max(), w['x0'], w['text']
        for k, ch in enumerate(t):
            if ch == ' ': continue
            a, b = w['cuts'][k], w['cuts'][k + 1]
            first, last = k == 0 or t[k - 1] == ' ', k == len(t) - 1 or t[k + 1] == ' '
            dl = 0 if first else prof[a - x0] / mx
            dr = 0 if last else (prof[b - x0] / mx if b - x0 < len(prof) else 0)
            cands[ch].append(dict(dirt=max(dl, dr), w=w, a=a, b=b, edges=first + last))
    out = {}
    for ch, cs in cands.items():
        if ch in PICK:
            cs = [c for c in cs if (c['w']['sheet'], c['w']['frame']) == PICK[ch]]
        good = [c for c in cs if c['dirt'] < 0.12] or sorted(cs, key=lambda c: c['dirt'])[:3]
        mw = np.median([c['b'] - c['a'] for c in good])
        good.sort(key=lambda c: abs(c['b'] - c['a'] - mw) / mw + c['dirt'] + 0.15 * c['edges'])
        c = good[0]; out[ch] = (c['w'], c['a'], c['b'])
    for ch, (name, frame, a, b) in MANUAL.items():
        w = next(w for w in words if (w['sheet'], w['frame']) == (name, frame))
        out[ch] = (w, a, b)
    return out


# ---------------------------------------------------------------------------------------------------- glyphs
def clean_edges(g, a_rel, b_rel):
    """a word cut keeps its neighbours' metal that crossed the cut: drop the metal that isn't connected to the
    letter's own (columns a_rel..b_rel hold the letter; the cut columns themselves are kept)"""
    return g


def metal_cols(g):
    c = np.nonzero((metal(g) > METAL).any(0))[0]
    return (int(c[0]), int(c[-1]) + 1) if len(c) else (0, g.shape[1])


def from_cell(img, margins):
    """a glyph from a picture of the letter alone (number sheet, made-up letters): crop to its metal, add the side
    room word letters have"""
    ml, mr = margins
    m0, m1 = metal_cols(img)
    a, b = max(0, m0 - ml), min(img.shape[1], m1 + mr)
    g = img[:, a:b]
    if m0 - ml < 0: g = np.concatenate([np.zeros((ROW, ml - m0, 4), g.dtype), g], 1)
    if m1 + mr > img.shape[1]: g = np.concatenate([g, np.zeros((ROW, m1 + mr - img.shape[1], 4), g.dtype)], 1)
    return g


def tone(img, silver):
    """another colour of the lettering (gold, the whiter number sheet) turned to the menus' silver: its brightness,
    matched in mean and spread to the silver's on the opaque pixels, times the silver's slight blue"""
    m = img[..., 3] > 200
    if not m.any(): return img
    lum = img[..., :3].astype(float) @ [0.3, 0.59, 0.11]
    l_in = lum[m]; l_ref = silver.mean(1)
    v = (lum - l_in.mean()) / max(l_in.std(), 1e-6) * l_ref.std() + l_ref.mean()
    rgb = (v[..., None] * (silver.mean(0) / silver.mean())).clip(0, 255)
    return np.concatenate([rgb, img[..., 3:].astype(float)], 2).astype(np.uint8)


def scale(g, f):
    h, w = g.shape[:2]
    return np.asarray(Image.fromarray(g).resize((max(1, round(w * f[0])), max(1, round(h * f[1]))), Image.LANCZOS))


def place(g, top):
    """a glyph picture into a 40 px row with its metal top at row `top`"""
    rows = np.nonzero((metal(g) > METAL).any(1))[0]
    out = np.zeros((ROW, g.shape[1], 4), np.uint8)
    dy = top - rows[0]
    src0, dst0 = max(0, -dy), max(0, dy)
    n = min(g.shape[0] - src0, ROW - dst0)
    out[dst0:dst0 + n] = g[src0:src0 + n]
    return out


def metal_box(g):
    m = metal(g) > METAL
    r = np.nonzero(m.any(1))[0]; c = np.nonzero(m.any(0))[0]
    return int(r[0]), int(r[-1]) + 1, int(c[0]), int(c[-1]) + 1


def make_j(u):
    """J from a capital (or small-cap) U: mirrored, the thick stem and the half of the bowl that curls off it; the
    cut end of the bowl fades out"""
    m = u[:, ::-1].copy()
    r0, r1, c0, c1 = metal_box(m)
    mid = (c0 + c1) // 2 - 1
    out = m[:, mid - 2:].copy()
    a = out[..., 3].astype(float)
    for x in range(6):                                       # fade the cut end over 6 columns
        a[:, x] *= x / 6.0
    # above the bowl, nothing of the other stem may remain left of the thick stem
    out[..., 3] = a.astype(np.uint8)
    return out


def make_z(n, height):
    """Z from an N turned a quarter clockwise: its thin stems become the thin bars and its thick diagonal runs
    from top right to bottom left, as a Z's does"""
    r0, r1, c0, c1 = metal_box(n)
    core = n[max(0, r0 - 3):r1 + 3, max(0, c0 - 3):c1 + 3]
    rot = np.rot90(core, -1).copy()                          # clockwise
    f = height / (metal_box(rot)[1] - metal_box(rot)[0])
    rot = scale(rot, (f * 0.9, f))
    return rot


def make_w(v):
    """W: two V's run together, the second over the first's right arm"""
    r0, r1, c0, c1 = metal_box(v)
    core = v[:, max(0, c0 - 3):c1 + 3]
    w = core.shape[1]; step = int(round((c1 - c0) * 0.62))
    out = np.zeros((ROW, step + w, 4), np.uint8)
    for x0 in (0, step):
        seg = out[:, x0:x0 + w].astype(float); src = core.astype(float)
        a_s = src[..., 3:] / 255; a_d = seg[..., 3:] / 255
        a_o = a_s + a_d * (1 - a_s)
        rgb = (src[..., :3] * a_s + seg[..., :3] * a_d * (1 - a_s)) / np.maximum(a_o, 1e-6)
        out[:, x0:x0 + w] = np.concatenate([rgb, a_o * 255], 2).clip(0, 255).astype(np.uint8)
    return out


def build(root):
    sheets = Sheets(root)
    words = cut_words(sheets)
    picked = pick(words)
    glyphs = {}
    # side room of word letters: cut to metal on each side
    ml, mr, gaps = [], [], []
    for ch, (w, a, b) in picked.items():
        g = w['ds'][:, a:b]
        m0, m1 = metal_cols(g)
        ml.append(m0); mr.append(g.shape[1] - m1)
    margins = (int(np.median(ml)), int(np.median(mr)))
    for ch, (w, a, b) in picked.items():
        if not ch.isalpha() and ch not in WORD_PUNCT: continue
        glyphs[ch] = w['ds'][:, a:b].copy()
    # the space: metal to metal across a word space, less the side room
    for w in words:
        t = w['text']
        for k, ch in enumerate(t):
            if ch != ' ': continue
            left = w['ds'][:, w['cuts'][k - 1]:w['cuts'][k]]; right = w['ds'][:, w['cuts'][k + 1]:w['cuts'][k + 2]]
            l_end = w['cuts'][k - 1] + metal_cols(left)[1]; r_start = w['cuts'][k + 1] + metal_cols(right)[0]
            gaps.append(r_start - l_end)
    space = int(np.median(gaps)) - margins[0] - margins[1]
    silver = np.concatenate([g[g[..., 3] > 200][:, :3] for g in glyphs.values() if (g[..., 3] > 200).any()]).astype(float)
    # digits and the x sign: PC settings' gold, each cell on the common baseline, toned silver
    for ch, f in GOLD.items():
        cell = sheets.word('set', f)
        glyphs[ch] = from_cell(deslant(tone(cell, silver)), margins)
    # : ; , % and the middle dot: the number sheet's cells, 32 px with the baseline at 27
    suji, frames = sheets.get('suji')
    for i, ch in enumerate(SUJI):
        if ch not in SUJI_TAKE: continue
        x, y, w, h = frames[i]
        cell = np.zeros((ROW, w, 4), np.uint8)
        cell[BASELINE - 27:BASELINE - 27 + h] = suji[y:y + h, x:x + w][:min(h, ROW - (BASELINE - 27))]
        g = deslant(tone(cell, silver))
        if ch == '%':                                # the number sheet's digits are taller: % to the digits' height
            d0, d1 = metal_box(glyphs['0'])[:2]; p0, p1 = metal_box(g)[:2]
            f = (d1 - d0) / (p1 - p0)
            g = place(scale(g, (f, f)), d0)
        glyphs[ch] = from_cell(g, margins)
    # made up
    cap_top = BASELINE - 24; small_top = BASELINE - 18
    glyphs['J'] = from_cell(place(make_j(glyphs['U']), cap_top), margins)
    glyphs['j'] = from_cell(place(make_j(glyphs['u']), small_top), margins)
    glyphs['Z'] = from_cell(place(make_z(glyphs['N'], 25), cap_top), margins)
    glyphs['z'] = from_cell(place(make_z(glyphs['n'], 19), small_top), margins)
    glyphs['W'] = from_cell(make_w(from_cell(glyphs['V'], (0, 0))), margins)
    return glyphs, space, margins, picked


def save(glyphs, space, margins, picked, out_dir):
    order = sorted(glyphs)
    width = 1024; x = y = 0; pos = {}
    for ch in order:
        w = glyphs[ch].shape[1]
        if x + w > width: x = 0; y += ROW
        pos[ch] = (x, y, w); x += w + 2
    sheet = np.zeros((y + ROW, width, 4), np.uint8)
    for ch, (x, y, w) in pos.items():
        sheet[y:y + ROW, x:x + w] = glyphs[ch]
    Image.fromarray(sheet).save(os.path.join(out_dir, 'glyphs.png'))
    src = {ch: '%s %d %r' % (w['sheet'], w['frame'], w['text']) for ch, (w, a, b) in picked.items()}
    meta = dict(row=ROW, slant=SLANT, slant_base=BASE, baseline=BASELINE, space=space, side=margins,
                glyphs={ch: list(p) for ch, p in pos.items()}, sources=src)
    json.dump(meta, open(os.path.join(out_dir, 'glyphs.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return sheet


if __name__ == '__main__':
    glyphs, space, margins, picked = build(sys.argv[1])
    sheet = save(glyphs, space, margins, picked, HERE)
    print('%d glyphs, space %d, side room %s' % (len(glyphs), space, margins))
    if len(sys.argv) > 2:
        pv = Image.new('RGBA', (sheet.shape[1], sheet.shape[0]), (40, 30, 40, 255))
        pv.alpha_composite(Image.fromarray(sheet))
        pv.resize((pv.width * 2, pv.height * 2), Image.NEAREST).save(sys.argv[2])
