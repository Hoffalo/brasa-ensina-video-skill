# Tooling, APIs and gotchas

## AE (ExtendScript through the bridge)
- **Bridge:** `~/Documents/ae-mcp-bridge/run.sh <script> [undo]`. It writes `ae_command.json` (runScriptFile) and
  waits for `ae_mcp_result.json`. The MCP server's allowlist blocks runScriptFile, which is why run.sh exists. Pass
  the script name relative to `scripts/` (not "scripts/x.jsx").
- **Check the bridge runs in the AE the user SEES.** After an AE restart an old windowless AfterFX.exe can keep the
  panel alive. Edits then land there, invisible to the user, and their save of the stale project would overwrite
  yours. Check `Get-Process AfterFX | select Id,StartTime,MainWindowTitle`; if more than one has the project, ask
  the user. Never let them save the stale window. (A windowless AfterFX started by Premiere is the Dynamic Link
  server; leave that one alone.)
- **Commands stuck at "pending"** = the bridge panel is not processing (e.g. after AE/PC restart). Check in order:
  (1) Window → mcp-bridge-auto.jsx open, "Auto-run commands" ticked; (2) the panel log shows only the two startup
  lines and `ae_mcp_result.json` is older than the AE start → the panel never read the file: Edit → Preferences →
  Scripting & Expressions → "Allow Scripts to Write Files and Access Network" must be ON (it can reset after crashes),
  then close and reopen the panel; (3) "Check for Commands Now" bypasses the timer if it was dropped.
  (4) If the manual button works but the timer never fires (seen after AE restarts): ask the user to run
  **File → Scripts → Run Script File → `Documents/ae-mcp-bridge/mcp_poll_start.jsx`** once per session. It schedules
  the standalone poller `mcp_poll.jsx` on AE's main timer (handles runScriptFile). The working-copy panel now also
  schedules that poller; installing it in Program Files needs admin. aerun.py may time out while waiting; the
  command still runs once the panel/poller picks it up, so read `ae_mcp_result.json` before retrying.
