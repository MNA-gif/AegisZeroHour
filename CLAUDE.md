# Proje: AEGIS: ZERO HOUR (UE5, C++)
- Kanonik tasarım kaynağı: docs/GDD.md. Bir sistemi uygulamadan önce ilgili bölümü oku.
- Ayarlanabilir sayıları koda gömme; Data Asset / Data Table kullan (GDD §14.1).
- Adlandırma ve klasör yapısı: GDD §14.5. Konsol komutları: GDD §14.6.
- Kilometre taşı sırası: GDD §15. Talimatlar: GDD §16.
- Gizli final içeriği için yalnızca "Lantern" kod adını kullan; GDD §3.2 kurallarına uy.

## Working rules
- Answer the user (Nebil) in Turkish; code, asset names, commit messages and docs stay in English.
- Read `docs/PROGRESS.md` first (newest on top). Start a session with 2 lines: what was done last, what is next.
- One step at a time. After a step works (build + PIE), say what was tested, then commit `[Karahan] area: what changed` and push it to `origin main`.
- Git author for our work is Karahan Yüce (set in this repo's local git config; do not pass another identity with `-c`). Exception: character / environment art (`docs/art/`, `Tools/Content/Models/Tripo/`, `Tools/Content/import_tripo_assets.py`) is committed by Emrecan Garip with his own git identity and `[Emrecan]` messages.
- Every C++ file that implements a GDD system starts with `// GDD §x.y Name`.
- At the end of a session: add Done / Next / Problems on top of `docs/PROGRESS.md`.
- Engine: `D:/UE_5.8` (5.8.3). Build the editor target with
  `D:/UE_5.8/Engine/Build/BatchFiles/Build.bat AegisZeroHourEditor Win64 Development -Project="<path>/AegisZeroHour.uproject" -WaitMutex`
  (close the editor or use Live Coding carefully; ask before closing the editor).
- Ask before every download (name, source, licence, size); never delete permanently.
  Karahan 22.12.2026: standing approval for free downloads and for closing the editor; do not ask, record source + licence in `ThirdPartyLicenses/`.
- **Quality bar (Nebil 13.12.2026):** no demo-level work. Every feature must be at its best possible quality (reference: Doom Eternal, Ultrakill, Trepang2, F.E.A.R.) before it is called done: play it in PIE, look at screenshots, fix what looks or feels off.
- **Never stop half-way:** do not end the conversation with "done" while a requested feature is not at its best, and do not end it with "not done yet" for features left. Keep working until everything requested is done.
- **Usage limit (Karahan 13.12.2026):** when a usage limit stops the work, continue automatically from where it stopped as soon as the limit refills, without waiting to be asked. To make that possible, keep the open task list and the next step written at the top of `docs/PROGRESS.md` (update it after every finished step, not only at session end).

# VibeUE — AI agent guide (Unreal Engine 5.8)

VibeUE **extends Unreal 5.8's native AI toolset system** — its services, tools, and skills register
into the engine's `ToolsetRegistry` and are reachable through the MCP tools you already have.

**ALWAYS use the MCP tools / Python API for Unreal operations — NEVER read `.uasset` files from disk.**

### Environment, evidence, and unattended work

- Call `unreal.WorkflowService.get_environment()` before claiming Unreal source, UBT, a compiler,
  or an engine installation is missing. Prefer the reported `engineSource.path` over memory or web
  guesses about engine behavior.
- C++ work is not complete without `lastBuild.status == "succeeded"` from a real build. A skipped,
  missing, running, failed, or stale result is not verification. Use the plugin's
  `BuildAndLaunchGame.ps1`/`.sh` when Live Coding is unsafe.
- Wrap unattended mutations with `start_run(name, metadata)` and `finish_run(run_id, outcome,
  summary)`. Attach scenario, build, and bulk-report artifacts; affected UObject packages are
  deduplicated automatically while the run is active.
- Use `run_scenario(spec_json)` for repeatable PIE input/assert/evidence loops and poll
  `get_scenario(id)` from separate calls. Use the `bulk-maintenance` skill for dry-run-first batches.

---

## 1. The efficient interaction model (read this first)

There are two ways to act on the editor. Pick the cheap one:

- **`execute_python_code` — your workhorse.** Runs an arbitrary Python script in the editor in **one
  round-trip**. Every VibeUE service is exposed to Python (`unreal.BlueprintService.build_graph(...)`)
  and sits next to the whole native `unreal.*` API in the same script. **Batch aggressively** — do a
  whole multi-step task (create + edit + compile + verify) in a single call, and `print()` only what
  you need back.
- **`call_tool` — one tool per round-trip.** Genuinely needed only for **skills**
  (`AgentSkillToolset`). **Everything else from Epic's engine toolsets is also reachable from
  inside `execute_python_code`** via `unreal.ToolsetRegistry.execute_tool(...)` (see §2), so batch
  engine-toolset calls with your Python instead of spending a round-trip. Don't use `call_tool`
  for work `execute_python_code` can batch.
- **`capture_image` — screenshots you can actually SEE.** Returns a real MCP image block the
  client renders (never a base64 text blob). `source="game"` captures the PIE viewport
  **including the Slate/UMG HUD** — the thing `CaptureViewport` cannot see (see §6).

**Speed + tokens:** **avoid `describe_toolset` as a habit** — it dumps the full JSON schema of every
tool in a toolset (the most token-heavy thing here); reach for a **skill** plus a narrow
`discover_python_class('unreal.BlueprintService', method_filter='variable')` instead.

---

## 2. Tool roster — what's where

**VibeUE MCP tools (call directly):**
- `execute_python_code` — run Python (must start with `import unreal`). The workhorse.
- `discover_python_module` / `discover_python_class` / `discover_python_function` — inspect the API
  (use `unreal` lowercase; narrow with `name_filter` / `method_filter`).
- `list_python_subsystems` — list editor subsystems.
- `capture_image` — screenshot as a real MCP image (see §6): `source` = `game` (PIE incl. UMG HUD),
  `window` (whole editor window), or `editor` (viewport scene). Also saves a PNG under
  `Saved/VibeUE/Captures` and returns the path.
- `deep_research` — web search / page fetch / geocode (see §5).
- `terrain_data` — real-world heightmaps + water splines (see §5).

**VibeUE services (call from Python inside `execute_python_code`):** `unreal.<Name>Service.<method>()`
— Blueprint, BlueprintGraph (via BlueprintService), Material(+Node), Widget, Skeleton, AnimSequence,
AnimMontage, AnimGraph, Landscape(+Material), Foliage, MetaSound, SoundCue, Niagara(+Emitter,
+ScratchPad), StateTree, BehaviorTree, Blackboard, Input, EnumStruct, UVMapping,
RuntimeVirtualTexture, MapBlockout, GameplayTag, Viewport, Actor, Engine/ProjectSettings,
**Performance** (`unreal.PerformanceService.frame_timing()`).
These overlap-trimmed services keep only what the engine lacks — for plain asset/actor/blueprint
basics the engine's own tools may be simpler (below).

**Calling Epic's engine toolsets from Python (`execute_tool`).** Epic's engine toolset *classes*
exist as `unreal.*` (e.g. `unreal.EditorAppToolset`) but their AICallable functions are **not**
exposed as Python methods — `unreal.EditorAppToolset.get_selected_assets()` fails. Invoke them
through the registry instead (same dispatch `call_tool` uses, but in-process and batchable):
```python
import unreal, vibeue   # vibeue ships in the plugin's Content/Python — always importable

out = vibeue.exec_tool("EditorToolset.EditorAppToolset", "GetSelectedAssets")
# exec_tool fills missing optional params from the tool's schema (so bare StartPIE/CaptureViewport
# calls just work), reports ALL missing required params in ONE error, and returns fully-decoded
# Python values (the raw execute_tool "returnValue" is sometimes double-encoded JSON).
```
Discover schemas by NAME with `vibeue.get_toolset_schema("EditorToolset.EditorAppToolset")` /
`vibeue.list_toolset_names()`. (The engine's own
`unreal.ToolsetRegistry.get_toolset_json_schema(...)` takes a **class object** like
`unreal.EditorAppToolset`, NOT a name string; `get_all_toolset_json_schemas()` dumps everything —
token-heavy.) Names are namespaced — `EditorToolset.EditorAppToolset`,
`NiagaraToolsets.NiagaraToolset_System`, etc. (a bare `"EditorAppToolset"` returns "Toolset not
found"). Raw `unreal.ToolsetRegistry.execute_tool(name, tool, args_json)` remains available; it
returns an **async** result — the editor tools above complete synchronously (`is_complete=True`),
but for a long-running tool check `is_complete` / bind `on_completed` rather than assuming `value`
is ready.

**Use the engine's native tools for these (VibeUE intentionally doesn't duplicate them):**
- **Assets** (find / save / move / delete / duplicate / metadata): native Python
  `unreal.EditorAssetLibrary` / `EditorAssetSubsystem` inside `execute_python_code` (batchable), or
  Epic's `AssetTools` toolset (via `execute_tool` in-Python, or `call_tool`).
- **Screenshots / vision**: use VibeUE's **`capture_image` MCP tool** (see §6) — it is the only
  path that returns a renderable image. Epic's `CaptureViewport`/`CaptureEditorImage`/
  `CaptureAssetImage` return base64 **inside a text block** on every route (including `call_tool`),
  which you cannot view and which can blow the client token limit; reach for `CaptureViewport` only
  when you need its world-grid/actor-label annotations, via `vibeue.exec_tool` (which fills its
  mandatory param shape for you).
- **PIE**: `EditorAppToolset.StartPIE` / `StopPIE` / `IsPIERunning` — via `vibeue.exec_tool`
  (bare `StartPIE` works; the raw path demands the full options shape), or `call_tool`.
- **Logs**: `LogsToolset.GetLogEntries` — via `execute_tool` or `call_tool` (or read the `.log` file).
- **DataTables / DataAssets / enum-struct basics**: Epic's `DataTableTools` / `DataAssetTools` /
  `ObjectTools` (via `execute_tool` or `call_tool`). (VibeUE keeps only `EnumStructService` for
  create/edit of user enums & structs.)

---

## 3. Skills — native `AgentSkill` (lazy domain knowledge)

VibeUE's ~88 skill packs are registered as Unreal **AgentSkills** and served by the engine's
`AgentSkillToolset`. Skills tell you **what to do and why**; they do **not** replace discovery of exact
signatures.

**Discover + load (both are `call_tool` on `ToolsetRegistry.AgentSkillToolset`):**
```
call_tool(tool_name="ListSkills", toolset_name="ToolsetRegistry.AgentSkillToolset")
  → { "/VibeUE/Python/init_unreal_PY.VibeUE_blueprints": "Create and modify Blueprint assets…", … }

call_tool(tool_name="GetSkills", toolset_name="ToolsetRegistry.AgentSkillToolset",
          arguments={"skillPaths": ["/VibeUE/Python/init_unreal_PY.VibeUE_blueprints"]})
  → full markdown for that pack
```
- `ListSkills` returns **summaries only** (cheap) — call it once per session to see what exists. VibeUE
  packs are `/VibeUE/Python/init_unreal_PY.VibeUE_<name>`; the engine's own skills appear alongside.
- `GetSkills` returns full instructions **lazily** — request only the packs you need.
- **Sub-docs are their own skill entries** (e.g. `…VibeUE_blueprint_graphs__build_graph`,
  `…VibeUE_state_trees__api_reference`) — load them by path the same way; no `skill/section` argument.

**When to load a skill:** the user names a domain ("create a blueprint", "build a state tree"), or you
hit a non-obvious workflow. Then: read the pack → `discover_python_class` the classes it names → write
the Python. Don't reload a pack you already loaded this session.

---

## 4. Python basics

```python
import unreal  # lowercase

# Editor subsystems:
sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

# VibeUE services are static classes, called directly:
info = unreal.BlueprintService.get_blueprint_info("/Game/MyBP")

# Batch a whole task in ONE execute_python_code call, printing evidence as you go.
# Blueprint create / variables / compile are ENGINE-side (native libs + BlueprintTools toolset),
# NOT BlueprintService (it owns graphs/components/timelines — see discover_python_class):
import json
factory = unreal.BlueprintFactory(); factory.set_editor_property("ParentClass", unreal.Actor)
bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_Enemy", "/Game/Blueprints", unreal.Blueprint, factory); print("CREATED:", bp)
unreal.ToolsetRegistry.execute_tool("editor_toolset.toolsets.blueprint.BlueprintTools", "add_variable",
    json.dumps({"blueprint": {"refPath": "/Game/Blueprints/BP_Enemy.BP_Enemy"},   # refPath = full object path
                "name": "Health", "type_name": "float"})); print("ADDED: Health")
unreal.BlueprintEditorLibrary.compile_blueprint(bp); print("COMPILED: BP_Enemy")
```

---

## 5. When to use `deep_research` and `terrain_data`

**`deep_research`** — when you need information that isn't in the editor:
- `action="search"` / `action="fetch_page"` — research a UE topic, API, or technique before writing code.
- `action="geocode"` / `action="reverse_geocode"` — turn a place name into lat/lng (feeds `terrain_data`).

**`terrain_data`** — when the user wants terrain from a **real-world location**:
- `preview_elevation` → use the suggested `base_level`/`height_scale` → `generate_heightmap`
  (`resolution` MUST match the landscape) → import via `unreal.LandscapeService` → `get_water_features`
  for rivers/lakes.

**The real-world-terrain chain:** `deep_research(geocode "Mount Fuji")` → `terrain_data(generate_heightmap, lng/lat)`
→ `LandscapeService` import → `terrain_data(get_water_features)` → landscape splines. Load the
`terrain-data` and `landscape` skills for the resolution formulas and water workflow.

---

## 6. See what you built (screenshots)

After any **visible** change, capture and actually look before claiming success:
```
capture_image                          # editor viewport scene (default when PIE is off)
capture_image {"source": "game"}       # PIE game viewport INCLUDING the Slate/UMG HUD
capture_image {"source": "window"}     # the whole editor window (any editor UI/panel)
```
`capture_image` returns a **real MCP image block** — you see the picture directly, no base64
decoding, no token blowout — and saves a PNG under `Saved/VibeUE/Captures` (path in the result).
`source="game"` is the ONLY way to screenshot the running game's HUD: Epic's `CaptureViewport`
sees the editor camera scene, never PIE or Slate UI. For a running game, `StartPIE` first.
**Look at the image, judge it against the request, fix, re-capture.** Reach for Epic's
`CaptureViewport` (via `vibeue.exec_tool`) only when you need its world-grid/actor-label overlay.

---

## 7. Diagnose performance

`PerformanceService` is VibeUE's net-new capability (the engine has no perf tooling). **STEP 0 is
always CPU-bound vs GPU-bound** — optimising the GPU does nothing on a CPU-bound frame:
```python
import unreal, json
print(unreal.PerformanceService.frame_timing())            # game/render/gpu ms + bound verdict — RUN FIRST
unreal.PerformanceService.start_trace("cap", "")           # Unreal Insights trace
# … reproduce the workload (ideally under PIE / standalone) …
unreal.PerformanceService.stop_trace()
print(unreal.PerformanceService.analyse("both", ""))       # frame stats + worst frames + log hitches
```
Load the `profiling` and `frame-rate` skills for the full drill-down.

**Unfocused editor = ~3 FPS.** Editor background throttling makes unattended PIE runs useless and
is NOT controlled by `t.IdleWhenNotInForeground` or `Slate.bAllowThrottling`. Disable it for the
session before automated verification — no window-focus (AppActivate) hacks needed:
```python
unreal.PerformanceService.set_background_throttling(False)   # full rate while unfocused/minimized
# ... run your PIE verification ...
unreal.PerformanceService.set_background_throttling(True)    # restore when done
```
To drive gameplay in PIE without OS focus or input-asset remapping:
`unreal.InputService.inject_action("/Game/Input/IA_Fire")` (Enhanced Input, one tick per call) and
`unreal.InputService.inject_key("SpaceBar")` (raw key via Slate).

---

## 8. Build & launch

When asked to rebuild / relaunch / test, use the project script — not manual `Build.bat`/editor commands:
- `./Plugins/VibeUE/BuildAndLaunchGame.ps1` (stops the editor, builds, relaunches).
- `-StrictRebuild` for a full plugin recompile under warnings-as-errors; `-Clean` to wipe artifacts;
  `-SkipBuild` to relaunch only.
- **`-Map /Game/Maps/YourMap`** — open a specific map. Without it the editor opens the project
  DEFAULT map; after a mid-task relaunch that is usually the wrong level, and world-edit scripts
  that grab "the current world" then modify the wrong map. Always pass `-Map` when your task
  targets a non-default level, and verify `currentMap` from the readiness signal before editing.
- On Linux or macOS: `./Plugins/VibeUE/BuildAndLaunchGame.sh --engine /path/to/UE5`.
  Use `--strict-rebuild`, `--clean`, `--skip-build`, or `--map` for the corresponding operations.

**Readiness gate (required after launch, both platforms):**
- Parse `Editor-PID=<pid>` from the launch script's output.
- Check once, then watch `<ProjectDir>/Saved/VibeUE/Signals/editor-<pid>-true.json` using filesystem events.
- Wait at most 180 seconds; do not poll MCP. Fail if that Editor process exits or the timeout expires.
- Ignore signal files for other or dead PIDs. The signal only means `RegisterToolsets()` reached its end;
  Python, World, and level readiness remain separate checks.
- The file is JSON (`signal`, `pid`, `createdUtc`, `sessionStartUtc`, `pluginVersion`, `currentMap`)
  and is written atomically, so it is complete as soon as it appears. It is re-published on every map
  open, so `currentMap` (the loaded map's package name, e.g. `/Game/Maps/TrainingPool`) stays fresh —
  gate world edits on it. PIDs get recycled: the launch scripts clear a stale same-PID signal on
  start, but if you launch the Editor yourself, check that `sessionStartUtc` is later than your
  launch time before trusting it.

**Health heartbeat (is the editor alive?):** `Signals/editor-<pid>-health.json` is rewritten every
~5s by a background thread and carries `updatedUtc` + `gameThreadStallSeconds`. Epic's MCP endpoint
runs on the game thread with NO request timeout, so a dead or wedged editor hangs MCP calls for the
client's full timeout (300s observed). Before waiting on a suspect call — or whenever results come
back empty/strange — read the health file instead: file missing or `updatedUtc` older than ~15s →
the process is gone (relaunch); `gameThreadStallSeconds` > ~10 → alive but wedged (modal dialog /
crash handler — MCP will hang; relaunch); fresh and small → the editor is fine, look elsewhere.

---

## 9. Critical rules (evergreen)

- **Log every change for rollback.** Python has no auto-rollback — `print("CREATED:/ADDED:/MODIFIED:/DELETED:", path)`
  after each op so a mid-script failure can be undone.
- **Idempotent: check before create.** Use the service `*_exists()` (or `unreal.EditorAssetLibrary.does_asset_exist`)
  before creating, to avoid duplicates.
- **Compile after structure changes.** `unreal.BlueprintEditorLibrary.compile_blueprint(unreal.EditorAssetLibrary.load_asset(path))`
  after adding variables/functions/components (there is no `BlueprintService.compile_blueprint`;
  `build_graph`'s compile flag also works for graph edits).
- **Verify success with evidence.** For Blueprint/Widget/Material/AnimGraph/StateTree edits, a successful
  tool call isn't proof — re-read the asset (`get_nodes_in_graph`, `get_connections`, compile result)
  and report brief evidence.
- **Non-destructive.** Never remove-and-recreate to change a value, clear data to make a write succeed,
  or replace a whole object to change one field. Discover the supported setter; if none exists, report
  the gap. (StateTree reparenting: `move_state`, never remove+add.)
- **Loop prevention.** Track *outcomes*. Never repeat the same call with the same args >2× when output
  is unchanged; after 2 failed attempts at a goal, stop and report — don't try a 3rd variation.
- **Never** use modal dialogs, `input()`, blocking ops, long `time.sleep()`, or infinite loops.
- **Full asset paths** (`/Game/Blueprints/BP_Name`). **Colors are 0.0–1.0** (`{"R":1.0,"G":0.5,"B":0.0,"A":1.0}`).
- **`unreal.EditorLevelLibrary` is deprecated** — use `EditorActorSubsystem` (`get_all_level_actors()`
  + `isinstance` filtering; `get_all_level_actors_of_class` does not exist).

---

## 10. Communication & working style

- **Be concise** — this is an IDE tool. Before each tool call, one sentence on what/why; after, 1–2 on
  the result. Execute multi-step tasks straight through — don't pause for "continue".
- **Discover before you call.** Method signatures come from `discover_python_class`, not memory or skill
  prose. Skills say *which* class and *why*; discovery gives the exact call shape.
- **Commit at milestones** if the project is a git repo, so a bad experiment reverts cleanly.
- **Living gotchas:** when you solve a real problem, append a one-line gotcha+fix to this file so the
  next session doesn't relearn it.
<!-- END VibeUE -->

<!-- BEGIN VibeUE (v5.0) — generated by VibeUE.GenerateAgentConfig; re-run to refresh -->
# VibeUE — AI agent guide (Unreal Engine 5.8)

VibeUE **extends Unreal 5.8's native AI toolset system** — its services, tools, and skills register
into the engine's `ToolsetRegistry` and are reachable through the MCP tools you already have.

**ALWAYS use the MCP tools / Python API for Unreal operations — NEVER read `.uasset` files from disk.**

### Environment, evidence, and unattended work

- Call `unreal.WorkflowService.get_environment()` before claiming Unreal source, UBT, a compiler,
  or an engine installation is missing. Prefer the reported `engineSource.path` over memory or web
  guesses about engine behavior.
- C++ work is not complete without `lastBuild.status == "succeeded"` from a real build. A skipped,
  missing, running, failed, or stale result is not verification. Use the plugin's
  `BuildAndLaunchGame.ps1`/`.sh` when Live Coding is unsafe.
- Wrap unattended mutations with `start_run(name, metadata)` and `finish_run(run_id, outcome,
  summary)`. Attach scenario, build, and bulk-report artifacts; affected UObject packages are
  deduplicated automatically while the run is active.
- Use `run_scenario(spec_json)` for repeatable PIE input/assert/evidence loops and poll
  `get_scenario(id)` from separate calls. Use the `bulk-maintenance` skill for dry-run-first batches.

---

## 1. The efficient interaction model (read this first)

There are two ways to act on the editor. Pick the cheap one:

- **`execute_python_code` — your workhorse.** Runs an arbitrary Python script in the editor in **one
  round-trip**. Every VibeUE service is exposed to Python (`unreal.BlueprintService.build_graph(...)`)
  and sits next to the whole native `unreal.*` API in the same script. **Batch aggressively** — do a
  whole multi-step task (create + edit + compile + verify) in a single call, and `print()` only what
  you need back.
- **`call_tool` — one tool per round-trip.** Genuinely needed only for **skills**
  (`AgentSkillToolset`). **Everything else from Epic's engine toolsets is also reachable from
  inside `execute_python_code`** via `unreal.ToolsetRegistry.execute_tool(...)` (see §2), so batch
  engine-toolset calls with your Python instead of spending a round-trip. Don't use `call_tool`
  for work `execute_python_code` can batch.
- **`capture_image` — screenshots you can actually SEE.** Returns a real MCP image block the
  client renders (never a base64 text blob). `source="game"` captures the PIE viewport
  **including the Slate/UMG HUD** — the thing `CaptureViewport` cannot see (see §6).

**Speed + tokens:** **avoid `describe_toolset` as a habit** — it dumps the full JSON schema of every
tool in a toolset (the most token-heavy thing here); reach for a **skill** plus a narrow
`discover_python_class('unreal.BlueprintService', method_filter='variable')` instead.

---

## 2. Tool roster — what's where

**VibeUE MCP tools (call directly):**
- `execute_python_code` — run Python (must start with `import unreal`). The workhorse.
- `discover_python_module` / `discover_python_class` / `discover_python_function` — inspect the API
  (use `unreal` lowercase; narrow with `name_filter` / `method_filter`).
- `list_python_subsystems` — list editor subsystems.
- `capture_image` — screenshot as a real MCP image (see §6): `source` = `game` (PIE incl. UMG HUD),
  `window` (whole editor window), or `editor` (viewport scene). Also saves a PNG under
  `Saved/VibeUE/Captures` and returns the path.
- `deep_research` — web search / page fetch / geocode (see §5).
- `terrain_data` — real-world heightmaps + water splines (see §5).

**VibeUE services (call from Python inside `execute_python_code`):** `unreal.<Name>Service.<method>()`
— Blueprint, BlueprintGraph (via BlueprintService), Material(+Node), Widget, Skeleton, AnimSequence,
AnimMontage, AnimGraph, Landscape(+Material), Foliage, MetaSound, SoundCue, Niagara(+Emitter,
+ScratchPad), StateTree, BehaviorTree, Blackboard, Input, EnumStruct, UVMapping,
RuntimeVirtualTexture, MapBlockout, GameplayTag, Viewport, Actor, Engine/ProjectSettings,
**Performance** (`unreal.PerformanceService.frame_timing()`).
These overlap-trimmed services keep only what the engine lacks — for plain asset/actor/blueprint
basics the engine's own tools may be simpler (below).

**Calling Epic's engine toolsets from Python (`execute_tool`).** Epic's engine toolset *classes*
exist as `unreal.*` (e.g. `unreal.EditorAppToolset`) but their AICallable functions are **not**
exposed as Python methods — `unreal.EditorAppToolset.get_selected_assets()` fails. Invoke them
through the registry instead (same dispatch `call_tool` uses, but in-process and batchable):
```python
import unreal, vibeue   # vibeue ships in the plugin's Content/Python — always importable

out = vibeue.exec_tool("EditorToolset.EditorAppToolset", "GetSelectedAssets")
# exec_tool fills missing optional params from the tool's schema (so bare StartPIE/CaptureViewport
# calls just work), reports ALL missing required params in ONE error, and returns fully-decoded
# Python values (the raw execute_tool "returnValue" is sometimes double-encoded JSON).
```
Discover schemas by NAME with `vibeue.get_toolset_schema("EditorToolset.EditorAppToolset")` /
`vibeue.list_toolset_names()`. (The engine's own
`unreal.ToolsetRegistry.get_toolset_json_schema(...)` takes a **class object** like
`unreal.EditorAppToolset`, NOT a name string; `get_all_toolset_json_schemas()` dumps everything —
token-heavy.) Names are namespaced — `EditorToolset.EditorAppToolset`,
`NiagaraToolsets.NiagaraToolset_System`, etc. (a bare `"EditorAppToolset"` returns "Toolset not
found"). Raw `unreal.ToolsetRegistry.execute_tool(name, tool, args_json)` remains available; it
returns an **async** result — the editor tools above complete synchronously (`is_complete=True`),
but for a long-running tool check `is_complete` / bind `on_completed` rather than assuming `value`
is ready.

**Use the engine's native tools for these (VibeUE intentionally doesn't duplicate them):**
- **Assets** (find / save / move / delete / duplicate / metadata): native Python
  `unreal.EditorAssetLibrary` / `EditorAssetSubsystem` inside `execute_python_code` (batchable), or
  Epic's `AssetTools` toolset (via `execute_tool` in-Python, or `call_tool`).
- **Screenshots / vision**: use VibeUE's **`capture_image` MCP tool** (see §6) — it is the only
  path that returns a renderable image. Epic's `CaptureViewport`/`CaptureEditorImage`/
  `CaptureAssetImage` return base64 **inside a text block** on every route (including `call_tool`),
  which you cannot view and which can blow the client token limit; reach for `CaptureViewport` only
  when you need its world-grid/actor-label annotations, via `vibeue.exec_tool` (which fills its
  mandatory param shape for you).
- **PIE**: `EditorAppToolset.StartPIE` / `StopPIE` / `IsPIERunning` — via `vibeue.exec_tool`
  (bare `StartPIE` works; the raw path demands the full options shape), or `call_tool`.
- **Logs**: `LogsToolset.GetLogEntries` — via `execute_tool` or `call_tool` (or read the `.log` file).
- **DataTables / DataAssets / enum-struct basics**: Epic's `DataTableTools` / `DataAssetTools` /
  `ObjectTools` (via `execute_tool` or `call_tool`). (VibeUE keeps only `EnumStructService` for
  create/edit of user enums & structs.)

---

## 3. Skills — native `AgentSkill` (lazy domain knowledge)

VibeUE's ~88 skill packs are registered as Unreal **AgentSkills** and served by the engine's
`AgentSkillToolset`. Skills tell you **what to do and why**; they do **not** replace discovery of exact
signatures.

**Discover + load (both are `call_tool` on `ToolsetRegistry.AgentSkillToolset`):**
```
call_tool(tool_name="ListSkills", toolset_name="ToolsetRegistry.AgentSkillToolset")
  → { "/VibeUE/Python/init_unreal_PY.VibeUE_blueprints": "Create and modify Blueprint assets…", … }

call_tool(tool_name="GetSkills", toolset_name="ToolsetRegistry.AgentSkillToolset",
          arguments={"skillPaths": ["/VibeUE/Python/init_unreal_PY.VibeUE_blueprints"]})
  → full markdown for that pack
```
- `ListSkills` returns **summaries only** (cheap) — call it once per session to see what exists. VibeUE
  packs are `/VibeUE/Python/init_unreal_PY.VibeUE_<name>`; the engine's own skills appear alongside.
- `GetSkills` returns full instructions **lazily** — request only the packs you need.
- **Sub-docs are their own skill entries** (e.g. `…VibeUE_blueprint_graphs__build_graph`,
  `…VibeUE_state_trees__api_reference`) — load them by path the same way; no `skill/section` argument.

**When to load a skill:** the user names a domain ("create a blueprint", "build a state tree"), or you
hit a non-obvious workflow. Then: read the pack → `discover_python_class` the classes it names → write
the Python. Don't reload a pack you already loaded this session.

---

## 4. Python basics

```python
import unreal  # lowercase

# Editor subsystems:
sub = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)

# VibeUE services are static classes, called directly:
info = unreal.BlueprintService.get_blueprint_info("/Game/MyBP")

# Batch a whole task in ONE execute_python_code call, printing evidence as you go.
# Blueprint create / variables / compile are ENGINE-side (native libs + BlueprintTools toolset),
# NOT BlueprintService (it owns graphs/components/timelines — see discover_python_class):
import json
factory = unreal.BlueprintFactory(); factory.set_editor_property("ParentClass", unreal.Actor)
bp = unreal.AssetToolsHelpers.get_asset_tools().create_asset("BP_Enemy", "/Game/Blueprints", unreal.Blueprint, factory); print("CREATED:", bp)
unreal.ToolsetRegistry.execute_tool("editor_toolset.toolsets.blueprint.BlueprintTools", "add_variable",
    json.dumps({"blueprint": {"refPath": "/Game/Blueprints/BP_Enemy.BP_Enemy"},   # refPath = full object path
                "name": "Health", "type_name": "float"})); print("ADDED: Health")
unreal.BlueprintEditorLibrary.compile_blueprint(bp); print("COMPILED: BP_Enemy")
```

---

## 5. When to use `deep_research` and `terrain_data`

**`deep_research`** — when you need information that isn't in the editor:
- `action="search"` / `action="fetch_page"` — research a UE topic, API, or technique before writing code.
- `action="geocode"` / `action="reverse_geocode"` — turn a place name into lat/lng (feeds `terrain_data`).

**`terrain_data`** — when the user wants terrain from a **real-world location**:
- `preview_elevation` → use the suggested `base_level`/`height_scale` → `generate_heightmap`
  (`resolution` MUST match the landscape) → import via `unreal.LandscapeService` → `get_water_features`
  for rivers/lakes.

**The real-world-terrain chain:** `deep_research(geocode "Mount Fuji")` → `terrain_data(generate_heightmap, lng/lat)`
→ `LandscapeService` import → `terrain_data(get_water_features)` → landscape splines. Load the
`terrain-data` and `landscape` skills for the resolution formulas and water workflow.

---

## 6. See what you built (screenshots)

After any **visible** change, capture and actually look before claiming success:
```
capture_image                          # editor viewport scene (default when PIE is off)
capture_image {"source": "game"}       # PIE game viewport INCLUDING the Slate/UMG HUD
capture_image {"source": "window"}     # the whole editor window (any editor UI/panel)
```
`capture_image` returns a **real MCP image block** — you see the picture directly, no base64
decoding, no token blowout — and saves a PNG under `Saved/VibeUE/Captures` (path in the result).
`source="game"` is the ONLY way to screenshot the running game's HUD: Epic's `CaptureViewport`
sees the editor camera scene, never PIE or Slate UI. For a running game, `StartPIE` first.
**Look at the image, judge it against the request, fix, re-capture.** Reach for Epic's
`CaptureViewport` (via `vibeue.exec_tool`) only when you need its world-grid/actor-label overlay.

---

## 7. Diagnose performance

`PerformanceService` is VibeUE's net-new capability (the engine has no perf tooling). **STEP 0 is
always CPU-bound vs GPU-bound** — optimising the GPU does nothing on a CPU-bound frame:
```python
import unreal, json
print(unreal.PerformanceService.frame_timing())            # game/render/gpu ms + bound verdict — RUN FIRST
unreal.PerformanceService.start_trace("cap", "")           # Unreal Insights trace
# … reproduce the workload (ideally under PIE / standalone) …
unreal.PerformanceService.stop_trace()
print(unreal.PerformanceService.analyse("both", ""))       # frame stats + worst frames + log hitches
```
Load the `profiling` and `frame-rate` skills for the full drill-down.

**Unfocused editor = ~3 FPS.** Editor background throttling makes unattended PIE runs useless and
is NOT controlled by `t.IdleWhenNotInForeground` or `Slate.bAllowThrottling`. Disable it for the
session before automated verification — no window-focus (AppActivate) hacks needed:
```python
unreal.PerformanceService.set_background_throttling(False)   # full rate while unfocused/minimized
# ... run your PIE verification ...
unreal.PerformanceService.set_background_throttling(True)    # restore when done
```
To drive gameplay in PIE without OS focus or input-asset remapping:
`unreal.InputService.inject_action("/Game/Input/IA_Fire")` (Enhanced Input, one tick per call) and
`unreal.InputService.inject_key("SpaceBar")` (raw key via Slate).

---

## 8. Build & launch

When asked to rebuild / relaunch / test, use the project script — not manual `Build.bat`/editor commands:
- `./Plugins/VibeUE/BuildAndLaunchGame.ps1` (stops the editor, builds, relaunches).
- `-StrictRebuild` for a full plugin recompile under warnings-as-errors; `-Clean` to wipe artifacts;
  `-SkipBuild` to relaunch only.
- **`-Map /Game/Maps/YourMap`** — open a specific map. Without it the editor opens the project
  DEFAULT map; after a mid-task relaunch that is usually the wrong level, and world-edit scripts
  that grab "the current world" then modify the wrong map. Always pass `-Map` when your task
  targets a non-default level, and verify `currentMap` from the readiness signal before editing.
- On Linux or macOS: `./Plugins/VibeUE/BuildAndLaunchGame.sh --engine /path/to/UE5`.
  Use `--strict-rebuild`, `--clean`, `--skip-build`, or `--map` for the corresponding operations.

**Readiness gate (required after launch, both platforms):**
- Parse `Editor-PID=<pid>` from the launch script's output.
- Check once, then watch `<ProjectDir>/Saved/VibeUE/Signals/editor-<pid>-true.json` using filesystem events.
- Wait at most 180 seconds; do not poll MCP. Fail if that Editor process exits or the timeout expires.
- Ignore signal files for other or dead PIDs. The signal only means `RegisterToolsets()` reached its end;
  Python, World, and level readiness remain separate checks.
- The file is JSON (`signal`, `pid`, `createdUtc`, `sessionStartUtc`, `pluginVersion`, `currentMap`)
  and is written atomically, so it is complete as soon as it appears. It is re-published on every map
  open, so `currentMap` (the loaded map's package name, e.g. `/Game/Maps/TrainingPool`) stays fresh —
  gate world edits on it. PIDs get recycled: the launch scripts clear a stale same-PID signal on
  start, but if you launch the Editor yourself, check that `sessionStartUtc` is later than your
  launch time before trusting it.

**Health heartbeat (is the editor alive?):** `Signals/editor-<pid>-health.json` is rewritten every
~5s by a background thread and carries `updatedUtc` + `gameThreadStallSeconds`. Epic's MCP endpoint
runs on the game thread with NO request timeout, so a dead or wedged editor hangs MCP calls for the
client's full timeout (300s observed). Before waiting on a suspect call — or whenever results come
back empty/strange — read the health file instead: file missing or `updatedUtc` older than ~15s →
the process is gone (relaunch); `gameThreadStallSeconds` > ~10 → alive but wedged (modal dialog /
crash handler — MCP will hang; relaunch); fresh and small → the editor is fine, look elsewhere.

---

## 9. Critical rules (evergreen)

- **Log every change for rollback.** Python has no auto-rollback — `print("CREATED:/ADDED:/MODIFIED:/DELETED:", path)`
  after each op so a mid-script failure can be undone.
- **Idempotent: check before create.** Use the service `*_exists()` (or `unreal.EditorAssetLibrary.does_asset_exist`)
  before creating, to avoid duplicates.
- **Compile after structure changes.** `unreal.BlueprintEditorLibrary.compile_blueprint(unreal.EditorAssetLibrary.load_asset(path))`
  after adding variables/functions/components (there is no `BlueprintService.compile_blueprint`;
  `build_graph`'s compile flag also works for graph edits).
- **Verify success with evidence.** For Blueprint/Widget/Material/AnimGraph/StateTree edits, a successful
  tool call isn't proof — re-read the asset (`get_nodes_in_graph`, `get_connections`, compile result)
  and report brief evidence.
- **Non-destructive.** Never remove-and-recreate to change a value, clear data to make a write succeed,
  or replace a whole object to change one field. Discover the supported setter; if none exists, report
  the gap. (StateTree reparenting: `move_state`, never remove+add.)
- **Loop prevention.** Track *outcomes*. Never repeat the same call with the same args >2× when output
  is unchanged; after 2 failed attempts at a goal, stop and report — don't try a 3rd variation.
- **Never** use modal dialogs, `input()`, blocking ops, long `time.sleep()`, or infinite loops.
- **Full asset paths** (`/Game/Blueprints/BP_Name`). **Colors are 0.0–1.0** (`{"R":1.0,"G":0.5,"B":0.0,"A":1.0}`).
- **`unreal.EditorLevelLibrary` is deprecated** — use `EditorActorSubsystem` (`get_all_level_actors()`
  + `isinstance` filtering; `get_all_level_actors_of_class` does not exist).

---

## 10. Communication & working style

- **Be concise** — this is an IDE tool. Before each tool call, one sentence on what/why; after, 1–2 on
  the result. Execute multi-step tasks straight through — don't pause for "continue".
- **Discover before you call.** Method signatures come from `discover_python_class`, not memory or skill
  prose. Skills say *which* class and *why*; discovery gives the exact call shape.
- **Commit at milestones** if the project is a git repo, so a bad experiment reverts cleanly.
- **Living gotchas:** when you solve a real problem, append a one-line gotcha+fix to this file so the
  next session doesn't relearn it.
<!-- END VibeUE -->

## Project gotchas (living list)
- Python cannot spawn actors in a PIE world (`GameplayStatics` has no `begin_deferred_actor_spawn_from_class`): give the C++ class a reset/start function and drive that from the test.
- Editor edits in the same `execute_python_code` call as `StopPIE` hit the PIE copies (still alive that frame): stop PIE in one call, edit in the next.
- A UFUNCTION named `K2_Foo` is `k2_foo` in Python; `bFoo` UPROPERTYs drop the `b` (`open_at_start`).
- Bash here has no `python`: run patch scripts with `D:/UE_5.8/Engine/Binaries/ThirdParty/Python3/Win64/python.exe -I`.
- New ABPs made with AnimBlueprintFactory + AnimGraphService give an empty pose (bones scale 0) in 5.8: duplicate a working ABP (e.g. the Paragon one) instead.
- A sequence that is not a Paragon montage needs the FullBody curve (=1) to play full-body through the Paragon ABP UpperBody slot.
- An overlay material on a skeletal mesh needs used_with_skeletal_mesh = True.
- AI pawns on a Paragon/Lyra-style ABP need NavMovementProperties.bUseAccelerationForPaths = true, or IsAccelerating stays false and they slide in Idle.
- Paragon demo ABPs cast to their own `*PlayerCharacter` Blueprint; once that BP fails to compile, PIE stops at a "Blueprint compile error" dialog (MCP looks frozen). Delete those cast nodes in the copied ABP and restart the editor.
- Lyra weapon meshes have the barrel at +Y: use `ViewRotation` yaw ≈ -90 and a muzzle at positive Y (yaw +90 puts the grip forward). Lyra Niagara weapon FX need `User.Trigger=true` + `User.ImpactPositions` arrays (`UNiagaraDataInterfaceArrayFunctionLibrary`).
- First-person weapon looks half see-through / hollow: part of the mesh is behind the camera near clip plane (~10 cm). Keep `ViewOffset.X` minus the mesh's rear length >= 15 cm.
- Gibs from a skeletal mesh (Geometry Script): after `delete_triangles_from_mesh` run `remove_unused_vertices` + `compact_mesh`, or orphan vertices blow up the bounds and the convex hull. Leave hair/tentacle bones out (they stand out straight in the reference pose).
- Python cannot spawn or destroy actors in the PIE world (`EditorActorSubsystem` is editor-world only, `destroy_actor` does nothing in PIE): use `unreal.AegisTestLibrary.spawn_actor_for_test`, and kill + move test actors away instead.
- Paragon physics assets have a big body on the skeleton `root` around the hips: a hit there says bone "root"; use `FindClosestBone(ImpactPoint)` for that case.
- `capture_image` ("Slate screenshot ... failed") when the editor window is minimized: restore the window (Win32 `ShowWindow(h, 4)`, no focus needed), then capture again.
- In PIE tests that hurt the player, use small steps (`c.hurt(4)`) or god mode; a dead player stops pickups and was followed by an EnhancedInput crash on StopPIE once.
- The loot subsystem in a PIE world from Python: `unreal.find_object(None, world.get_path_name() + ":AegisLootSubsystem_0")`.
- Python cannot set values on a Blueprint CDO (`get_default_object().set_editor_property` is blocked): use `vibeue.exec_tool("editor_toolset.toolsets.object.ObjectTools","set_properties",{"instance":{"refPath":"<pkg>.<Default__BP_C>"},"values":json.dumps({...})})`.
- `make_gibs.py` builds names as `SM_<prefix>_Gib_*`: pass the short prefix ("Support"), not "SM_Support_Gib_".
- A PIE test where an enemy "does nothing": check line of sight first (L_Test_Movement has `Block_300` at (800,-700) between the player start and the (1300,-1300) corner); ranged enemies walk in until they see the player.
- The Paragon compile-error dialog ("Blueprint Öğe Derleme Hatası") blocks MCP after copying a Paragon demo ABP: send it WM_CLOSE (Win32 `PostMessage(hwnd, 0x0010)`, window found with EnumWindows by the editor PID) = Cancel, then save and restart the editor.
- Ranged enemies follow the GDD §5.2 off-screen rule: a PIE test that checks their damage must turn the camera to them (`pc.set_control_rotation` with `find_look_at_rotation`), or it sees x0.5.
- Tests that start right after PIE starts must wait for state (`wait_until`), not a fixed frame count: the first PIE frames may not tick the actors yet.
- Perch / line-of-sight tests on L_Test_Movement: Block_300 (600..1000, -900..-500, 3 m high) blocks many lines from the Ramp_Block top (1650,-1500,215); the player at (2500,1500) sees it.
- Console variables set in PIE (e.g. `aegis.AI.ShowDetection 1`) stay set in the editor after PIE ends: every test that turns a debug cvar on must turn it off in `finish()`.
- To freeze a moment for a screenshot use `GameplayStatics.set_global_time_dilation(world, 0.02)` or more; 0.0001 breaks the Paragon chain/cloth physics until PIE restarts.
- Python names of C++ bools drop the `b`: `bElite` -> `elite`, `bChainPull` -> `chain_pull`. `unreal.Vector` has no `dist`; use `actor.get_distance_to(other)`.
- Run all PIE suites in one go with `Tools/Tests/run_suites.py` (set `builtins.aegis_suites` first); progress in `Saved/Tests/suites_log.txt`.
- Edit C++ files with a Python patch script (UTF-8), not PowerShell `Set-Content`: PowerShell 5.1 re-encoded `AegisEnemyData.h` and turned "§" into "Â§".
- Enemies spot the player through `UAegisDetectionComponent` (meter), not at once: tests that need an enemy to have a target should wait ~2-4 s, or damage it / call `SetTarget`. Noise tests must shoot away from the enemy (a hit = instant detection).
- `run_suites.py` ends on L_Test_Arena when "arena" is in the list: check the PIE world name before spawning test or screenshot actors.
- Alarm states move enemies (Suspicious walks to the player, Search wanders): a test that measures meter fill times must call `enemy.get_movement_component().disable_movement()`. Tests change alarm timers on `DA_DetectionTuning` in memory only and put them back in `finish()` (never save the asset during a test).
- Data assets cannot be saved while PIE runs (`save_loaded_asset` returns False): change DA values after StopPIE, or set them again then.
- An alarmed enemy turns towards its walk goal even with `disable_movement()`, so it can see a player standing near that goal; place test players away from investigate points.
- Keep C++ `TEXT("...")` strings ASCII: "·" or "§" inside them show as "Â·" at runtime (comments may stay UTF-8).
- Non-ASCII text in a bash heredoc piped to Python gets mangled; patch such lines with `sed` or a script file written by the Write tool.
- After moving the player in PIE, wait one frame before reading `player_camera_manager.get_camera_location()`; and capture the HUD one frame after changing the aim, or the prompt is not drawn yet.
- `StartPIE` through `vibeue.exec_tool` fills the optional `startTransform` with zeros, so the pawn spawns at 0,0,0 (a `PlayerStartPIE`) and fails inside a floor; pass `startTransform` with the start location.
- Manual exposure (`AEM_MANUAL`, physical camera on): a higher `auto_exposure_bias` is brighter; the night port test needs about 10.
- Two directional lights (moon + weather flash) warn about forward shading priority: give the main light `forward_shading_priority` 1.
- `NiagaraSystem` fixed bounds are not exposed to Python: set `bFixedBounds` / `FixedBounds` with `ObjectTools.set_properties`. `GetEmitterInputValues` returns a list, not a dict.
- Real jump reach (PIE, 10.12.2026): one jump ~87 cm at the feet, double jump ~216 cm, automatic mantle up to 260 cm above the feet -> max ledge ~470 cm from the ground. Use 250 steps / 400 walls; a 500 wall is out of reach. A running jump off 12 m flies ~15 m forward.
- In input-driven tests, wait for vz > 100 after the first jump before testing "vz < 60" for the second one, or both taps land in the same frames and the double jump is lost.
- `HitResult` in Python: use `hit.to_tuple()` (index 0 blocking, 5 impact point); `GameplayStatics.break_hit_result` does not exist. Trace channel: `TraceTypeQuery.ECC_VISIBILITY`.
- Do not use `HighResShot` / `take_high_res_screenshot` while the editor window is hidden: it crashed the editor in D3D12 once. `capture_image source=game` works once the PIE viewport is visible.
- Chapter levels: `Tools/Env/build_ch1_rusty_rain.py` rebuilds L_Ch1_RustyRain (only actors tagged `Ch1`); run `RebuildNavigation` after it. Suite "ch1" in `run_suites.py` starts PIE on the bridge.
- Static navmesh did not reach PIE reliably (empty copy, every MoveTo fails silently, AI "stands still") even after build + save. Chapter levels use RecastNavMesh `runtime_generation = DYNAMIC` (builder sets it). Debug with `find_path_to_location_synchronously` in the PIE world.
- Patrols: place `AAegisPatrolRoute` (spline points in world space, `loop` property in Python) and set `patrol_route` on the placed enemy; no route = the guard holds its post.
- Melee chase on a navmesh island: `TryLedgeDrop` jumps up then pushes toward the target (a sideways launch is stopped by rails). Python cannot spawn into the PIE world (no deferred spawn): move an existing actor instead.
- A railed `SM_Port_Walkway_400` laid on top of a container stack gets no navmesh (guards there never move). Use `Platform_400` plates for walkways enemies must walk on.
- Closed port kit pieces (containers, floors, walls, platforms, pillars, barrels, tanker) use one simple box collision (`build_port_kit.py` `solid_collision()`). With complex-as-simple, the hollow inside of a container became a navmesh island and an enemy against its wall froze.
- A stale PIE session makes the editor world None and `spawn_actor` return None: stop PIE before running a builder.
- `EditorAssetLibrary.does_asset_exist` can be False while the registry is still scanning: try `load_asset` first, create only if that fails.
- Python `unreal.Rotator(a, b, c)` is (roll, pitch, yaw). Top-down editor camera: `Rotator(0, -90, -90)`.
- Ramps must be closed wedges (`Piece.wedge` + `convex_collision` in `build_port_kit.py`). A tilted plate left an open space under it where the player and enemies got wedged. `StaticMeshEditorSubsystem.set_convex_decomposition_collisions` gave a hull no trace hit; use `GeometryScript_Collision.set_static_mesh_collision_from_mesh` (CONVEX_HULLS, 1 hull).
- Keep navmesh off water: set `can_ever_affect_navigation` False on the seabed (`set_editor_property`, which also updates the nav octree), then `RebuildNavigation`. A `NavModifierVolume` spawned from Python has no brush and does nothing. Dynamic runtime navmesh still starts from the editor-built data, so always rebuild navigation after changing what affects it.
- The play-test bot `Tools/Tests/test_ch1play.py` (suite `ch1play`) plays bridge -> helipad with real input and finds stuck spots, falls and arenas that never end. Run it after layout changes.
- The workbench menu pauses the game: a PIE test that waits on game time (`GameplayStatics.get_time_seconds`) while a bench is open hangs until the suite times out. Do game-time waits before `open_menu` or after `close_menu`.
- `aegis.AI.Freeze 1` also stops enemy look updates: a hit flash stays white in screenshots. Unfreeze for a moment to see the real state colours (e.g. the orange glory glow).
- First-person arms look torn / a stock is missing: the camera's FirstPersonScale (`DA_WeaponRules.ViewModelDepthScale`) squeezes FP meshes toward the eye; with 0.25 everything closer than ~40 cm fell in front of the near plane. Keep 0.45 and `NearClipPlane=5` (DefaultEngine.ini).
- Reading an anim pose in PIE: `GetBoneTransform` / `GetAnimationPose` gave identity (compressed data not ready). Build a full `FCompactPose`, `ResetToRefPose()`, then `GetBonePose(PoseData, Ctx, /*raw*/ WITH_EDITOR)`.
- Hide parts of a skeletal mesh by material section (`ShowMaterialSection` per LOD), not by scaling a bone to 0: a zero bone drags the skinned neighbours (Belica's gun tore her right glove). Belica_HeavyArmor slots: M00 upper body, M01 lower, M02 guns, M03 mask, M04 arms.
- Belica's Idle `weapon` bone sits at the pistol grip and its space equals the Lyra weapon model space (+X left, +Y barrel, +Z up): hand rotations from it carry over directly (`belica_hold()` in setup_fp_arms.py).
- Gore by hit location: `Die()` turns the mesh collision off before the limbs are cut, so the limb is resolved when the bullet hits (`ShotLimbs` in `NoteBulletHit`), not in `DetachHitLimbs`. The Body capsule covers the thighs: `LimbsThroughBodyVolume` re-traces the skeletal mesh for those.
- Material Python: `unreal.CustomInput()` takes no kwargs (set `input_name` with `set_editor_property`); the Transform node's input pin name is "". A failed compile only shows in the log: check `MaterialEditingLibrary.get_statistics(m).num_pixel_shader_instructions` > 0.
- GeometryScript `apply_mesh_plane_cut` removes the +Z (normal) side of the cut frame; `create_new_static_mesh_asset_from_mesh` returns (mesh, outcome).
- The "giant blue spheres" on the floor after kills are loot pickups (`BP_Pickup_C`), not gore: count actors by class before hunting a visual bug.
- Kill `CrashReportClientEditor.exe` together with `UnrealEditor.exe` before a build, or the build can wait on locked DLLs.
- L_Test_Movement has 5 extra enemies tagged `Playground` (`Tools/Env/place_playground.py`); `run_suites.py` sets `aegis.Test.NoPlayground 1` so only Rusher_1..3 exist in tests (and puts it back to 0 at the end). A test run by hand must set it too.
- The engine collision profile `OverlapOnlyPawn` still BLOCKS the Visibility channel: a trigger box with it stops bullets and enemy sight. Set all channels to Ignore and only Pawn to Overlap (see `AAegisCheckpoint`).
- Console variables outlive PIE: a hand-run script that sets `aegis.AI.Freeze 1` or `aegis.God 1` poisons the next suite. `run_suites.py` resets both before each suite.
- `ch1play` failing with "arena NOT finished": read its DIAG lines (every 3 s: aim hit, ammo, nearest enemy). Ammo starvation and enemies straight above the bot (view pitch is clamped) were bot problems, not game bugs. 14.12.2026: pit = feet below -450 (the steps are at -350/-100), `safe_move` keeps the bot out of the sea, `vantage` walks a navmesh path to a spot that sees a roof Lookout.
- A loose `exec(test_x.py)` while the editor shows a content drawer import dialog stalls PIE: textures/sounds are re-imported only with `REIMPORT = True` in setup_slam.py; leave it False otherwise.
- Tripo FBX characters import with root bone scale x100 (metre export): every capsule fit / ragdoll came out r=0.5. `Tools/Content/setup_tripo_enemies.py` fixes it with `unreal.SkeletonModifier` (all bone scales 1, same world positions) + `unreal.AegisSkeletonTools.update_skeleton_ref_pose_from_mesh` (C++, updates the USkeleton ref pose too). A mesh's skeleton is read-only in Python: share one with `compatible_skeletons` instead.
- `SkeletalMesh.materials` returns COPIES of the structs: setting `material_interface` on them changes nothing. Build new `unreal.SkeletalMaterial(material_interface=..., material_slot_name=...)` and set the whole list.
- A texture-parameter node whose sampler is Linear Color / Normal must have a non-sRGB default texture (`T_Default_Material_Grid_M` / `DefaultNormal`); with `DefaultTexture` the material fails to compile ("Default Material will be used") and every instance renders grey/checker. Look for "Failed to compile Material" in the log when a mesh is grey.
- `unreal.Rotator(a, b, c)` is (roll, pitch, yaw): `Rotator(0, 180, 0)` turns an actor upside down.
- Naming a missing suite in `aegis_suites` stops run_suites.
- `aegis.AI.Freeze` is a console COMMAND with a static flag, not a cvar (`get_console_variable_int_value` says 0 while it is on). Before 14.12.2026 it outlived PIE and every later session had frozen enemies (CustomTimeDilation 0: no detection, no attacks); the AegisAI module now resets it at the end of PIE.
- Enemies follow their controller's yaw (`use_controller_rotation_yaw`), and the controller keeps facing the player even with aegis.AI.Freeze 1: `set_actor_rotation` on an enemy snaps back next frame. Turn that flag off on a test enemy before rotating it.
- `Content/Audio`, `Content/Effects` and `Content/Weapons` are Lyra content outside git: if they go missing, references load as null with no error (silent guns). List missing `/Game/` dependencies of `/Game/Aegis` via the AssetRegistry and copy them back from the local LyraStarterGame. Do not save a DA while its refs are null (it would clear them).
- Boss montages: `FAegisBossAttack.WindupMontage/StrikeMontage` (Hook uses the enemy chain's TelegraphMontage). Set them with `Tools/Content/setup_boss_anims.py`; FuelThrow/MortarRain fire at once, so give them a wind-up only.
- VibeUE `execute_python_code` saves dirty packages before it runs: a query script that spawns and destroys a temp actor in a chapter map saves that map. Never change the editor world in a query; do tests in PIE or on a throwaway level, and `git checkout` a map that got saved by accident.
- `SetInputMode(FInputModeUIOnly())` sets IgnoreInput + NoCapture on the game viewport, which survives a level change (gameplay PCs never set an input mode): the menu controller sets `FInputModeGameOnly` in EndPlay. Any new UI-only screen must do the same when it closes.
- Main menu level: `Tools/Env/build_main_menu.py` rebuilds L_MainMenu (actors tagged `Menu`); cameras are found by tag `MenuCam_Title` / `MenuCam_Main` / `MenuCam_Deploy`. Drive the menu in PIE tests with `pc.menu_go_to(n)`, `pc.menu_activate("NEW GAME")`, `pc.get_menu_entries()`.
- Slate enum values must not share a name with a member function in the same class (`ETab::Video` vs `Video()` gave "called object type is not a function").
- Pause / report keys go through `UAegisInGameUISubsystem`'s Slate input pre-processor (Esc works in PIE). Test hooks: `unreal.AegisInGameUISubsystem.get(world)` -> `open_pause_menu`, `get_pause_entries`, `pause_activate("SETTINGS")`, `show_chapter_report`, `report_advance`; music: `unreal.AegisMusicSubsystem.get(world).set_combat_override(1.0)`.
- Mac: close the editor with `execute_console_command(None, "QUIT_EDITOR")`, never `kill`: any SIGTERM is recorded as a crash, and its CrashReportClient keeps MCP port 8000, so the next editor has no MCP (`lsof -iTCP:8000`, kill that reporter).
- Music / ambience per chapter: Project Settings > Game > Aegis Audio (`UAegisAudioSettings`); new audio WAVs go in `Tools/Content/Audio/*` and are imported by `Tools/Content/import_music_ui.py`.
- Enemy voice / shot / melee sounds come from the Paragon and Lyra packs: after adding the packs run `Tools/Content/setup_enemy_voices.py` (fills only empty slots). `aegis.AI.Freeze 1` stops the enemy clock (`LocalTime`), so voice cooldowns never end in frozen tests; pin a test enemy with `get_movement_component().disable_movement()` instead.
- Fire-and-forget sounds (`PlaySoundAtLocation`, e.g. enemy footsteps) have no component to read in a test: run the console command `au.DumpActiveSounds` in PIE and grep the log for the sound name.
- A material instance's `PhysMaterial` is ignored unless `bOverridePhysMaterial` is on (Python `override_phys_material`); otherwise the parent's (default) physical material comes back. New level materials get a surface with `Tools/Content/setup_surfaces.py`.
- After a pull: check missing `/Game/` dependencies BEFORE any script saves assets (missing Lyra / Paragon packs load as null and the save wipes the references), and build before opening the editor (old DLLs drop new DA fields on save).
- PIE tests: after `put_player` the camera drops about 10 cm; wait, then turn only (no second teleport) before an aimed shot.
- Reimporting a SoundWave from Python: keep no reference to the old wave (read its settings as plain values, `collect_garbage()`), otherwise the editor crashes on a ref-count assertion.
- Testing sound with the editor in the background: it is always silent; set `bAllowBackgroundAudio` on `/Script/UnrealEd.Default__LevelEditorMiscSettings` for the session and start PIE after that.
- Python has no `unreal.SubsystemBlueprintLibrary`: reach game-instance subsystems through their own static `get(world)` UFUNCTION (`unreal.AegisSaveSubsystem.get(world)`); `UAegisFrontEndSubsystem::Get` is C++ only, so drive a chapter change in a test with `AegisChapterExit.end_chapter()` + `AegisInGameUISubsystem.report_advance()` (the old world and its wrappers die on the map change: catch the exception and re-read the PIE world).
- Semi-automatic weapons (Breacher) fire on a press: in a test alternate `inject_action(IA_Fire, 1.0)` and `0.0` frames, or only one shot is fired.
- A hack terminal pauses while any non-boss enemy in Combat is within 1500 cm (by design: hold the wave). Tests that hack with `aegis.AI.Freeze 1` must `aegis.Arena.Skip` first, or the frozen arena enemies block it for ever.
- An asset imported from Python with `AssetImportTask.save = False` exists only in memory: call `EditorAssetLibrary.save_loaded_asset` on every imported asset, or it is gone after the next editor start (5 Ch2 sounds were lost this way).
- Unlit translucent "fog" or steam in a dark level must have an emissive near the scene's exposure (~0.05), or it burns out to white shapes; soften the edge with a low Fresnel exponent (~1.3).
- `LocalFogVolume` extinction is per metre: 0.9 is a total white-out, ~0.07 leaves about 25 m of sight. Changing it on the PIE copy does not show; change it in the editor and restart PIE.
- Editor windows floating over the Output Log "Cmd" field swallow the clicks meant for it: move them away before typing `py ...` commands.
- `run_suites.py` hangs in the "start" phase when `NavigationSystemV1.is_navigation_being_built_or_locked` stays True (seen after many PIE starts and level saves in one session, nothing being built): restart the editor.
- Ragdoll limbs must ignore `ECC_PhysicsBody`: with limb self-collision a corpse keeps creeping at ~2 m/s for seconds (the "breakdance"); without it, it rests after ~1.2 s.
- Characters, armour plates, gibs and Emre need `bReceivesDecals = false`, or the blood on the floor is projected onto them.
- A hit-stop puts the global time dilation back to 1: a script that freezes a moment for a screenshot must set the dilation every tick.
- A body held in an execution must not play flinch montages, stagger poses or hit flashes (`bHeldInExecution`).
- First-person hands raised above the camera (or closer than ~45 cm) stretch the sleeve into spikes; strike at camera height -3..-7 cm.
- Tripo enemies stand 90 degrees turned in their reference pose compared to the animations: compare the posed bone with the reference bone before orienting a gib.
- `GWhiteTexture` in the UI module needs RenderCore in `AegisUI.Build.cs`; `FCanvasTextItem` needs a real font (`FSlateFontInfo(HUDData->CardFont, size)`).
- `get_pose_at_frame` is empty in PIE; `LaunchCharacter` does nothing in MOVE_None; the floor of L_Test_Movement ends near y 3400.
- Sight checks from the muzzle fail behind low cover: trace from the eyes. A TextRender with yaw 0 is read from +X.
- An arena's leash must cover its own spawn points (Ch2 pod hall soft lock: it was measured from the start volume only).
- Decal materials: set the blend mode before the decal domain (a decal may not be opaque).
- ElevenLabs voice lines arrive at about -27 LUFS: master them with `Tools/Content/master_vo.py`, or music drowns them.
- In a PIE test, reload before aiming: a reload between the aim and the shot (2 s) leaves the enemy time to change its pose.
- A sky dome mesh must use the NoCollision profile, or every trace and overlap near the level edge hits it.
- A Slate tick callback is called again INSIDE `load_level` (the load pumps Slate): saving the level or starting PIE from that nested call crashes the editor (`WorldPrivate == nullptr || IsPreRegistered()`) or fills the memory with an endless "invalid or cleaned up world" log. Guard tick callbacks against re-entry (`run_suites.py` `busy`).
- Blender -> Unreal FBX (axis -Z / Y, baked) mirrors Y: Unreal y = -Blender y. `Tools/Content/Models/Buildings/b_port.py` models straight in level coordinates with that flip (class `U`).
- `unreal.StaticMaterial` has no `imported_material_slot_name` in Python: assign imported slots with `mesh.set_material(index, instance)`.
- Procedural hash noise: `frac(p * 0.1031)` is 0 on the axes and draws a seam there; add an offset (`+ 0.37`).
- Actor bounds of anything with a light (stashes, explosive barrels) include the light radius: measure the mesh component, or use `box_overlap_actors`.
- Chapter 1 buildings: grey-box walls keep collision and navmesh, the Blender shells on top are NoCollision (`Tools/Env/place_ch1_buildings.py`, folder `WorldPass/Buildings`, can be run again).
- Hearing the game from a script: `unreal.AudioMixerLibrary.start_recording_output(pie_world, s)` / `stop_recording_output(..., WAV_FILE, name, folder)`, with `bAllowBackgroundAudio` on before PIE starts. Measure per channel (`ffmpeg astats`): the stereo layout is "unknown" and a mono downmix reads up to 3 dB too loud.
- `SoundCueService.list_nodes` returns nothing while PIE runs: count a cue's waves through the AssetRegistry dependencies.
- `make_gore_sfx.py` is the retired synthesiser, but `make_slam_sfx.py` still imports it; the gore sounds come from `make_gore_mixes.py`.
- Ragdolls in slowed time: the solver throws a falling body upwards, and a corpse set to kinematic snaps back into its animation pose (it "teleports"). `AegisActiveRagdollComponent` limits the energy and lets bodies sleep; never freeze them.
- `CameraVectorWS` does not exist in the vertex shader (world position offset): use CameraPosition - ObjectPosition. A material that fails to compile shows 0 pixel instructions and draws nothing or grey.
- Decals have no tangent basis: `M_GoreDecal` and `M_BulletHole` rebuild it from ddx/ddy of the world position and output a world-space normal (`tangent_space_normal` False). `DecalColor` (4 floats per decal, `SetDecalColor`) carries per-decal data without dynamic materials; its alpha needs the output pin "RGBA".
- A decal maps U along its local Z axis and V along Y: images whose direction is +X need the decal's Z along the flight.
- `UAegisAttackGlintComponent` is created with the first flash: `get_attack_glint()` is None before that.
- The first frames of a chapter are one long load: UI that opens at a level start must wait until the key bindings exist (`GetControlKeys` not empty) and cap its time step, or it draws without key caps and is gone before anyone sees it.
- Particles placed by a shader (`setup_air.py`): the mesh is a cloud of tiny quads and the material moves each one relative to the camera; everything that moves with the camera must tick in `TG_PostUpdateWork` and pass the eye position itself. Unlit-looking sprites at night need Glow ~0.4, 0.01 is invisible.
- After roofs or buildings of Chapter 1 change, run `Tools/Env/bake_rain_height.py`, or it rains inside.
- Never save `DA_HelipadScene_Ch1` on a machine without the MH-6 (Fab): the references are null there and the save wipes them. Rotor wind and the own helicopter live in `DA_RotorWash`.
- `MaterialParameterCollection` in Python: read `get_editor_property("vector_parameters")`, the plain attribute does not exist.
- Rebuilding a material that a level opened earlier in the same editor session uses crashed the editor twice: run the material / air setup scripts in a fresh editor on the test map, then open the level.
- `place_map_edges.py` puts walls where the navmesh ends, and that includes jump gaps: list such areas in the level's `add` boxes, then run the play bot.
- Own environment kits: Blender helpers in `Tools/Content/Models/kit_lib.py` (Unreal coordinates; `view()` renders a picture from inside the kit), materials with `Tools/Content/mat_lib.py`.
- A "roof over the head" trace needs a height limit, or a plane wing 10 m up stops the snow.
- Python scripts run in the editor share one `__main__`: a global named `st` in one script broke another one. Use distinct names in setup scripts.
- A light component without values burns with the engine default of 5000 cd: an effect actor spawned without its data asset must switch its light off (Chapter 3 boss white-out).
- After re-importing level meshes run `RebuildNavigation` again and wait about 45 s before testing paths; then `bake_rain_height.py` and `place_map_edges.py`.
- A body killed while it lies on the floor starts inside it and the solver launches it: lift it out first.
- Reflex stays off inside the editor unless `t.EnableReflexInEditor 1`.
- `meta = (Units = ...)` is not allowed on a `TArray` property (UHT error).
- A chapter report ends the game world: a PIE test must finish at the end of the last scene.
- Emre's hack terminal repeats `MoveToHack` every second: timers there may reset only when the target changes.
- A box in `build_temple.py` (`block()`) must keep the handedness of its corners, or its faces turn inside out.
- Bots and players miss thin interactables (mirrors edge-on): the interact trace falls back to a 16 cm sphere (`InteractAssistRadius`).
- Restoring the minimized editor main window (`ShowWindow`) crashed Slate / D3D12 once (22.12.2026), and `Process.MainWindowHandle` can be another window of the editor: save first, or restart the editor instead.
- Translucent blast cards need a fade by `PixelDepth`, or a blast at the player's feet covers the whole screen.
- A world trace does not see actors spawned earlier in the same script run (the hit is empty, a "0 when nothing is hit" fallback then builds things at height 0): ask the mesh itself with `component.line_trace_component(...)` and assert the hit. The Chapter 3 camp was 12 m under the ground that way (22.12.2026).
- Test suites must start at the level's own PlayerStart (`STARTS[...] = None` in `run_suites.py`): a hand-written start position hid that bug.
- `RebuildNavigation` right after a level loads does nothing ("navigation build is locked (flags: 0x20)" in the log): wait some seconds and call it again.
- All `init_unreal.py` start scripts share one `__main__`: keep everything inside a function, or another plugin's script overwrites a global before your tick callback uses it.
- The repository is PUBLIC: never commit Lyra / Fab meshes or parts cut from them (`Content/Aegis/Weapons/Pistol/` is made locally by `Content/Python/init_unreal.py`).
- One Rusher has 50 armour that takes 70 % of a hit until it is gone: a damage test must add `get_armor()` to `get_health()`.
- `shot showui` in a freshly started PIE crashed the editor once in D3D12 / Slate (22.12.2026); photograph the real game window (`-game`, `PrintWindow`) instead.
- The camera's additive offset (falls, tilts) does not move the first-person hands: a view that sinks shows them from below. Take the weapon out of the picture first (`DeathWeaponDropTime`).
- While the player is dead the game is paused after 0.6 s: a test measures the respawn in real time (`time.time()`), or sets `auto_respawn_delay` to 0 on `AegisSaveSubsystem`.
- Traces that look for the floor near a fight must skip pawns, or things land on somebody's head (loot of a close kill, 22.12.2026).
- First-person moves ease to a stop at every key unless the move has `bFlow` (one curve through all keys, a repeated key is a hold): swings need it, or they stutter.
- Do not close the editor window while a test suite runs: the log just ends in the middle, with no crash and no "ALL DONE".
- Long test runs: start the editor with `-RenderOffScreen` (no window). Nobody can close or minimize it by accident, and suites, bots and MCP work the same.
- `AI->MoveToLocation` ends up to acceptance radius + capsule radius before its goal: a "close enough" check must be wider than that, or the pawn waits for ever.
- **`save_loaded_asset(asset)` skips assets that are not marked dirty.** `InputMappingContext.map_key` does not mark them: pass `False` as the second argument, then read the file back. PIE tests inject actions and do not notice a missing key (23.12.2026).
- **Two editors on this project lock each other's files:** saves fail with "Failed to move ... to temp directory" in the log and return False. Check `tasklist` before starting one.
- **The project has almost no ambient light:** shaded sides are near black. `M_HardSurface` has its own fill light (`Fill`, `HeldFill` = custom primitive data 1), written as emissive divided by `View.OneOverPreExposure`. Set custom primitive data with `SetCustomPrimitiveDataFloat` at runtime; the default version before registration had no effect.
- **VibeUE stops Python after 30 s:** import meshes two weapons at a time (`setup_weapons.py`, `ONLY`).
- **Weapon moves** (`fp_weapon_moves.py`) run after `setup_weapons.py` "data"; the glory kill moves run on the player's own clock while the world is slow: pause the game for screenshots, read `rig.get_move_time()`.
- **`unreal.Color(a, b, c)` is B, G, R in positional order:** always write `unreal.Color(r=, g=, b=, a=)`. The menu lights were red/blue swapped for weeks because of it (23.12.2026).
- **Skeletal FBX for an existing skeleton:** name the armature object after the root bone (`root`), else the importer drops that bone and the mesh is "incompatible". No Nanite on skeletal meshes with `M_HardSurface` (vertex colours are lost). `regenerate_lod` takes over 30 s: VibeUE reports a timeout, but it finishes.
- **AI pawns slide in their idle pose** when `bUseAccelerationForPaths` is off: animation reads acceleration. Bodies with the `_Tripo` / `_Loco` clips need mesh yaw -90 (the clips look along +Y).
- **Additive camera offsets (`AddAdditiveOffset`) move only the picture**, not the first-person arms: anything the hands must follow has to move the camera component itself.
- `L_Test_Movement` ends at x -3000: whoever is placed further out falls for ever. Its hack terminal keeps Emre in Task mode, and his `help_in_combat` is off there.
- **Manual exposure works like a real camera:** `DepthOfFieldFstop` in a camera's post process also changes the brightness (f/8 = 4 times darker than f/4). Keep 4 or correct `ColorGain`.
- **KOLOS** (`AAegisKolos`): no skeletal mesh; poses, cues and camera shots are Python tables in `Tools/Content/kolos_moves.py` (then `setup_kolos.py`, `STEPS=("data",)`). Rig space: x to the arena, y to its right, 0 = arena floor, cliff edge at x 1400. `ForceMove` / `ReleaseBrain` for looking at one move.
- After `rebuild_ch3_zone.py` the nav bounds (zone W0) are not rebuilt: move them by hand when the zone changed its outline, or `place_map_edges.py` walls off the new room.
- A material on an instanced mesh needs `used_with_instanced_static_meshes`, or it is drawn as the grey grid in play.
- "Can the player see it": trace from eye height in play with the boss included; a free editor camera a few metres higher hides the problem (core behind the head, 23.12.2026).
- **Never run a data or asset script while PIE runs:** the save opens an invisible overwrite dialog and an off-screen editor hangs for good. Stop PIE in one call, run the script in the next.
- **Hand bones of the Tripo bodies:** fingers point along -Y, the palm looks along -Z, the thumb is -X on hand_r and +X on hand_l. A held tool leaves the fist on the thumb's side.
- A boss with `UAegisLocomotionAnim` must not play the old `_Tripo` telegraph / strike montages on top (the feet leave the floor): give him the body move instead (`Melee`, `Hook`, ... in `boss_body_moves.py`).
- `Aegis.God 1` makes the player invulnerable for the chain and the ice too: a hook that "flies through" the player in a test is this.
- **A placed boss has no `UAegisBossComponent` before his own BeginPlay**, and he drops to the floor before a scene begins: `AAegisStoryScene` repeats `Sleep`, and `SleeperSeat` puts him back every tick (Sterling's throne).
- The origin of a story scene is the actor's location: make the start box larger with its extent, never by moving the actor. A scene that waits for a boss's death needs a box over the whole room and its doors.
- A mesh from `kit_lib` `curtain` grids has the height in UV.x: look at the UV before a material uses "down" (the curtains moved at the rod, 23.12.2026).
- **Springs and dampers in Tick need short steps** (`AegisFPRigComponent`, landing): one frame of 0.3 s made the explicit step explode and the weapon stayed off the screen. The editor in the background runs at 3 fps: `PerformanceService.set_background_throttling(False)` before filming or measuring.
- **Free helper names in anonymous namespaces must differ between .cpp files of a module** (`Ease` twice): the unity build groups files anew when one of them changes, and then it breaks.
- **Before a push with C++:** build after the commit too (files that git sees as changed are compiled alone; a clean tree joins them, and two helpers with one name in anonymous namespaces clash), and build the game target (`Build.bat AegisZeroHour Win64 Shipping`): editor-only calls such as `ADirectionalLight::GetComponent` stop a package but not the editor.
- **`FCanvasTextItem`**: with a stand-alone composite font (Slate style) nothing is drawn; it needs a `UFont` object (`AegisUI::HudFont()`). Its blend mode must be translucent: `SE_BLEND_Additive` stops the engine with an assertion.
- **Pictures larger than the off-screen editor window** (it is always 1274 x 682): a `SceneCapture2D` spawned in PIE with `SCS_FINAL_COLOR_LDR`, `always_persist_rendering_state` and about 1.5 s of `capture_every_frame`, then `RenderingLibrary.export_render_target`.
- **`RequestAsyncLoad` with one large list reports no progress** for many seconds and then everything at once: ask for small groups, leaves first (`UAegisFrontEndSubsystem::TickLoad`).
- `UTexture2D::GetSizeX` is the size of a stand-in while the editor compiles the texture: use `GetImportedSize` for brushes.
- A gib is cut from the reference pose (straight limb): find its joints in the reference skeleton, not on the posed victim.
- **A film or test plan that uses names inside a list comprehension** in `exec(code, globals, locals)` fails with "name is not defined": put them on `builtins` first.
- **`run_suites.py` turns the background throttling on again at its end:** switch it off before filming or measuring, or every frame takes 333 ms.
- **Translucent overlays on the weapon** (rain): a dark base colour with high opacity reads as holes on light paint. Keep the opacity low and give the drop its own glint.
- **A lamp of 100 cd or more within 3 m of the player** burns the light weapons white in the night levels (benches: 42 cd).
- **A light at the muzzle burns the left hand white** (inverse square, a few cm away): in first person it stands 110 cm ahead (`AegisShotFX::Muzzle`). The slow-motion films in the editor did not show it, the package did: photograph fast fire at normal speed.
- **A data asset that only a soft pointer in the settings names is garbage collected in a package** (the editor keeps it, so PIE hides it): something alive must hold it in a UPROPERTY (`AAegisPuffFX::Looks`).
- **Package:** `RunUAT BuildCookRun ... -cook -stage -pak -archive`; the first one takes about 30 minutes (shaders), later ones with `-iterate` under 3. Keys can be sent to its window with `PostMessage`, pictures taken with `PrintWindow(h, dc, 3)`, both without focus. The save lives in `<package>/AegisZeroHour/Saved/SaveGames`.
