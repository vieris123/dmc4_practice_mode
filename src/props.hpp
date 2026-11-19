#pragma once

#include "dmc4_plugin.h"

// Stage props in the practice room: gimmicks and breakables from the stock rooms (Snatch points, orb crystals, ...),
// loaded and spawned through the hook's api->units (UnitPacks' rooms manifest) in front of the player.
namespace props {

int count();                 // props on offer
const char* name(int prop);
extern int selected;         // the one Place puts down

void init(const dmc4_api* api, dmc4_plugin* self);
void place();                // `selected` in front of the player; game thread
void remove_last();
void remove_all();
int placed();                // props standing now
void leave();                // out of the practice room: their files released
void frame(bool in_room);    // game thread

} // namespace props
