#include "stand_still.hpp"
#include <cstring>

namespace stand_still {
namespace {

const dmc4_api* api;
dmc4_plugin* self;
bool g_on = false;
int g_callback = 0;

// Classes that need an action of their own (2026-11-19, tried in room 950): their callers start the answer unchecked
// (-1 crashes Frost), or turn -1 into a move (Cutlass / Gladius: action 0). The numbers are the classes' FOOTWORK
// (SE's EM010_ACTION, EM011_ACTION, EM012_ACTION, EM015_RNO, EM016_RNO; the DX9 action byte +0x14 matches them).
// Everything else holds still with -1: Scarecrows, Mega Scarecrow, Bianco / Alto Angelo (their FOOTWORK shuffles about),
// Mephisto / Faust, Chimera Seed, Basilisk.
// `blocked`: the class's moves and attacks (from the same enums). A recovering enemy's own answer stands unless it is one
// of these (Basilisk got up straight into ATK_SHOOT, 36); then it gets the wait action, or none.
// Not covered (their wandering doesn't come from these decisions; left out, the user's call 2026-11-19): Mephisto / Faust
// drift in their MOVE map, Blitz's FOOTWORK darts about, Gladius circles in BESIEGE.
struct Range {
    int lo, hi;
};
struct Class {
    const char* cls;
    int wait;
    Range blocked[4];
};
const Class kClasses[] = {
    {"uEm005", -1, {{7, 48}, {71, 110}} },           // Bianco Angelo: WALK .. SP_ATK_GENKIDAMA, the EM006 attacks
    {"uEm006", -1, {{7, 48}, {71, 110}} },           // Alto Angelo (EM005_ACTION too)
    {"uEm010", 5, {{6, 9}, {11, 13}, {33, 46}} },     // Frost: WALK .. TURN_QUICK, THREAT .. WARP_APPEAR, ATTACK_*
    {"uEm011", 6, {{7, 19}, {22, 22}, {29, 60}} },    // Assault: WALK .. JUMP_BIG, THREAT_WALK, routes and ATK_*
    {"uEm012", 4, {{8, 14}, {22, 24}, {44, 45}, {50, 63}} },   // Blitz
    {"uEm015", 1, {{2, 13}, {16, 16}} },              // Cutlass: BESIEGE .. SYNC_WARP_JUMP_TACKLE, DIVE
    {"uEm016", 10, {{11, 19}} },                       // Gladius: BESIEGE .. SWORD_PIERCE
    {"uEm017", 6, {{7, 39}, {55, 55}} },              // Basilisk: WALK .. ATK_SHOOT_Z2, ATK_SHOOT_EM_BLOCK
};

const Class* class_of(void* unit);

// GetActionNo callers that use the answer without checking for -1 (all 62 read in IDA, Vibed\RE\think_mgr.md "Idle"):
// return addresses. A class without a wait action of its own keeps the AI's answer there.
const uintptr_t kUnchecked[] = {
    0x54012B, 0x55F00E, 0x56004A,                       // uEm000 setup, two em000-family states
    0x5A56CA,                                           // uEm010 (Frost) getThinkAction -> setThinkAction -> setAction
    0x5B4D74, 0x5B7E04, 0x5B8606, 0x5B8FCD, 0x5B90D5,   // uEm011 (Assault) -> setAction
    0x5D2E08, 0x634114, 0x6DAB86, 0x6DAD53,             // sub_5D2D00 (Blitz), uEm018 SetAction, uEm025 getActionNo
    0x7C890F, 0x6FAB83, 0x704CF3,                       // sub_7C87F0, two wrappers that return it
};

// down, hurt, grabbed, bustered, dying or appearing: the enemy's own answer stands (its get-up, landing, ...)
constexpr uint32_t kBusy = DMC4_AS_DOWN | DMC4_AS_DAMAGE | DMC4_AS_GRAB | DMC4_AS_DEAD | DMC4_AS_APPEAR | DMC4_AS_BUSTER;

const Class* class_of(void* unit) {
    const uintptr_t dti = reinterpret_cast<uintptr_t>(api->game->dti_of(unit));
    const char* name = dti ? *reinterpret_cast<const char* const*>(dti + 4) : nullptr;
    if (!name) return nullptr;
    for (const Class& c : kClasses)
        if (std::strcmp(name, c.cls) == 0) return &c;
    return nullptr;
}

bool blocked(const Class* c, int action) {
    if (!c) return false;
    for (const Range& r : c->blocked)
        if (r.hi > 0 && action >= r.lo && action <= r.hi) return true;
    return false;
}

void on_think(void*, dmc4_think_call* call) {
    if (!g_on || !call->enemy) return;
    const Class* c = class_of(call->enemy);
    if ((api->game->actor_status(call->enemy) & kBusy) && !blocked(c, call->action)) return;   // its own get-up
    const int wait = c ? c->wait : -1;
    if (wait < 0)
        for (uintptr_t a : kUnchecked)
            if (a == call->caller) return;   // -1 isn't safe here and the class has no wait of its own
    call->action = wait;
}


} // namespace

bool available() { return api && api->version >= 7; }

void init(const dmc4_api* a, dmc4_plugin* s) {
    api = a;
    self = s;
    if (available()) g_callback = api->game->on_think(self, on_think, nullptr);
}

void set(bool on) { g_on = on && g_callback != 0; }

} // namespace stand_still
