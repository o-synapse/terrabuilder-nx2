#!/usr/bin/env python3
import sys
from pathlib import Path

copy = Path(sys.argv[1])


def edit(rel: str, old: str, new: str) -> None:
    path = copy / rel
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"apply_chat_support: {rel}: expected text found {text.count(old)} times:\n{old}")
    path.write_text(text.replace(old, new))


NX = "native/shared/nx_input.c"

edit("scripts/launcher/build_launcher.py",
     '    "-DU_DISABLE_RENAMING=1",\n',
     '    "-DU_DISABLE_RENAMING=1",\n    "-DMONO_NX_SWKBD=1",\n')

edit(NX,
     "    uint8_t plus_minus; /* bit 0 = Plus held, bit 1 = Minus held, any mapping */\n",
     "    uint8_t plus_minus; /* bit 0 = Plus held, bit 1 = Minus held, any mapping */\n"
     "    uint8_t sticks;\n")
edit(NX,
     "    bool fps_combo;\n} NxPadSlot;",
     "    bool fps_combo;\n"
     "    bool chat_combo;\n} NxPadSlot;")
edit(NX,
     "static bool fps_combo_down;\n",
     "static bool fps_combo_down;\n"
     "static bool chat_combo_down;\n"
     "static bool chat_open_request;\n")
edit(NX,
     "    sample.plus_minus = ((held & HidNpadButton_Plus) ? 1u : 0u) |\n"
     "        ((held & HidNpadButton_Minus) ? 2u : 0u);\n",
     "    sample.plus_minus = ((held & HidNpadButton_Plus) ? 1u : 0u) |\n"
     "        ((held & HidNpadButton_Minus) ? 2u : 0u);\n"
     "    sample.sticks = ((held & HidNpadButton_StickL) ? 1u : 0u) |\n"
     "        ((held & HidNpadButton_StickR) ? 2u : 0u);\n")

edit(NX,
     "        bool combo = false;\n        mutexLock(&input_lock);",
     "        bool combo = false;\n        bool chat = false;\n        mutexLock(&input_lock);")
edit(NX,
     "                slot->latch.presented &= ~((UINT32_C(1) << 10) | (UINT32_C(1) << 11));\n"
     "                combo = true;\n"
     "            }\n",
     "                slot->latch.presented &= ~((UINT32_C(1) << 10) | (UINT32_C(1) << 11));\n"
     "                combo = true;\n"
     "            }\n"
     "            uint8_t sticks = slot->sample.connected ? slot->sample.sticks : 0;\n"
     "            if (sticks == 3u && slot->sample.supported)\n"
     "                slot->chat_combo = true;\n"
     "            else if (sticks == 0)\n"
     "                slot->chat_combo = false;\n"
     "            if (slot->chat_combo) {\n"
     "                slot->latch.presented &= ~((UINT32_C(1) << 4) | (UINT32_C(1) << 5));\n"
     "                chat = true;\n"
     "            }\n")
edit(NX,
     "        if (combo && !fps_combo_down)\n"
     "            toggle_fps_display();\n"
     "        fps_combo_down = combo;\n",
     "        if (combo && !fps_combo_down)\n"
     "            toggle_fps_display();\n"
     "        fps_combo_down = combo;\n"
     "        if (chat && !chat_combo_down) {\n"
     "            chat_open_request = true;\n"
     "            io_debugf(\"NX_INPUT L3+R3: open chat\");\n"
     "        }\n"
     "        chat_combo_down = chat;\n")

edit(NX,
     "    MonoClassField *current_state;\n    size_t length;",
     "    MonoClassField *current_state;\n"
     "    MonoClassField *drawing_chat;\n"
     "    bool for_chat;\n"
     "    bool send_after;\n"
     "    size_t length;")
edit(NX,
     '    MonoImage *image = mono_image_loaded("tModLoader");\n'
     '    MonoClass *input = image ?',
     '    MonoImage *image = mono_image_loaded("tModLoader");\n'
     '    if (!image)\n'
     '        image = mono_image_loaded("Terraria");\n'
     '    MonoClass *input = image ?')
edit(NX,
     '        swkbd.main_vtable = mono_class_vtable(mono_get_root_domain(), main_class);\n    }',
     '        swkbd.main_vtable = mono_class_vtable(mono_get_root_domain(), main_class);\n'
     '        swkbd.drawing_chat = mono_class_get_field_from_name(main_class, "drawingPlayerChat");\n    }')
edit(NX,
     "        io_debugf(\"NX_SWKBD disabled: tModLoader's PlayerInput/Main/UserInterface fields not found\");",
     "        io_debugf(\"NX_SWKBD disabled: Terraria's PlayerInput/Main/UserInterface fields not found\");")

