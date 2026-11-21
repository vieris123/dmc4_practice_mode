#include "practice_menu.hpp"
#include "training.hpp"
#include "props.hpp"
#include <cstdio>

// Three pages, in the cut practice mode's own art where the pause sheet has it (id\pause\main01.anm frames,
// Vibed\RE\pause_menu.md):
//   PRACTICE OPTION   PLAYER SETTING, ENEMY SETTING (title-style images)
//   PLAYER SETTING    H.P.: NORMAL / INFINITY / NO DAMAGE, D.T. GAUGE: NORMAL / INFINITY, EXIT (images): the
//                     cut uPracPlSet's HP / DT gauge types. H.P. is frame 45, which the package's pause sheet adds
//                     (tools\build_pause_labels.py); with the game's own sheet the row shows "H.p." in text
//   ENEMY SETTING     Enemy, Count, Spawn, Clear All, Respawn, Enemy Behaviour, Enemy H.p., Difficulty
//                     (text: no images for them)
// Text rows are set in the pause labels' own lettering (a label font, see install), with the image rows' spacing.
//   (the enemy list)  every spawnable enemy, A on Enemy: a list longer than the window, so it scrolls (the settings
//                     menus' scroll element, drawn by the hook)
//   STAGE PROPS       Prop, Place, Remove Last, Remove All (text): gimmicks from the stock rooms (props.cpp)
// B goes back a page, then closes the menu; the menu opens on PRACTICE OPTION.
namespace practice_menu {
namespace {

const dmc4_api* api;
void (*changed)() = nullptr;

enum Page { TOP, PLAYER, ENEMY, PICK, PROPS };
int g_page = TOP;

// pause sheet frames
constexpr int kPlayerSetting = 19, kEnemySetting = 20, kPracticeOption = 21, kPracticeEnd = 28, kDtGauge = 30,
              kExit = 32, kInfinity = 38, kNoDamage = 39, kNormal = 40, kHpLabel = 45;
const int kHpImages[training::HP_COUNT] = {kNormal, kInfinity, kNoDamage};   // Normal, Infinite, Invincible
const int kDtImages[training::DT_COUNT] = {kNormal, kInfinity};

enum PlayerRow { P_HP, P_DT, P_EXIT, P_ROWS };
enum EnemyRow { ENEMY_TYPE, COUNT, SPAWN, CLEAR, RESPAWN, BEHAVIOUR, ENEMY_HP, DIFFICULTY, E_ROWS };
enum TopRow { T_PLAYER, T_ENEMY, T_PROPS, T_ROWS };
enum PropRow { PROP, PLACE, REMOVE_LAST, REMOVE_ALL, PR_ROWS };

int cycle(int value, int step, int count) { return ((value + step) % count + count) % count; }

int page(void*) { return g_page; }

int title_image(void*) {
    return 1 + (g_page == PLAYER ? kPlayerSetting : g_page == ENEMY || g_page == PICK ? kEnemySetting : kPracticeOption);
}

int row_count(void*) {
    return g_page == TOP ? T_ROWS : g_page == PLAYER ? P_ROWS : g_page == PICK ? api->game->enemy_type_count()
         : g_page == PROPS ? PR_ROWS : E_ROWS;
}

void row_images(void*, int row, int* label, int* value) {
    const training::Settings& s = training::settings;
    if (g_page == TOP) {
        if (row != T_PROPS) *label = 1 + (row == T_PLAYER ? kPlayerSetting : kEnemySetting);   // no art for props: text
    } else if (g_page == PLAYER) {
        if (row == P_HP) { *label = 1 + kHpLabel; *value = 1 + kHpImages[s.player_hp]; }
        if (row == P_DT) { *label = 1 + kDtGauge; *value = 1 + kDtImages[s.player_dt]; }
        if (row == P_EXIT) *label = 1 + kExit;
    }
}

void row_text(void*, int row, char* label, uint32_t label_size, char* value, uint32_t value_size) {
    const training::Settings& s = training::settings;
    const char* l = "";
    char v[64] = "";
    if (g_page == PLAYER && row == P_HP) l = "H.p.";   // shown only without the package's sheet (no frame 45)
    if (g_page == TOP && row == T_PROPS) l = "Stage Props";
    if (g_page == PROPS) {
        switch (row) {
        case PROP: l = "Prop"; snprintf(v, sizeof v, "%s", props::name(props::selected)); break;
        case PLACE: l = "Place"; break;
        case REMOVE_LAST: l = "Remove Last"; break;
        case REMOVE_ALL: l = "Remove All"; snprintf(v, sizeof v, "%d placed", props::placed()); break;
        default: break;
        }
    }
    if (g_page == PICK) {
        const char* name = api->game->enemy_type_name(row);
        l = name ? name : "?";
        if (row == s.enemy) snprintf(v, sizeof v, "%s", "Selected");
    }
    if (g_page == ENEMY) {
        switch (row) {
        case ENEMY_TYPE: {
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
        case ENEMY_HP: l = "Enemy H.p."; snprintf(v, sizeof v, "%s", training::kEnemyHp[s.enemy_hp]); break;
        case DIFFICULTY: l = "Difficulty"; snprintf(v, sizeof v, "%s", training::kDifficulty[s.difficulty]); break;
        default: break;
        }
    }
    snprintf(label, label_size, "%s", l);
    snprintf(value, value_size, "%s", v);
}

void change(void*, int row, int step) {
    training::Settings& s = training::settings;
    if (g_page == PLAYER) {
        if (row == P_HP) s.player_hp = cycle(s.player_hp, step, training::HP_COUNT);
        else if (row == P_DT) s.player_dt = cycle(s.player_dt, step, training::DT_COUNT);
        else return;
    } else if (g_page == PROPS) {
        if (row != PROP) return;
        props::selected = cycle(props::selected, step, props::count());
    } else if (g_page == ENEMY) {
        switch (row) {
        case ENEMY_TYPE: s.enemy = cycle(s.enemy, step, api->game->enemy_type_count()); break;
        case COUNT: s.count = cycle(s.count - 1, step, 10) + 1; break;
        case RESPAWN: s.respawn = !s.respawn; break;
        case BEHAVIOUR: s.behaviour = cycle(s.behaviour, step, training::BEH_COUNT); break;
        case ENEMY_HP: s.enemy_hp = cycle(s.enemy_hp, step, training::EHP_COUNT); break;
        case DIFFICULTY: s.difficulty = cycle(s.difficulty, step, training::DIFF_COUNT); break;
        default: return;
        }
    } else {
        return;
    }
    if (changed) changed();
}

void decide(void*, int row) {
    if (g_page == TOP) g_page = row == T_PLAYER ? PLAYER : row == T_ENEMY ? ENEMY : PROPS;
    else if (g_page == PLAYER && row == P_EXIT) g_page = TOP;
    else if (g_page == ENEMY && row == ENEMY_TYPE) g_page = PICK;
    else if (g_page == PICK) {
        training::settings.enemy = row;
        g_page = ENEMY;
        if (changed) changed();
    }
    else if (g_page == ENEMY && row == SPAWN) training::spawn();
    else if (g_page == ENEMY && row == CLEAR) training::clear();
    else if (g_page == PROPS && (row == PROP || row == PLACE)) props::place();
    else if (g_page == PROPS && row == REMOVE_LAST) props::remove_last();
    else if (g_page == PROPS && row == REMOVE_ALL) props::remove_all();
}

int back(void*) {
    if (g_page == TOP) return 0;   // close the menu
    g_page = g_page == PICK ? ENEMY : TOP;
    return 1;
}

} // namespace

bool install(const dmc4_api* a, dmc4_plugin* self, int room, void (*on_change)()) {
    api = a;
    changed = on_change;
    dmc4_pause_row r = {};
    r.size = sizeof r;
    r.room = room;
    r.label = "Practice";
    r.description = "Player and enemy settings, enemy spawning, stage props.";
    r.menu.title = "Practice";
    r.menu.row_count = row_count;
    r.menu.row_text = row_text;
    r.menu.change = change;
    r.menu.decide = decide;
    r.menu.page = page;
    r.menu.title_image = title_image;
    r.menu.row_images = row_images;
    r.menu.back = back;
    // PRACTICE out of PRACTICE END (frame 28, its first 157 pixels; nothing else shows that frame)
    r.label_image = kPracticeEnd + 1;
    r.label_image_width = 157;
    r.title_image = kPracticeOption + 1;
    // the text rows in the pause labels' lettering: nativePC\practice\label_font.msg / .tex, made by
    // tools\font\make_game_font.py (upper case = capitals, lower case = small caps, as the labels: "Enemy H.p.")
    r.font = "practice\\label_font";
    return api->menus->pause_row(self, &r) != 0;
}

void frame() {
    if (!api->menus->menu_open()) g_page = TOP;   // the menu opens on PRACTICE OPTION
}

} // namespace practice_menu
