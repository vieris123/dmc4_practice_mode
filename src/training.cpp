#include "training.hpp"
#include "stand_still.hpp"
#include <cstring>

namespace training {

Settings settings;
const char* const kPlayerHp[HP_COUNT] = {"Normal", "Infinite", "Invincible"};
const char* const kPlayerDt[DT_COUNT] = {"Normal", "Infinite"};
const char* const kEnemyHp[EHP_COUNT] = {"Normal", "Infinite", "One Hit"};
const char* const kBehaviour[BEH_COUNT] = {"Normal", "Stand Still", "Don't Attack"};
const char* const kDifficulty[DIFF_COUNT] = {"Mission", "Human", "Devil Hunter", "Son of Sparda", "Dante Must Die"};

namespace {

const dmc4_api* api;
dmc4_plugin* self;
bool g_active = false;
int g_respawn_wait = 0;       // frames since the last enemy went, for respawn
bool g_spawned = false;       // a group was spawned (respawn waits for one)

// The hook's mods and their dmc4_hook.cfg keys. Don't Attack is EnemyAI's `enemy_no_attacks` (every attack permit
// refused; EnemyAI owns the permit hooks, Vibed\RE\think_mgr.md "Attack turns"): enemies that ask for a turn never
// attack, ones that don't ask (some bosses) still do.
void hold(const char* mod, const char* key, bool on) { api->mods->hold(self, mod, key, on ? "true" : "false"); }

// Infinite player HP: every player's HP back to its maximum each frame (uPlayer +0x15B4 damage struct: +0x18 HP,
// +0x1C max). The hook's InfPlayerHealth isn't in its mod list any more.
constexpr uintptr_t kHp = 0x15CC, kHpMax = 0x15D0;
void refill_hp() {
    for (int i = 0; i < api->players->count(); ++i)
        if (const uintptr_t p = reinterpret_cast<uintptr_t>(api->players->get(i))) {
            const float max = *reinterpret_cast<const float*>(p + kHpMax);
            if (max > 0.0f) *reinterpret_cast<float*>(p + kHp) = max;
        }
}

// The difficulty: sMediator +0x140 mGameDifficulty (0 Human ... 3 Dante Must Die, 4 Legendary Dark Knight). The game
// reads it when it needs it, not once per mission: every hit's damage both ways (uDamage::calcPlEmCorrect /
// calcEmPlCorrect, 5-entry tables), the enemies' AI checks (uEm019 / uEm022 checkAction, uEnemy::move's DMD rules), so a
// change shows at once.
// The mission's own value is kept while in the room and put back when it's left (Mission keeps an LDK mission's 4).
constexpr uintptr_t kDifficultyOfs = 0x140;
int g_mission_difficulty = -1;   // -1 = not taken over

uint32_t* difficulty_word() {
    const uintptr_t m = reinterpret_cast<uintptr_t>(api->game->object(DMC4_OBJ_MEDIATOR));
    return m ? reinterpret_cast<uint32_t*>(m + kDifficultyOfs) : nullptr;
}

void apply_difficulty(int setting) {
    uint32_t* d = difficulty_word();
    if (!d) return;
    if (g_mission_difficulty < 0) {
        if (setting == DIFF_MISSION) return;   // nothing to change or to put back
        g_mission_difficulty = static_cast<int>(*d);
    }
    *d = setting == DIFF_MISSION ? static_cast<uint32_t>(g_mission_difficulty) : static_cast<uint32_t>(setting - 1);
}

void restore_difficulty() {
    if (g_mission_difficulty < 0) return;
    if (uint32_t* d = difficulty_word()) *d = static_cast<uint32_t>(g_mission_difficulty);
    g_mission_difficulty = -1;
}

// units on the enemy line: cUnit +4 flags (bits 0-2 = mBeFlag: 3 and up = on its way out), +8 the next unit
constexpr int kEnemyLine = 15;

// The enemy line also holds players: the hook's CharSwitcher keeps the other character there (far below the room), so
// clearing and counting skip every uPlayer (its class or a parent class: MtDTI +4 name, +0x10 parent).
bool is_player(uintptr_t unit) {
    for (uintptr_t dti = reinterpret_cast<uintptr_t>(api->game->dti_of(reinterpret_cast<void*>(unit))); dti;
         dti = *reinterpret_cast<uintptr_t*>(dti + 0x10)) {
        const char* name = *reinterpret_cast<const char* const*>(dti + 4);
        if (name && std::strcmp(name, "uPlayer") == 0) return true;
    }
    return false;
}

bool leaving(uintptr_t unit) { return (*reinterpret_cast<uint32_t*>(unit + 4) & 7) >= 3; }

template <typename F> void each_enemy(F&& f) {
    for (uintptr_t u = reinterpret_cast<uintptr_t>(api->game->line_top(kEnemyLine)); u;) {
        const uintptr_t next = *reinterpret_cast<uintptr_t*>(u + 8);
        if (!is_player(u)) f(u);
        u = next;
    }
}

// A unit's own kill (cUnit vtable +0x30): enemies take their lock-on targets out of sLockOnTargetMgr (::del 0x48B280)
// and mark themselves for deletion. Setting the delete flag directly left the targets pointing at freed enemies, and
// cLockOnTarget::sort (0x48BB43) crashed on one a few seconds after a Clear All (2026-11-19).
void kill(uintptr_t unit) {
    using Kill = void(__thiscall*)(void*);
    reinterpret_cast<Kill>((*reinterpret_cast<void***>(unit))[12])(reinterpret_cast<void*>(unit));
}

int enemies() {
    int n = 0;
    each_enemy([&](uintptr_t u) { if (!leaving(u)) ++n; });
    return n;
}

} // namespace

void init(const dmc4_api* a, dmc4_plugin* s) {
    api = a;
    self = s;
    stand_still::init(a, s);
}

void apply() {   // every setting the menu shows is held, "Normal" too: normal gameplay, whatever the user's own switches
    g_active = true;
    const Settings& s = settings;
    hold("HealthSettings", "infinite_health_player", s.player_hp == HP_INVINCIBLE);
    hold("HealthSettings", "no_death", false);   // the user's No Death (All) would keep enemies alive too
    hold("InfDT", "infinite_dt", s.player_dt == DT_INFINITE);
    hold("HealthSettings", "infinite_health_enemy", s.enemy_hp == EHP_INFINITE);
    hold("HealthSettings", "one_hit_kill", s.enemy_hp == EHP_ONE_HIT);
    // Stand Still: the plugin's own decision filter (stand_still.cpp, hook API 7); FreezeEnemies (10 classes frozen
    // outright, falls and hit reactions too) only on an older hook. Its get-ups are the enemies' own decisions, so attacks
    // are refused as with Don't Attack.
    const bool still = s.behaviour == BEH_STAND_STILL;
    stand_still::set(still);
    hold("FreezeEnemies", "freeze_enemies", still && !stand_still::available());
    hold("SpawnedEnemiesAttack", "SpawnedEnemiesAttack", true);   // spawned Scarecrows have no route node: without it they never attack
    hold("EnemyAI", "enemy_no_attacks", s.behaviour == BEH_NO_ATTACK || still);
    apply_difficulty(s.difficulty);
}

void release() {
    if (!g_active) return;
    restore_difficulty();
    stand_still::set(false);
    api->mods->release_all(self);
    g_active = false;
    g_spawned = false;
}

bool active() { return g_active; }

void spawn() {
    const int n = settings.count < 1 ? 1 : settings.count > 10 ? 10 : settings.count;
    int made = 0;
    for (int i = 0; i < n; ++i) made += api->game->spawn_enemy(settings.enemy);
    if (made) { g_spawned = true; g_respawn_wait = 0; }
}

int clear() {
    int n = 0;
    each_enemy([&](uintptr_t u) {
        if (leaving(u)) return;
        kill(u);
        ++n;
    });
    g_spawned = false;   // a clear isn't a kill: no respawn
    return n;
}

void frame(bool in_room) {
    if (in_room && settings.player_hp == HP_INFINITE) refill_hp();
    if (!in_room || !settings.respawn || !g_spawned) return;
    if (enemies() > 0 || api->game->is_loading()) { g_respawn_wait = 0; return; }
    if (++g_respawn_wait >= 90) spawn();   // 1.5 s after the last one went
}

} // namespace training