edit(NX,
     "static void swkbd_show(void)\n",
     "#define NX_KEY_HOLD_DRAINS 3\n"
     "static struct {\n"
     "    int phase;\n"
     "    unsigned wait;\n"
     "} nx_key;\n"
     "\n"
     "static void nx_key_enter(void)\n"
     "{\n"
     "    if (nx_key.phase == 0)\n"
     "        nx_key.phase = 1;\n"
     "}\n"
     "\n"
     "static void nx_key_fill(SDL_Event *event, bool down)\n"
     "{\n"
     "    SDL_zerop(event);\n"
     "    event->key.type = down ? SDL_KEYDOWN : SDL_KEYUP;\n"
     "    event->key.timestamp = SDL_GetTicks();\n"
     "    SDL_Window *window = SDL_GetKeyboardFocus();\n"
     "    event->key.windowID = window ? SDL_GetWindowID(window) : 0;\n"
     "    event->key.state = down ? SDL_PRESSED : SDL_RELEASED;\n"
     "    event->key.keysym.scancode = SDL_SCANCODE_RETURN;\n"
     "    event->key.keysym.sym = SDLK_RETURN;\n"
     "}\n"
     "\n"
     "static int nx_key_step(SDL_Event *event)\n"
     "{\n"
     "    switch (nx_key.phase) {\n"
     "    case 1:\n"
     "        nx_key_fill(event, true);\n"
     "        nx_key.phase = 2;\n"
     "        nx_key.wait = NX_KEY_HOLD_DRAINS;\n"
     "        return 1;\n"
     "    case 2:\n"
     "        if (--nx_key.wait == 0)\n"
     "            nx_key.phase = 3;\n"
     "        return 0;\n"
     "    case 3:\n"
     "        nx_key_fill(event, false);\n"
     "        nx_key.phase = 0;\n"
     "        return 1;\n"
     "    }\n"
     "    return 0;\n"
     "}\n"
     "\n"
     "static void swkbd_show(void)\n")
edit(NX,
     "    swkbd.delivered = end;\n"
     "    swkbd.stall_drains = 0;\n"
     "    if (swkbd.delivered == swkbd.length)\n"
     "        swkbd.length = swkbd.delivered = 0;\n"
     "    return 1;\n",
     "    swkbd.delivered = end;\n"
     "    swkbd.stall_drains = 0;\n"
     "    if (swkbd.delivered == swkbd.length) {\n"
     "        swkbd.length = swkbd.delivered = 0;\n"
     "        if (swkbd.send_after) {\n"
     "            swkbd.send_after = false;\n"
     "            nx_key_enter();\n"
     "        }\n"
     "    }\n"
     "    return 1;\n")
edit(NX,
     "    swkbd.length = R_SUCCEEDED(rc) ? strnlen(swkbd.text, sizeof swkbd.text - 1) : 0;\n"
     "    swkbd.delivered = 0;\n"
     "    swkbd.stall_drains = 0;\n",
     "    swkbd.length = R_SUCCEEDED(rc) ? strnlen(swkbd.text, sizeof swkbd.text - 1) : 0;\n"
     "    swkbd.delivered = 0;\n"
     "    swkbd.stall_drains = 0;\n"
     "    if (swkbd.for_chat) {\n"
     "        if (swkbd.length)\n"
     "            swkbd.send_after = true;\n"
     "        else\n"
     "            nx_key_enter();\n"
     "    }\n")
edit(NX,
     "    if (!swkbd_resolve())\n"
     "        return 0;\n"
     "\n"
     "    MonoBoolean writing = 0;\n"
     "    mono_field_static_get_value(swkbd.input_vtable, swkbd.writing_text, &writing);\n",
     "    if (!swkbd_resolve())\n"
     "        return 0;\n"
     "\n"
     "    if (nx_key.phase)\n"
     "        return nx_key_step(event);\n"
     "\n"
     "    MonoBoolean writing = 0;\n"
     "    mono_field_static_get_value(swkbd.input_vtable, swkbd.writing_text, &writing);\n"
     "    if (chat_open_request) {\n"
     "        chat_open_request = false;\n"
     "        if (!writing && !swkbd.length) {\n"
     "            nx_key_enter();\n"
     "            return nx_key_step(event);\n"
     "        }\n"
     "    }\n")
edit(NX,
     "    swkbd_show();\n"
     "    return swkbd.length ? swkbd_deliver(event) : 0;\n",
     "    MonoBoolean chat_open = 0;\n"
     "    if (swkbd.drawing_chat)\n"
     "        mono_field_static_get_value(swkbd.main_vtable, swkbd.drawing_chat, &chat_open);\n"
     "    swkbd.for_chat = chat_open;\n"
     "    swkbd.send_after = false;\n"
     "    swkbd_show();\n"
     "    if (swkbd.length)\n"
     "        return swkbd_deliver(event);\n"
     "    return nx_key.phase ? nx_key_step(event) : 0;\n")
print("controller chat support applied")
