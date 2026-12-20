# Tooling, APIs and gotchas

## AE: the After Effects MCP (`aftereffects`, @kumoproductions/mcp-aftereffects), in use since 2026-12-20
The old file bridge (ScriptUI panel `mcp-bridge-auto.jsx` + `run.sh` / `aerun.py` writing `ae_command.json`) is
RETIRED: the user moved to this MCP and the panel no longer runs. Don't send `ae_command.json` commands or ask for the
panel. The .jsx/.py scripts in `tools/ae-mcp-bridge/scripts/` (mirrored in `~/Documents/ae-mcp-bridge/scripts/`) are
still the house library; only the way they are launched changed.
- **Setup (user side):** registered in the Claude desktop config as `"aftereffects": {"command": "npx", "args":
  ["-y", "@kumoproductions/mcp-aftereffects"]}`. Needs Node.js 24+, AE 2024–2026, and AE → Preferences → Scripting &
  Expressions → "Allow Scripts to Write Files and Access Network" ON. No AE panel. It talks to AE through a mailbox
  folder in the user's temp dir (file IPC). The app must be restarted after editing the config.
- **First call of a session:** `ae_context` (project state, active comp, selected layers, AE.* helpers, ES3 rules,
  undo contract), then `ae_catalog` to get the exact `ae_do` operation names and arguments. Write the names you use
  into this file the first time you see them; they are discovered at runtime, not documented upfront.
- **Tools:** inspect = `ae_project_info`, `ae_comp_info`, `ae_layer_info`, `ae_version_info`, `ae_context`;
  document = `ae_save_project`, `ae_project_export_json`, `ae_project_import_json`; render = `ae_render_frame`
  (frames to PNG; replaces `shots.sh` / `frames_x.jsx` / saveFrameToPng); operations = `ae_catalog` + `ae_do`
  (atomic ops such as `layer.*`, `keyframe.*`, `project.open`, `project.merge`, `instance.list`, `instance.dialogs`,
  `instance.dismiss_dialog`). Every tool takes an optional `instance`.
- **Running the house scripts (art.jsx, ops.jsx, fixskew.jsx...):** arbitrary ExtendScript is OFF by default
  (`AE_MCP_ENABLE_EVAL` unset). If a step needs a script, check `ae_catalog` for an eval/run-script operation. If it is
  disabled, ASK the user whether to set `"env": {"AE_MCP_ENABLE_EVAL": "1"}` on the server (it lets scripts touch files
  and processes on the whole computer, so it is their call); never work around it. Otherwise build with `ae_do` ops.
  The scripts still read their config from a `$.global.X = {...}` line: prepend that line (ASCII, `json.dumps(...,
  ensure_ascii=True)`) and `$.evalFile` the script, as the old wrapper did.
- **Errors:** `DIALOG_OPEN` = a modal dialog is up in AE (missing fonts/footage, crash recovery). List it with
  `instance.dialogs` and ask the user before dismissing anything. `NO_INSTANCE` = several AE instances are live and none
  was named: pass `instance`. A killed AE can leave a crash dialog on the next launch that blocks every call.
- **Check you are driving the AE the user SEES** (`instance.list` / `ae_project_info` path) before editing: on Bolsas
  EUA an older copy of the .aep was open while the timeline linked another one.
- Back up the .aep before a batch of changes (`<name> (backup antes <step>).aep`); `ae_save_project` after each
  verified batch. Read-only mode exists (`AE_MCP_READONLY=1`) for audits.
- **Not tested end to end yet** (added the day it was installed, before its tools reached the session). Log every
  surprise here.

## ExtendScript gotchas (apply to any script run in AE)
- **A shape rect of height 0 breaks evaluation** ("invalid numeric result (divide by zero?)" on any later read of that
  layer). Use 0.1 for a single-line rectangle.
- **Check that AE has the .aep that Premiere links to** before editing: list the timeline clips' media paths in
  Premiere. On Bolsas EUA the user had an older copy ("cv Motions (Claude edits).aep") open while the timeline used
  "cv Motions.aep"; editing the copy would change nothing in the video.
- **ASCII only** in .jsx. Build configs with Python `json.dumps(ensure_ascii=True)`. Read JSON outputs with an
  explicit encoding (utf-8, falling back to cp1252).
- **Language traps:**
  - Chained ternaries mis-evaluate; use if/else.
  - `"str"+errorObj` can throw.
  - Reading combined Position on separated-dimension layers throws.
