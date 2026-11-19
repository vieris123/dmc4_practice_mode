#pragma once

#include "dmc4_plugin.h"

// Stand Still (the Enemy Behaviour setting): enemies stay where they are, but take hits, launches and knockdowns and get
// back up. Every enemy decision goes through the hook's api->game->on_think (plugin API 7): while an enemy is down, hurt,
// grabbed or appearing its own answer stands (so it chooses its own get-up); otherwise it gets its class's wait
// (FOOTWORK) action, or none (-1, it stays in its current state) for classes that hold still that way.
namespace stand_still {

bool available();            // the hook has on_think (API 7)
void init(const dmc4_api* api, dmc4_plugin* self);
void set(bool on);           // game thread

} // namespace stand_still
