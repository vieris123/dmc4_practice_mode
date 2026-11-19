#pragma once

#include "dmc4_plugin.h"

// The Practice row of the pause menu (in the practice room, in the Map row's place) and its list menu: player HP / DT,
// the enemy to spawn and how many, Spawn, Clear All, Respawn, enemy behaviour and HP (api->menus, plugin API v5).
namespace practice_menu {
// on_change: a setting changed (save it, apply it); in the practice room only
bool install(const dmc4_api* api, dmc4_plugin* self, int room, void (*on_change)());
void frame();   // game thread, every frame: the menu opens on its first page
}
