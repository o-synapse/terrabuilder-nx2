#!/usr/bin/env python3
import sys
from pathlib import Path

copy = Path(sys.argv[1])


def edit(rel: str, old: str, new: str, count: int = 1) -> None:
    path = copy / rel
    text = path.read_text()
    if text.count(old) != count:
        raise SystemExit(f"apply_diagnostics: {rel}: expected text {count} times, found {text.count(old)}:\n{old}")
    path.write_text(text.replace(old, new))


NX = "native/shared/nx_input.c"

edit(NX,
     "#endif\n\n#if defined(MONO_NX_PHASE_TIMING)\n\n/* These APIs run on the game/video thread",
     "#endif\n"
     "\n"
     "static void nx_log_window_event(const SDL_Event *event)\n"
     "{\n"
     "    static const char *const names[] = {\n"
     "        \"NONE\", \"SHOWN\", \"HIDDEN\", \"EXPOSED\", \"MOVED\", \"RESIZED\", \"SIZE_CHANGED\",\n"
     "        \"MINIMIZED\", \"MAXIMIZED\", \"RESTORED\", \"ENTER\", \"LEAVE\", \"FOCUS_GAINED\",\n"
     "        \"FOCUS_LOST\", \"CLOSE\", \"TAKE_FOCUS\", \"HIT_TEST\",\n"
     "    };\n"
     "    if (event->type == SDL_WINDOWEVENT) {\n"
     "        unsigned id = event->window.event;\n"
     "        if (id == SDL_WINDOWEVENT_EXPOSED || id == SDL_WINDOWEVENT_MOVED ||\n"
     "            id == SDL_WINDOWEVENT_ENTER || id == SDL_WINDOWEVENT_LEAVE)\n"
     "            return;\n"
     "        io_debugf(\"NX_WINDOW %s (%d, %d) at %llu ms\",\n"
     "            id < sizeof names / sizeof names[0] ? names[id] : \"?\",\n"
     "            (int)event->window.data1, (int)event->window.data2,\n"
     "            (unsigned long long)SDL_GetTicks64());\n"
     "    } else if (event->type >= SDL_APP_TERMINATING && event->type <= SDL_APP_DIDENTERFOREGROUND) {\n"
     "        static const char *const app[] = { \"TERMINATING\", \"LOWMEMORY\", \"WILLENTERBACKGROUND\",\n"
     "            \"DIDENTERBACKGROUND\", \"WILLENTERFOREGROUND\", \"DIDENTERFOREGROUND\" };\n"
     "        io_debugf(\"NX_APP %s at %llu ms\", app[event->type - SDL_APP_TERMINATING],\n"
     "            (unsigned long long)SDL_GetTicks64());\n"
     "    }\n"
     "}\n"
     "\n"
     "#if defined(MONO_NX_PHASE_TIMING)\n\n/* These APIs run on the game/video thread")
edit(NX,
     "    return result ? result : swkbd_after_drain(event);\n",
     "    if (result && event)\n"
     "        nx_log_window_event(event);\n"
     "    return result ? result : swkbd_after_drain(event);\n",
     count=2)

edit("terrabuilder_pkg/cli.py",
     '    defines = ["MONO_NX_PROFILER=1"] if profile == "profiler" else []\n',
     '    defines = (["MONO_NX_PROFILER=1"] if profile == "profiler" else\n'
     '               ["MONO_NX_GC_STATS=1"] if profile == "debug" else [])\n')
print("diagnostics applied")
