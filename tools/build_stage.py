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


def renamed(rel):
    for a, b in SWAPS:
        rel = rel.replace(a.decode(), b.decode())
    return rel


def collect(arc, loose):
    files = {}   # output rel path -> (source, source rel)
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
    return files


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
