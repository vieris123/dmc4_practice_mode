#pragma once

#include "dmc4_plugin.h"

// The practice settings (the pause menu's Practice submenu, plan Vibed\PracticeMode\README.md): player HP / DT, enemy
// HP / behaviour, the enemy to spawn. They work through the hook's own mods, held with api->mods (the user's values come
// back when the practice room is left and are what the config saves), and the plugin's own patches (Don't Attack).
namespace training {

enum PlayerHp { HP_NORMAL, HP_INFINITE, HP_INVINCIBLE, HP_COUNT };
enum PlayerDt { DT_NORMAL, DT_INFINITE, DT_COUNT };
enum EnemyHp { EHP_NORMAL, EHP_INFINITE, EHP_ONE_HIT, EHP_COUNT };
enum Behaviour { BEH_NORMAL, BEH_STAND_STILL, BEH_NO_ATTACK, BEH_COUNT };
// the game's difficulty while in the room: DIFF_MISSION = the one the mission was started on, else the game's
// difficulty + 1 (sMediator::mGameDifficulty 0 Human ... 3 Dante Must Die; 4 Legendary Dark Knight is Son of Sparda
// with more enemies, which the room's own spawning makes moot)
enum Difficulty { DIFF_MISSION, DIFF_HUMAN, DIFF_DEVIL_HUNTER, DIFF_SON_OF_SPARDA, DIFF_DMD, DIFF_COUNT };

struct Settings {
    int player_hp = HP_NORMAL;
    int player_dt = DT_NORMAL;
    int enemy = 0;          // api->game->enemy_type_name index
    int count = 1;          // 1-10 per Spawn
    bool respawn = false;   // the same group again when every enemy is gone
    int behaviour = BEH_NORMAL;
    int enemy_hp = EHP_NORMAL;
    int difficulty = DIFF_MISSION;
};

extern Settings settings;
extern const char* const kPlayerHp[HP_COUNT];
extern const char* const kPlayerDt[DT_COUNT];
extern const char* const kEnemyHp[EHP_COUNT];
extern const char* const kBehaviour[BEH_COUNT];
extern const char* const kDifficulty[DIFF_COUNT];

void init(const dmc4_api* api, dmc4_plugin* self);
void apply();           // the settings into the game (in the practice room); game thread
void release();         // everything back as the user had it (leaving the room); game thread
bool active();          // apply() holds things now
void spawn();           // `count` of `enemy` near the player; game thread
int clear();            // every enemy removed; how many
void frame(bool in_room);   // respawn; game thread

} // namespace training
