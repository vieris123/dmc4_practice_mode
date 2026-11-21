"""build_stage.py: builds the practice stage (stage 950) from the user's modded Bloody Palace 1-19 stage (st705).

The stage is the vanilla room arc's contents (rom\\room\\st705.arc, extracted with arctool) with the user's loose files
over them (nativePC\\scr\\st705: collision with a bigger room, event hits with a longer range, the water / sky .sdl and
models). Stage 950 gets its own copy so Bloody Palace keeps st705 to itself:

- every file of the arc, then the loose ones on top (tools and notes left out: .exe .bat .xml .txt .rar);
- "st705" -> "st950" and "room705" -> "room950" in the paths and inside the files (same length, so no layout moves):
  the game builds the stage's fixed paths from the stage number (scr\\st950\\etc\\st950 rRoomDefault / rEventHit /
  rPlacement, st950-a-00 collision, sdl\\st950 scheduler, cam\\st950, sound\\...\\st950, language\\...\\st950msg), and the
  files name each other by path (the .sdl's resources, the models' textures). Textures (.tex) and sound banks (.spc)
  hold no paths and are copied as they are;
- files outside st705 the arc carried (scr\\st000 / st700 textures, effects, system) keep their paths: without the
  room arc nothing else would load them in room 950.

- the .sdl files are written again through dmc4xml (the user's dmc4_xml, or Albam's vendored copy): the same tracks and
  keys in the standard layout Albam exports, so Albam's game link can edit them live (it patches only files laid out as
  its own export; the user's converter lays them out differently).

usage: build_stage.py <arc extract> <loose st705 folder> <out nativePC folder>
"""
import os, shutil, sys

for _p in (r"E:\DMC mod stuffs\dmc4_xml", r"E:\DMC mod stuffs\blender_addon\addons\albam\albam_vendor"):
    if os.path.isdir(os.path.join(_p, "dmc4xml")):
        sys.path.insert(0, _p)
        break
from dmc4xml import sdl as sdl_codec

SKIP = {".exe", ".bat", ".xml", ".txt", ".rar"}
RAW = {".tex", ".spc"}
SWAPS = [(b"st705", b"st950"), (b"room705", b"room950")]
# Left out (2026-11-21; nothing in the stage names them, checked by path across every file):
# - xcr\...: arc entries renamed scr -> xcr back when an arc's file had to be hidden for a loose one to load (before
#   HDD File Priority); no file names an xcr path, and the st950 ones' loose copies are under scr\st950\stage.
# - leftovers of the loose st705 folder: an edited sky model and a model no .sdl places (with its texture), a cube map
#   copy the models don't use (they name scr\st000\stage's), filter schedulers st950.sdl doesn't list.
# - what the loose st705.sdl no longer runs (its scheduler list dropped the vanilla -m00 and -f00; the unit still named
#   st950-f00 runs st305-f00): the Bloody Palace floor (-m00: st950-m00.mod, st700-m30-haniwa.mod and their iwa /
#   mannaka / tile textures, the st000 cube map) and the stock filter (-f00: kakusan, sashi, GhostMask). Of the st700
#   files only st700-t-cubesui_BM stays (the water surface, st950-m12-suimen.mod).
DROP_DIRS = ("xcr\\", "scr\\st000\\")
DROP = {r"scr\st950\stage\st950-m60-sora-edit.mod", r"scr\st950\stage\st950-spidertwerk.mod",
        r"scr\st950\stage\st700-t-spidertwerk.tex", r"scr\st950\stage\st000-t-cubetest1_cm.tex",
        r"scr\st950\sdl\filter.sdl", r"scr\st950\sdl\st209-f00.sdl",
        r"scr\st950\sdl\st950-m00.sdl", r"scr\st950\stage\st950-m00.mod", r"scr\st700\stage\st700-m30-haniwa.mod",
        r"scr\st950\sdl\st950-f00.sdl", r"scr\st950\stage\st950-t-kakusan_bm.tex",
        r"scr\st950\stage\st950-t-sashi_bm.tex", r"system\filter\ghostmask.tex"}
DROP |= {r"%s\st700-t-%s_%s.tex" % (d, t, m) for d in (r"scr\st950\stage", r"scr\st700\stage")
         for t in ("iwa", "mannaka", "tile") for m in ("bm", "mm", "nm")}


def renamed(rel):
    for a, b in SWAPS:
        rel = rel.replace(a.decode(), b.decode())
    return rel


def dropped(out_rel):
    return out_rel.startswith(DROP_DIRS) or out_rel in DROP


def collect(arc, loose):
    files = {}   # output rel path (lower case) -> (source, source rel)
    for root, _, names in os.walk(arc):
        for n in names:
            if os.path.splitext(n)[1].lower() in SKIP: continue
            src = os.path.join(root, n)
            rel = os.path.relpath(src, arc)
            files[renamed(rel).lower()] = (src, rel)
    for root, _, names in os.walk(loose):
        for n in names:
            if os.path.splitext(n)[1].lower() in SKIP: continue
            src = os.path.join(root, n)
            rel = os.path.join("scr", "st705", os.path.relpath(src, loose))
            files[renamed(rel).lower()] = (src, rel)   # the loose file wins
    return {k: v for k, v in files.items() if not dropped(k)}


def main(arc, loose, out):
    files = collect(arc, loose)
    total = swapped = 0
    for _, (src, rel) in sorted(files.items()):
        dst = os.path.join(out, renamed(rel))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.splitext(src)[1].lower() in RAW:
            shutil.copyfile(src, dst)
        else:
            data = open(src, "rb").read()
            n = 0
            for a, b in SWAPS:
                n += data.count(a)
                data = data.replace(a, b)
            if dst.lower().endswith(".sdl"):
                data = sdl_codec.write(sdl_codec.read(data))
            open(dst, "wb").write(data)
            if n:
                swapped += 1
                print("  %-55s %d name(s)" % (renamed(rel), n))
        total += 1
    print("%d files, %d with names swapped -> %s" % (total, swapped, out))


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    main(*sys.argv[1:])