- **Read-only properties:** boxText is read-only (rebuild the layer); allCaps is read-only (use fontCapsOption).
- **Stale references:** adding shape properties invalidates earlier refs. There is no comp.layerByID.
- **Text measurement:** measure text bounds INCLUDING Transform-effect (ADBE Geometry2) offsets; they are in comp
  pixels. Members on different 3D planes must be projected at the settled camera view. Icon PNGs have padded
  canvases, so space them by rendered pixels.
- **Undo is unreliable:** scripted Edit>Undo (executeCommand 16) doesn't work dependably. Restore damaged comps from
  a backup .aep instead.
- **Importing another .aep (merge) can open a modal dialog** (missing footage / fonts) that blocks AE: calls fail
  with `DIALOG_OPEN`. Use `project.merge` / `project.open` (they skip the missing-files warning) and ask the user to
  dismiss any other dialog.
- **Template layers can START late** (a Null that begins at 0.88 s): probing before it exists measures the wrong
  camera. `_dupcomp.jsx` now pulls Null/Camera/BG in-points to 0.
- **Never use the Render Queue from a script** (it crashed AE). Render checks with `ae_render_frame`; if it stalls,
  wait and retry.
- **Margin fitting:** lowering the camera zoom scales every 3D layer's screen offset uniformly; scale 2D layers about
  the centre by the same factor. Only count layers mostly on screen. Exclude tall scrolling content.
- **Text edits that reflow:**
  - Capitalising a word can push a justified line into a wrap; re-check widths.
  - Split-sentence padding must be re-measured after any font change.

## Premiere MCP
- Call `verify_premiere_connection` first. The catalog is reached via `search_tools` (query or regex `pattern`) +
  `get_tool_schema` + `invoke_tool`.
- **Useful tools:**
  - Timeline: list_sequence_tracks, add_to_timeline(_batch), add_track / delete_track, set_active_sequence.
  - Media: import_media, find_project_item_by_name, check_offline_media, import_fcp_xml.
  - Audio, blend, markers: adjust_audio_levels (dB), set_blend_mode, add_marker.
  - Keyframes: get_keyframes, remove_keyframe.
  - Output: export_frame, save_project.
- **execute_extendscript** `{script}`: wrap the code in an IIFE that RETURNS a string. A bare expression returns
  "undefined". Use it for any bulk operation (levels, blend, scale, markers) instead of hundreds of calls.
- **Component properties:**
  - Volume = "Internal Volume Stereo" / "Internal Volume Mono" props[1] (linear; 0 dB = 0.17783). Match the exact
    matchName: "Internal Channel Volume Stereo" also contains "Volume", and its props[1] is the Left channel.
  - Opacity = "AE.ADBE Opacity" (props[0] opacity, props[1] blend mode: 18 Normal, 22 Screen).
  - Motion = "AE.ADBE Motion" (props[1] Scale).
- **"MCP Bridge is not running" on a big batch** can be a false error: the batch may have been placed. Count the
  clips per track BEFORE retrying, or everything gets doubled.
- **export_frame:** "Illegal Parameter type" means the output folder doesn't exist.
- **Dynamic link cache:** Premiere keeps the cached render after an AE save, so verify AE-side fixes in AE.
- **Offline comps after a folder rename:** once the user re-imports, list the timeline clips whose projectItem is
  offline, remove them, and place the new items at the same start + source in/out with `add_to_timeline_batch`
  (linkAudio false). Verify with export_frame.
- **No MCP tool** imports AE comps or applies user effect presets. The user does both.
- **Clip names lie:** they can drift from the comp names. Identify the real comp via the gzipped .prproj
  (dynamic-link ImporterPrefs → comp GUID) when it matters.
- **Timelines from XML:** generate FCP7 XML (`make_xml.py`) → `import_fcp_xml` creates a new sequence linked to the
  existing media.

## Python / media
- **Python:** 3.12 at `C:/Users/lolo/AppData/Local/Programs/Python/Python312/python.exe`. PIL is NOT installed there
  (sheet.py / gaze.py run under the default `python`).
- **Transcription can die silently on the GPU** while AE is open: the process exits with no output and no file.
  Fall back to a CPU copy of transcribe.py (raise before the cuda model so it uses "medium"/int8); it is slower but
  reliable. Start it in the background early.
- **faster-whisper:** add the nvidia-cublas/cudnn wheel `bin` dirs to the DLL path (done in transcribe.py).
- **ffmpeg** (on PATH): volumedetect, silencedetect, adelay/amix for assembling cut audio.
- **Episode-specific scripts:** check the hard-coded paths at the top of make_xml.py, gaze.py, align.py and findw.py.
- **Windows console:** set `PYTHONIOENCODING=utf-8` when printing accented or € / − text.
