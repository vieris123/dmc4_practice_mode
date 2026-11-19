#include "practice_menu.hpp"
#include "training.hpp"
#include <cstdio>

namespace practice_menu {
namespace {

const dmc4_api* api;
void (*changed)() = nullptr;

enum Row { PLAYER_HP, PLAYER_DT, ENEMY, COUNT, SPAWN, CLEAR, RESPAWN, BEHAVIOUR, ENEMY_HP, ROWS };

int cycle(int value, int step, int count) { return ((value + step) % count + count) % count; }

int row_count(void*) { return ROWS; }

void row_text(void*, int row, char* label, uint32_t label_size, char* value, uint32_t value_size) {
    const training::Settings& s = training::settings;
    const char* l = "";
    char v[64] = "";
    switch (row) {
    case PLAYER_HP: l = "Player HP"; snprintf(v, sizeof v, "%s", training::kPlayerHp[s.player_hp]); break;
    case PLAYER_DT: l = "Player DT"; snprintf(v, sizeof v, "%s", training::kPlayerDt[s.player_dt]); break;
    case ENEMY: {
        l = "Enemy";
        const char* name = api->game->enemy_type_name(s.enemy);
        snprintf(v, sizeof v, "%s", name ? name : "?");
        break;
    }
    case COUNT: l = "Count"; snprintf(v, sizeof v, "%d", s.count); break;
    case SPAWN: l = "Spawn"; break;
    case CLEAR: l = "Clear All"; break;
    case RESPAWN: l = "Respawn"; snprintf(v, sizeof v, "%s", s.respawn ? "On" : "Off"); break;
    case BEHAVIOUR: l = "Enemy Behaviour"; snprintf(v, sizeof v, "%s", training::kBehaviour[s.behaviour]); break;
    case ENEMY_HP: l = "Enemy HP"; snprintf(v, sizeof v, "%s", training::kEnemyHp[s.enemy_hp]); break;
    default: break;
    }
    snprintf(label, label_size, "%s", l);
    snprintf(value, value_size, "%s", v);
}

void change(void*, int row, int step) {
    training::Settings& s = training::settings;
    switch (row) {
    case PLAYER_HP: s.player_hp = cycle(s.player_hp, step, training::HP_COUNT); break;
    case PLAYER_DT: s.player_dt = cycle(s.player_dt, step, training::DT_COUNT); break;
    case ENEMY: s.enemy = cycle(s.enemy, step, api->game->enemy_type_count()); break;
    case COUNT: s.count = cycle(s.count - 1, step, 10) + 1; break;
    case RESPAWN: s.respawn = !s.respawn; break;
    case BEHAVIOUR: s.behaviour = cycle(s.behaviour, step, training::BEH_COUNT); break;
    case ENEMY_HP: s.enemy_hp = cycle(s.enemy_hp, step, training::EHP_COUNT); break;
    default: return;
    }
    if (changed) changed();
}

void decide(void*, int row) {
    if (row == SPAWN) training::spawn();
    else if (row == CLEAR) training::clear();
}

} // namespace

bool install(const dmc4_api* a, dmc4_plugin* self, int room, void (*on_change)()) {
    api = a;
    changed = on_change;
    dmc4_pause_row r = {};
    r.size = sizeof r;
    r.room = room;
    r.label = "Practice";
    r.description = "Player and enemy settings, enemy spawning.";
    r.menu.title = "Practice";
    r.menu.row_count = row_count;
    r.menu.row_text = row_text;
    r.menu.change = change;
    r.menu.decide = decide;
    // the cut practice mode's own art on the pause sheet (main01.anm): PRACTICE out of PRACTICE END (frame 28, its first
    // 157 pixels; nothing else shows that frame) and the PRACTICE OPTION title (frame 21)
    r.label_image = 28 + 1;
    r.label_image_width = 157;
    r.title_image = 21 + 1;
    return api->menus->pause_row(self, &r) != 0;
}

} // namespace practice_menu
