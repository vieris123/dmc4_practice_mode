# Practice Mode (dmc4_hook plugin)

DMC4's cut practice mode, revived as a plugin for dmc4_hook (plugin API, `plugin_sdk` in the dmc4_hook repo). Plan and
design: `E:\DMC mod stuffs\Vibed\PracticeMode\README.md`; what survives in the game: `Vibed\RE\practice_mode.md`.

## Build and install

- `build.bat` (Visual Studio 2022, 32-bit) builds `build\practice_mode.dll` against the dmc4_hook checkout in
  `DMC4_HOOK` (default `D:\dmc4_hook`): its `plugin_sdk\include` and `dependencies\imgui` (the plugin must use the
  hook's ImGui version).
- Copy `build\practice_mode.dll` into the game folder's `plugins\`. dmc4_hook's menu lists it under Plugins.

## The package (mod manager)

- `python tools\build_stage.py "E:\DMC mod stuffs\arctool\st705" "<game>\nativePC\scr\st705" package\practice_mode\nativePC`
  builds the practice stage (stage 950) from the modded Bloody Palace 1-19 stage: see the script's notes.
- `package\practice_mode\` = `nativePC\` (the stage) + `plugins\practice_mode.dll` (copy it from `build\`). Copy the
  folder to `E:\modmanager\Games\DMC4\Mods\practice_mode` and install it there. `package/` isn't in git (it's built).

## What it does

- **Practice room 950** = `aRoom705` (Bloody Palace floors 1-19) without its per-frame script (the exit portal), on
  its own stage 950 (the package's files): an open arena with no doors. Enter it from the plugin's panel, in a room
  or from the Mission Menu.
- **Practice row in the pause menu** (in the practice room, in the Map row's place): player HP / DT, the enemy to
  spawn and how many, Spawn, Clear All, Respawn, enemy behaviour (Normal / Stand Still / Don't Attack), enemy HP
  (Normal / Infinite / One Hit). Settings are held while in the room and given back when it's left.

## Next

- The Practice row in the Mission Menu (needs a menu-row call in the plugin API: dmc4_hook side).
- The practice pause menu (`uPausePractice`): Player Setup, Enemy Setup, Options, Skill List, Enemy Select, End
  Practice.
- Enemy spawning and player HP / DT through the plugin API.
