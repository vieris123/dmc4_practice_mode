// practice_mode.cpp: DMC4's cut practice mode, revived as a dmc4_hook plugin (plan: Vibed\PracticeMode\README.md).
//
// Step 1: the practice room. Room 950 = aRoom705 (Bloody Palace floors 1-19: an open arena; its enemy waves come from
// the Bloody Palace mission's script, not the room's, so outside mission 50 it's empty) with its per-frame script
// replaced by an empty one (the vanilla script is the floor's exit portal), so no doors and no exits.
// Step 2: the practice settings (training.cpp), applied while in the room, released when it's left; set from the pause
// menu's Practice row (practice_menu.cpp, in the Map row's place) or the plugin's panel.
// Entering: the panel's Enter button, from a room or from the Mission Menu (dmc4_hook's mission_menu path: the menu
// starts its difficulty's mission, which loads this room), and the Mission Menu's Practice row (in My History's place).
#include "dmc4_plugin.h"
#include "training.hpp"
#include "practice_menu.hpp"
#include "props.hpp"
#include "imgui.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>

namespace {

constexpr int kRoom = 950;
constexpr const char* kBase = "aRoom705";
constexpr int kStage = 950;      // the user's modded Bloody Palace 1-19 stage, copied as its own (BP keeps st705)

const dmc4_api* api;      // valid as long as the game runs
dmc4_plugin* self;        // this plugin, for every api call

struct RoomFields {       // the plugin's memory in every practice room instance (zeroed by the hook)
    uint32_t frames;
};

// read on the game thread, shown in the panel
bool want_enter = false;  // the panel's Enter button, acted on in on_frame
int room_now = -1;
int practice_frames = -1; // frames in the practice room, -1 = not in it
bool room_registered = false;
bool want_apply = false;  // the panel changed a setting
int want_spawn = 0, want_clear = 0;
int last_cleared = -1;

// settings kept in dmc4_hook.cfg as plugin.practice_mode.<key>
void save_settings() {
    const training::Settings& s = training::settings;
    char v[16];
    const struct { const char* key; int value; } items[] = {{"player_hp", s.player_hp}, {"player_dt", s.player_dt},
        {"enemy", s.enemy}, {"count", s.count}, {"respawn", s.respawn}, {"behaviour", s.behaviour}, {"enemy_hp", s.enemy_hp},
        {"difficulty", s.difficulty}, {"prop", props::selected}};
    for (const auto& i : items) { snprintf(v, sizeof v, "%d", i.value); api->config_set(self, i.key, v); }
}

int load(const char* key, int fallback, int lo, int hi) {
    const char* v = api->config_get(self, key);
    if (!v) return fallback;
    const int n = atoi(v);
    return n < lo || n > hi ? fallback : n;
}

void load_settings() {
    training::Settings& s = training::settings;
    s.player_hp = load("player_hp", 0, 0, training::HP_COUNT - 1);
    s.player_dt = load("player_dt", 0, 0, training::DT_COUNT - 1);
    s.enemy = load("enemy", 0, 0, api->game->enemy_type_count() - 1);
    s.count = load("count", 1, 1, 10);
    s.respawn = load("respawn", 0, 0, 1) != 0;
    s.behaviour = load("behaviour", 0, 0, training::BEH_COUNT - 1);
    s.enemy_hp = load("enemy_hp", 0, 0, training::EHP_COUNT - 1);
    s.difficulty = load("difficulty", 0, 0, training::DIFF_COUNT - 1);
    props::selected = load("prop", 0, 0, props::count() - 1);
}

void log(int level, const char* text) { api->log(self, level, text); }

void room_init(const dmc4_room_call* call) {
    api->rooms->base(call);   // builds the room: stage, collision, the player
    log(DMC4_LOG_INFO, "practice room ready");
}

void room_move(const dmc4_room_call* call) {
    api->rooms->base(call);
    ++static_cast<RoomFields*>(call->fields)->frames;
}

void room_final(const dmc4_room_call* call) {
    char line[96];
    snprintf(line, sizeof line, "left the practice room after %u frames", static_cast<RoomFields*>(call->fields)->frames);
    log(DMC4_LOG_INFO, line);
    api->rooms->base(call);   // saves the player, frees the room's units
}

// the Mission Menu's Practice row (in My History's place): start the menu's difficulty into the practice room
void enter_from_menu(void*) {
    if (!api->rooms->enter(kRoom)) log(DMC4_LOG_WARN, "couldn't start the practice room from the Mission Menu");
}

void on_menu_change() {   // the pause menu's Practice submenu (game thread)
    save_settings();
    want_apply = true;
}

void on_frame(void*) {
    practice_menu::frame();
    void* room = api->rooms->current();
    room_now = api->rooms->room_number(room);
    auto* f = static_cast<RoomFields*>(api->rooms->fields(room));   // NULL unless it's a registered class's room
    practice_frames = f && room_now == kRoom ? static_cast<int>(f->frames) : -1;
    const bool in_room = practice_frames >= 0 && !api->game->is_loading();
    if (in_room && (!training::active() || want_apply)) training::apply();
    if (!in_room && training::active()) training::release();
    want_apply = false;
    if (in_room) {
        for (; want_spawn > 0; --want_spawn) training::spawn();
        if (want_clear) last_cleared = training::clear();
        training::frame(true);
    }
    props::frame(practice_frames >= 0);   // not in_room: loading enemies mustn't release the props
    want_spawn = 0;
    want_clear = 0;
    if (want_enter) {
        want_enter = false;
        if (!api->rooms->enter(kRoom)) log(DMC4_LOG_WARN, "can't enter the practice room now (only from a room or the Mission Menu)");
    }
}

void on_panel(void*) {
    ImGui::SetCurrentContext(static_cast<ImGuiContext*>(api->imgui_context()));
    if (!room_registered) {
        ImGui::TextDisabled("The practice room wasn't registered (see the log).");
        return;
    }
    if (ImGui::Button("Enter the practice room")) want_enter = true;
    ImGui::SameLine();
    if (practice_frames >= 0) ImGui::Text("in it, %d frames", practice_frames);
    else ImGui::TextDisabled("room %d now", room_now);

    // the practice settings (the pause menu's Practice submenu will show the same ones)
    training::Settings& s = training::settings;
    bool changed = false;
    ImGui::SeparatorText("Player");
    changed |= ImGui::Combo("HP", &s.player_hp, training::kPlayerHp, training::HP_COUNT);
    changed |= ImGui::Combo("DT", &s.player_dt, training::kPlayerDt, training::DT_COUNT);
    ImGui::SeparatorText("Enemies");
    if (ImGui::BeginCombo("Enemy", api->game->enemy_type_name(s.enemy))) {
        for (int i = 0; i < api->game->enemy_type_count(); ++i)
            if (ImGui::Selectable(api->game->enemy_type_name(i), i == s.enemy)) { s.enemy = i; changed = true; }
        ImGui::EndCombo();
    }
    changed |= ImGui::SliderInt("Count", &s.count, 1, 10);
    changed |= ImGui::Checkbox("Respawn", &s.respawn);
    changed |= ImGui::Combo("Behaviour", &s.behaviour, training::kBehaviour, training::BEH_COUNT);
    changed |= ImGui::Combo("Enemy HP", &s.enemy_hp, training::kEnemyHp, training::EHP_COUNT);
    changed |= ImGui::Combo("Difficulty", &s.difficulty, training::kDifficulty, training::DIFF_COUNT);
    if (practice_frames >= 0) {
        if (ImGui::Button("Spawn")) ++want_spawn;
        ImGui::SameLine();
        if (ImGui::Button("Clear All")) want_clear = 1;
        if (last_cleared >= 0) { ImGui::SameLine(); ImGui::TextDisabled("%d cleared", last_cleared); }
    } else {
        ImGui::TextDisabled("They apply in the practice room only.");
    }
    if (changed) {
        want_apply = true;
        save_settings();
    }
}

} // namespace