- **Panel missing from the Window menu (seen 2026-12-20, after an AE update to a new version):** the ScriptUI panel is
  installed per AE version, so a new AE has no `mcp-bridge-auto.jsx` in Window. Fix now: **File → Scripts → Run Script
  File… → `Documents\ae-mcp-bridge\mcp-bridge-auto.jsx`** (opens as a floating window that works the same), tick
  "Auto-run commands", and re-check Preferences → Scripting & Expressions → "Allow Scripts to Write Files and Access
  Network" (a new version resets it). Permanent fix (user, needs admin): copy the .jsx into
  `C:\Program Files\Adobe\Adobe After Effects <version>\Support Files\Scripts\ScriptUI Panels\` and restart AE.
  The `aftereffects` fallback MCP has no panel at all, so don't look for one for it.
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
- **Importing another .aep (merge) can open a modal dialog** (missing footage / fonts) that blocks the bridge: the
  command stays "running" and aerun.py prints TIMEOUT. Ask the user to dismiss the dialog; the script then finishes.
- **Template layers can START late** (a Null that begins at 0.88 s): probing before it exists measures the wrong
  camera. `_dupcomp.jsx` now pulls Null/Camera/BG in-points to 0.
- **Never use the Render Queue from a script** (it crashed AE). Use saveFrameToPng (`frames_x.jsx` via `shots.sh`);
  if it stalls, wait and retry.
- **Margin fitting:** lowering the camera zoom scales every 3D layer's screen offset uniformly; scale 2D layers about
  the centre by the same factor. Only count layers mostly on screen. Exclude tall scrolling content.
- **Text edits that reflow:**
  - Capitalising a word can push a justified line into a wrap; re-check widths.
  - Split-sentence padding must be re-measured after any font change.

## AE fallback: the `aftereffects` MCP (@kumoproductions/mcp-aftereffects)
The bridge above is ALWAYS the primary. Offer this MCP to the user (don't switch silently) only when the bridge still
fails after the checks above, or when an effect/operation doesn't work or doesn't make sense through the bridge
scripts. Return to the bridge as soon as it works again.
- **Setup (user side):** in the Claude desktop config, inside `"mcpServers"`: `"aftereffects": {"command": "npx",
  "args": ["-y", "@kumoproductions/mcp-aftereffects"]}`, then quit and reopen the app. Needs Node.js 24+, AE 2024–2026,
  and "Allow Scripts to Write Files and Access Network" ON. No AE panel: it uses file IPC through a mailbox folder in
  the user's temp dir.
- **First calls:** `ae_context` (project state, AE.* helpers, ES3 rules, undo contract), then `ae_catalog` for the exact
  `ae_do` operation names (discovered at runtime; write the ones you use here).
- **Tools:** inspect `ae_project_info`, `ae_comp_info`, `ae_layer_info`, `ae_version_info`, `ae_context`; document
  `ae_save_project`, `ae_project_export_json`, `ae_project_import_json`; render `ae_render_frame` (PNG frames);
  operations `ae_catalog` + `ae_do` (`layer.*`, `keyframe.*`, `project.open`, `project.merge`, `instance.list`,
  `instance.dialogs`, `instance.dismiss_dialog`). Every tool takes an optional `instance`.
- **House .jsx scripts through it:** arbitrary ExtendScript is OFF by default. Enabling it
  (`"env": {"AE_MCP_ENABLE_EVAL": "1"}`) lets scripts touch files and processes on the whole computer: ask the user,
  never turn it on yourself. Without it, use `ae_do` ops.
- **Errors:** `DIALOG_OPEN` = a modal dialog is up (list with `instance.dialogs`, ask before dismissing);
  `NO_INSTANCE` = several AE instances live, pass `instance`.
- Not tested end to end yet: log every surprise here.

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
- **AE comps CAN be imported with ExtendScript** (no dedicated MCP tool): `app.project.importAEComps(aepPath,
  [compName, ...], app.project.rootItem)` in `execute_extendscript` (escape accents as \u00e7 etc.; the .aep must be
  saved). No MCP tool applies user effect presets: the user does that.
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

## Transcript correction (Text panel)
Premiere's scripting API cannot read or write transcripts or caption tracks (`read_sequence_captions` always comes back
empty). Route used for Trilhas GG (2026-12-21):
1. `scripts/prproj_transcripts.py <project>.prproj <outdir>`: decodes every transcript in the project (base64
   FlatBuffers inside the gzip XML) into `seq_<n>.json`. Pick the one whose length matches the sequence. Read the
   latest Auto-Save copy if the user has not saved. Empty words = speech the recogniser could not read.
2. Write the corrected text per segment (a `SEGMENTS` list in a .py): what the speaker SAID, with mishears fixed from
   the script and the BRASA rules (BRASA in caps, exact product names such as Programa de Mentorias BRASA, Brazilian
   spelling, 1.000). Do not rewrite improvised speech into the script's wording. List every guess in `TO_CHECK`.
3. `scripts/build_prtranscript.py seq.json corrected.py out.prtranscript out.srt`: keeps each matching word's
   timing and spreads replaced words over the span they replace. Importing the .prtranscript back into the Text panel
   did NOT replace the transcript (user, 2026-12-21), so go straight to captions. Mishears vary from video to video:
   correct each one from its own script. **Captions are ALWAYS ONE LINE** (user rule): blocks of up to 42 characters,
   broken at clause ends or before conjunctions, never ending on an article/preposition; the script also writes them
   as out.json.
4. Captions are built in AE, because Premiere's caption styling is not scriptable: `scripts/mk_captions.jsx` with
   `$.global.CAP = {file: out.json, name, w, h, fps, dur, font, size, leading, bottom, stroke, folder}` makes one comp
   with one text layer per block (sequence-sized comp, so it sits at 100 %). Style the user asked for: Lato Italic
   (`Lato-Italic`), white, black 4 px border = AE stroke 8 under the fill. Bottom-anchored at 1365 px in a 1440 frame
   (2560x1440: size 66) to stay under the graphics' bottom labels. Import with `importAEComps` and place
   on the track ABOVE the motions and BELOW the vinhetas (layer-order rule in sfx-transitions.md).
   - Rebuilds reuse the same comp (layers cleared), so the Dynamic Link stays valid. After a rebuild Premiere keeps
     showing the cached render until `projectItem.refreshMedia()` is called on the comp's item.
