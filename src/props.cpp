#include "props.hpp"
#include <cmath>
#include <cstdio>
#include <vector>

namespace props {
namespace {

const dmc4_api* api;
dmc4_plugin* self;

// A prop: a unit of a stock room (its room and class, nth = which of the room's units of that class), put `ahead` cm
// in front of the player and `up` cm above their feet, turned to face where the player faces. Tried in room 950
// (2026-11-19): every one below shows and goes with Remove. Left out: uStageSetCatapult (reads st200's Em025 unit:
// crash), uStageSetLaser / Seal / GodHand (nothing shows until their room's events start them), uStageSetSwitch /
// Butou (room flags).
struct Prop {
    const char* label;
    const char* room;
    const char* what;
    int nth;
    float ahead, up;
};
const Prop kProps[] = {
    {"Snatch Point", "st008", "uStageSetSnatch", 0, 500.0f, 400.0f},   // Nero's Snatch pulls him to it
    {"Orb Crystal", "st300", "uStageSetOrbRock", 0, 400.0f, 0.0f},      // breaks into red orbs
    {"Hourglass", "st405", "uStageSetTimeSlow", 0, 300.0f, 0.0f},       // hit it: enemies slow down
    {"Statue", "st209", "uStageSetBreak", 34, 400.0f, 0.0f},            // breakables (uStageSetBreak, by mType):
    {"Horse Statue", "st209", "uStageSetBreak", 51, 450.0f, 0.0f},      //   st209 33 / 36 / 34, st200 44, st300 62
    {"Candlestand", "st209", "uStageSetBreak", 16, 300.0f, 0.0f},
    {"Bench", "st200", "uStageSetBreak", 45, 350.0f, 0.0f},
    {"Boulder", "st300", "uStageSetBreak", 0, 300.0f, 0.0f},
};
constexpr int kCount = sizeof(kProps) / sizeof(kProps[0]);

int g_ids[kCount];                  // api->units ids, -1 = not in the manifest
bool g_loaded[kCount] = {};
std::vector<int> g_spawns;          // api->units spawn ids, oldest first

void log(int level, const char* text) { api->log(self, level, text); }

} // namespace

int selected = 0;

int count() { return kCount; }
const char* name(int prop) { return prop >= 0 && prop < kCount ? kProps[prop].label : "?"; }

void init(const dmc4_api* a, dmc4_plugin* s) {
    api = a;
    self = s;
    for (int& id : g_ids) id = -2;   // found on first use (the manifest is read on the game thread)
}

void place() {
    if (api->version < 6) { log(DMC4_LOG_WARN, "stage props need plugin API version 6: update dmc4_hook"); return; }
    const Prop& p = kProps[selected];
    int& id = g_ids[selected];
    if (id == -2) id = api->units->find(p.room, p.what, p.nth);
    if (id < 0) {
        char line[128];
        snprintf(line, sizeof line, "%s: no %s in %s", p.label, p.what, p.room);
        log(DMC4_LOG_WARN, line);
        return;
    }
    if (!g_loaded[selected]) {
        if (!api->units->load(self, id)) return;   // logged by the hook
        g_loaded[selected] = true;
    }
    const uintptr_t player = reinterpret_cast<uintptr_t>(api->players->get(0));
    if (!player) return;
    const float* pos = reinterpret_cast<const float*>(player + 0x30);    // uCoord::mPos (cm, Y up)
    const float* q = reinterpret_cast<const float*>(player + 0x40);      // uCoord::mQuat (x y z w)
    // the facing: the player's turn about Y (a model faces +Z)
    const float fz = 1.0f - 2.0f * (q[0] * q[0] + q[1] * q[1]), fx = 2.0f * (q[0] * q[2] + q[3] * q[1]);
    const float yaw = std::atan2(fx, fz);
    const float at[3] = {pos[0] + std::sin(yaw) * p.ahead, pos[1] + p.up, pos[2] + std::cos(yaw) * p.ahead};
    if (const int spawn = api->units->spawn(self, id, at, yaw)) g_spawns.push_back(spawn);
}

void remove_last() {
    if (g_spawns.empty()) return;
    api->units->despawn(self, g_spawns.back());
    g_spawns.pop_back();
}

void remove_all() {
    if (api->version >= 6) api->units->despawn_all(self);
    g_spawns.clear();
}

int placed() {
    int n = 0;
    for (int s : g_spawns) n += api->units->spawned(s, nullptr, 0) != 0 ? 1 : 0;   // pending (-1) counts
    return n;
}

void leave() {
    if (api->version < 6) return;
    remove_all();
    for (int i = 0; i < kCount; ++i)
        if (g_loaded[i]) {
            api->units->release(self, g_ids[i]);
            g_loaded[i] = false;
        }
}

void frame(bool in_room) {
    if (api->version < 6) return;
    if (!in_room) {
        bool any = !g_spawns.empty();
        for (bool l : g_loaded) any |= l;
        if (any) leave();
        return;
    }
    for (size_t i = 0; i < g_spawns.size();)   // broken / gone ones
        if (api->units->spawned(g_spawns[i], nullptr, 0) == 0) g_spawns.erase(g_spawns.begin() + i);
        else ++i;
}

} // namespace props