DMC4_PLUGIN_ABI_EXPORT()

DMC4_PLUGIN_EXPORT int dmc4_plugin_init(const dmc4_api* a, dmc4_plugin* s, dmc4_plugin_info* info) {
    api = a;
    self = s;
    info->name = "Practice Mode";
    info->version = "0.5";
    info->author = "dmc4_hook";
    info->description = "DMC4's cut practice mode: a practice arena (room 950) with player / enemy settings and enemy spawning.";
    if (api->version < 5) {
        log(DMC4_LOG_ERROR, "needs plugin API version 5 (mods, patches, enemy spawning): update dmc4_hook");
        return 1;
    }

    if (std::strcmp(api->imgui_version, IMGUI_VERSION) != 0) {
        log(DMC4_LOG_ERROR, "built with another ImGui version than the hook's: no panel");
    } else {
        void *alloc_fn, *free_fn, *user_data;
        api->imgui_allocators(&alloc_fn, &free_fn, &user_data);
        ImGui::SetAllocatorFunctions(reinterpret_cast<ImGuiMemAllocFunc>(alloc_fn),
                                     reinterpret_cast<ImGuiMemFreeFunc>(free_fn), user_data);
        api->on_panel(self, on_panel, nullptr);
    }
    training::init(api, self);
    props::init(api, self);
    load_settings();
    api->on_frame(self, on_frame, nullptr);

    dmc4_room_class room = {};   // registered here, in init, or not at all
    room.size = sizeof room;
    room.room = kRoom;
    room.base = kBase;
    room.stage = kStage;         // its own stage files (package nativePC\scr\st950, tools\build_stage.py)
    room.fields_size = sizeof(RoomFields);
    room.init = room_init;
    room.move = room_move;
    room.final = room_final;
    room.after_script = "END";   // no exit portal
    room_registered = api->rooms->register_class(self, &room) != 0;   // logs why when refused
    if (room_registered && !practice_menu::install(api, self, kRoom, on_menu_change))
        log(DMC4_LOG_WARN, "no Practice row in the pause menu (see the hook's log)");
    if (room_registered) {
        dmc4_mission_row row = {};
        row.size = sizeof row;
        row.label = "Practice";
        row.description = "Practice in an open arena: spawn enemies,\nset your HP and DT and theirs.";
        row.decide = enter_from_menu;
        row.label_image = 37 + 1;            // PRACTICE: the cut practice row's own label on the Mission Menu's sheet
        row.label_image_selected = 24 + 1;   // and its silver one
        if (!api->menus->mission_row(self, &row)) log(DMC4_LOG_WARN, "no Practice row in the Mission Menu (see the hook's log)");
    }
    return 0;
}
