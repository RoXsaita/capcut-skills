---
name: capcut-cli
description: >
  What `capcutctl` already does to a local CapCut project and the rules it enforces, so you use it
  instead of hand-writing draft_info.json. How to ask the tool for every command and option, the
  transaction and dry-run model, the media-origin contract, and the invariants that make a project
  unopenable. Read before any CapCut write. The editing procedure (cut, shot list, edit.json, build,
  gate, hand-off) is capcut-editing.
---

# capcutctl — the only sanctioned way to write

`capcutctl` is the CLI in [capcut-editor-cli](https://github.com/RoXsaita/capcut-editor-cli).
The commands describe themselves, always for the version that is installed here: `capcutctl help`
prints one line per command, `capcutctl help NAME` the whole text of one command,
`capcutctl contract --markdown` the whole reference (every command with its purpose, an example and
every option, and what each exit code means), and `capcutctl contract` the commands and options for a program.

Never hand-write `draft_info.json`. If the CLI cannot express an edit, extend the CLI — every
native structure it writes was harvested from a real CapCut project, not invented.

## First, on a new machine

```bash
capcutctl preflight     # this Mac, what failed in the last 7 days, and what needs action now
capcutctl profile       # the effective style profile every default comes from
```

| | |
|---|---|
| **Required** | Node 20+, ffmpeg/ffprobe, Python 3.11+ runtime (`MISSING_DEPENDENCY` names the fix). |
| **Bundled** | Layout artwork (indigo card, white ring), the blank draft, the mograph fonts and templates. |
| **Per machine, degrades** | CapCut's SFX/transition cache. Where the click, pop or impact of a graphic, a logo or `sfx` is missing, a neutral one of the CLI plays (`standIn`). Any other missing sound or transition is left out and listed as `unavailableSfx`, never a dead reference. Say so in the hand-off. |
| **Optional** | Playwright + Chromium for `mograph`/`build` graphics; Whisper/MLX for `cut`, and in the CLI's own Python for `captions`; Vision helpers for `find`/`reframe`. |

Every run that ends badly writes one line to `~/.capcutctl/log.jsonl` (the command, the error code, a
message without names or paths). `preflight` reads it; `preflight --brief` prints only what needs action
and is for a scheduled job. When a tool fails twice, look there before you write a workaround.

`CAPCUTCTL_PRESET_DIR` overrides any preset per file (including `profile.json`, merged over the
bundled one); `CAPCUTCTL_ASSET_DIR` overrides artwork.

## The transaction model

Every command marked **T** in `capcutctl contract --markdown` snapshots the project, applies the same operation to the
root draft and the active timeline as separate documents, validates references, timing,
transforms and masks, writes all three mirrors (`draft_info.json`, `.bak`, `template-2.tmp`)
atomically, runs `doctor`, and restores the snapshot if anything fails. A failure is
`ROLLED_BACK`; its details carry `restored` (boolean), and `snapshot: null` means nothing live
was rewritten. A direct write refuses while the creator has CapCut open — CapCut holds the draft in
memory and overwrites you on its next autosave. When another command only exports, a write waits for
it by itself: no loop, no `sleep`. Two ways through an open CapCut:

- **Close it yourself.** Run `capcutctl close`; never ask the creator to quit, and never close
  during an export the creator started. `CLOSE_CANCELLED` means a dialog blocked the quit: say so
  in one line, wait with `capcutctl status --wait-for-close --timeout 60000` (milliseconds), and keep doing
  read-only and `--dry-run` work meanwhile. `CLOSE_TIMEOUT` / `CLOSE_REFUSED`: retry once, then
  report. `EXPORT_BUSY` means another session is exporting from that CapCut: wait, never force. A
  CapCut that an interrupted export left open is ended for you; one the creator opened is only asked.
- **Stage with CapCut open.** `capcutctl stage start --project NAME` copies the draft outside
  CapCut's folder, and every later command edits the copy. Only
  `capcutctl stage commit --project NAME` needs CapCut closed. `STAGE_CONFLICT` (exit 5) means
  the creator saved in CapCut meanwhile: never force it. `export` refuses while a stage is
  active (`STAGE_ACTIVE`); `capcutctl stage discard --project NAME` drops the copy. `stage commit`
  carries the stage's snapshots into live history and reports `historyCarried` (their names); an
  `{error, stage}` there means they did not carry and the stage folder was kept.

**After any CapCut open or save**, before the next write, run
`capcutctl doctor --project NAME --fix --dry-run`, then `--fix`. It restores the `capcutctl_*`
keys a save strips and merges the media entries that CapCut writes twice. Never hand-write
`materials.dedupe` or `material.patch` specs for this.

**`--dry-run` is a guarantee about transactional commands only:** resolve, validate, report what
would change, write nothing. The exact list is `capcutctl contract | jq -r '.dryRun.commands[]'`.
`snapshot`, `capcutctl init-spec --output`, `harvest --out` and `review` write files and do not take it.

`capcutctl history` / `restore` / `diff --snapshot` recover and compare. A diff segment row
carries `clip`, `keyframes` (short hash), `mask`, `refs` (speed, animation, transition, mask,
canvas) and `text` on captions, so `--allow` also catches out-of-scope reframes, keys, re-speeds
and re-captions (`scope.ok: false`, exit 1). `--snapshot` takes a
NAME or a LABEL: a label picks the newest `<ts>-LABEL`, as in
`capcutctl restore --project NAME --snapshot pre-build`; a timestamp fragment no longer matches.
An unknown one is `SNAPSHOT_NOT_FOUND` (exit 2) listing the 5 newest; `restore` reports
`snapshotName` and `resolvedFrom`. After a restore a plain `build` rebuilds by itself ("build
outputs missing (restore?)"); `build --force` is only for snapshots taken before snapshots
carried `.capcutctl/build.json`. Snapshots are hardlinked mirrors: replace a file, never edit
one in place, or `restore` refuses with `SNAPSHOT_CHECKSUM`. `capcutctl sync` repairs mirror
drift. `capcutctl apply --spec` runs arbitrary v1 operations transactionally — the escape hatch,
not the first resort.

## Flags

- `--segments ID[,ID...]` takes a list on `remove`, `volume`, `fade`, `animate` and
  `replace-media`: one transaction, one snapshot, and an unknown id fails the whole list
  (`SELECTOR_EMPTY`). `trim`, `shift`, `keyframe` and `punch` refuse a list
  (`MULTIPLE_SEGMENTS`); `punch` refuses `--segment` together with `--segments`.
- `--key=value` works everywhere; a boolean given `=value` is `FLAG_TAKES_NO_VALUE`, a repeated
  flag `DUPLICATE_FLAG`, a non-number `BAD_NUMBER` (`0,5`: write `0.5`). `--plan` never writes:
  on every command that takes it, it is a dry run.
- `UNKNOWN_COMMAND` / `UNKNOWN_OPTION` are a short refusal naming the nearest match ("Did you
  mean"). `capcutctl <cmd> --help` is the same as `capcutctl help <cmd>` (`cut`, `qa`, `find` and `xray` print
  their own text for `--help`). `notes` accepts `--decision`
  for `--decide`, and `--outstanding` or `--add` for `--todo`. `preflight` ignores `--project`.

## Shell

- The Bash tool may run zsh: an unquoted `$LIST` stays one word and an unquoted glob fails "no
  matches found". Pass a comma list where the command takes one (`--segments` above, `qa --times`);
  loop only where `MULTIPLE_SEGMENTS` refuses, over an array or `${=LIST}`, first item `--dry-run`.
- Wait with background runs or condition loops, never `sleep` polling. Check CapCut with
  `capcutctl doctor` (`CAPCUT_RUNNING`) or `pgrep -x CapCut`, never `pgrep -f` or `ps | grep`.
- Heavy renders (`preview`, `xray scan`, `gate --xray`, mograph batches): when the environment
  sets `CAPCUTCTL_HEAVY_LOCK`, `blur-broll` and `denoise` take it themselves; wrap the others in
  `lockf -k "$CAPCUTCTL_HEAVY_LOCK"`. Never hard-code a lock path.
- A `preflight` row marked `(optional)` does not block: `captions --cues` works without a speech
  model, and an unset plate means the room stays as shot.

## The media-origin contract

`add`, `replace-media`, `layout screen` and `new --media` refuse media that would freeze a
decision the editor can no longer take back:

| Code | Trigger | Fix |
|---|---|---|
| `PREFRAMED_MEDIA` | Exactly the top third or a half of the canvas (1080×640, 1080×960): a crop, not a recording | Import the full frame; `layout screen` (portrait window) / `layout broll --row --scale` (landscape) |
| `EPHEMERAL_MEDIA` | Source under `/tmp`, `$TMPDIR` or a scratchpad, for a project that is not in such a folder itself | Move it somewhere durable first |
| `DERIVED_SOURCE_MISSING` | `--derived-from` names a missing or temporary original | Point at the surviving recording |

`--generated` is the honest escape for media with no editable original (this is how `mograph`
imports its graphics); `--derived-from ORIGINAL` records the source when pre-processing was
unavoidable. `doctor` reports `MEDIA_PREFRAMED` / `MEDIA_ORIGIN_LOST` on older projects, and
`MEDIA_NOT_LOCALIZED` when media sits outside the sandboxed draft ("Link media") — fix with
`capcutctl localize --project NAME`.

## Invariants that bite

- **Overlays only.** Track 0 (the main/"cover" track) stays empty; every verb refuses it for video.
- **`draft_info.json`'s top-level `id` equals the timeline id**, in the root and the timeline copy
  (`TIMELINE_ID_MISMATCH`). Passes every other check and still will not open.
- **Z-order is track order**; keep `render_index` monotonic with it.
- **Speed is `source / target`**, on the segment *and* its speed material. Keyframe `time_offset`
  is in source time, so `pace` rescales keys to keep on-screen durations. The face never ramps.
- **Transform is half-canvas units, y positive UP.** Mask centre is half-clip units, y up; mask
  size is full-clip fractions. Never derive geometry — copy it, or render and compare.
- **Base clip values are the resting state**, not the first keyframe: anything that ignores keys
  falls back to them.
- **A logo whose pixel size cannot be read is refused** (`LOGO_SIZE_UNKNOWN`) rather than squashed.
- **`--track`** takes a name or an index everywhere. A name creates/reuses an overlay; a number never
  creates one (inserting a track renumbers everything above it).
- **Spec times are seconds; integers above 100000 are µs.** Anything from 3600 to 100000 refuses
  with `BAD_TIME`: pass seconds, or `startUs` / `durationUs` (integer µs, on `timeline.set` and
  on `segment.clone` target/source). Raw `segment.patch` timeranges are integer µs; a fractional
  value is read as seconds. `timeline.set` refuses a duration more than 60s past the last clip
  (or the parked end) with `DURATION_OUT_OF_RANGE` unless `"force": true`.
- **`validation` lists each kind once**, with `count` (how often) and one example;
  `capcutctl doctor --json` has every row. `level: "warning"`, `preexisting: true` are errors the project
  already had; they do not block an unrelated edit. An edit that creates `TRANSITION_ORPHANED` or
  any `TIMELINE_ID_MISMATCH` fails `VALIDATION_FAILED` at the dry run; `capcutctl polish`
  rebuilds transitions. Doctor also reports the error `NON_INTEGER_TIMERANGE`, `BAD_NUMBER` (a
  null volume, fade or keyframe value), and the warnings `ZERO_DURATION_SEGMENT`,
  `SUBFRAME_SEGMENT`, `SPEED_MATERIAL_MISMATCH`, `SHARED_SEGMENT_EXTRA`.
- **Shared materials.** `material.patch` refuses `SHARED_MATERIAL` on a speed, audio_fade or mask
  more than one segment uses, unless `"shared": true`. `replace.media` refuses
  `CONFLICTING_MATERIAL_ID` when copies differ (`capcutctl sync`). `trim`, `pace` and
  `replace-media --retime` clone a shared speed for the edited clip themselves — no need to clone
  first. The double media entries that CapCut writes after an export are merged by the next edit and by
  `doctor --fix`; two different things under one id stay, listed in `unmerged`.

## Behaviour worth knowing before you reach for a verb

- **Clip verbs** — `capcutctl shift` moves a clip in time, `capcutctl trim` changes its source
  window, `capcutctl split` cuts it in two, `capcutctl remove` deletes it; `capcutctl volume`,
  `capcutctl fade` (audio) and `capcutctl animate` (CapCut's intro/outro) set the rest.
  `capcutctl timeline --project NAME` draws the stacked tracks. `capcutctl rm` moves a whole
  project to the recycle bin: only when the creator asks.
- **Single passes** — `capcutctl zoom --stress` pushes the face on stressed words;
  `capcutctl wrap --plan` previews logos from what is said plus the endcard (`capcutctl brands`
  lists the known brands and their spoken aliases); `capcutctl screen-motion --regions FILE`
  adds sparse eased zooms and connected pans across a screen recording.
- **`cut`** — boundaries come from the acoustic index (`onset_after`, `trough`), never Whisper word
  times (contiguous-filled, off by up to ~0.7s). Refuses to build while lint findings remain, and the
  dry run says the same as the real run. A word start that Whisper has wrong: correct `words[].start` in
  `FACE.aroll.json` and cut again. A trim that had to move says what it used and why.
- **`layout auto`** — moving picture under the face: split-screen; nothing: full face. Reproduced a
  hand edit 18/18. Layout plates are not B-roll.
- **Face layouts** (`split-screen`, `circle`, `full-face`) — the layout is recorded in the side
  field `capcutctl_layout`, no longer as desc `layout:<name>` (an old `layout:*` desc is cleared
  to `''`). A CapCut save drops that field like every `capcutctl_*` key: the `doctor --fix` after
  a save restores it, and `layout auto`/`audit` read the mask regardless. A layout *change* drops
  the old camera keys (scale, position, rotation) and reports `clearedCameraKeys`: re-add punches
  and pushes afterwards, then `capcutctl captions --project NAME --reposition`. A screen recording
  covering exactly the switched span is hidden (alpha 0, `screen_layout_recording_hidden`), not
  deleted; `layout screen` on it again shows it. New materials from `layout screen` and the
  `clip.add` spec op (`add`) no longer inherit the face's crop, matting or beauty.
- **`layout screen` / `layout broll`** — `layout screen` sizes the indigo frame from the
  recording's dimensions (unchanged for rl2's 720×1050) and stamps `capcutctl_origin` on the new
  material. A landscape capture is framed natively in the split with
  `capcutctl layout broll --project NAME --at SECONDS --track N --row R --scale S`:

  | Code (exit 2) | Meaning | Fix |
  |---|---|---|
  | `SCREEN_NEEDS_PORTRAIT_WINDOW` | `layout screen` takes portrait window captures only (width/height ≤ 1) | `layout broll --at --track --row --scale` |
  | `BROLL_NEEDS_SCREEN_LAYOUT` | No `--scale`, and the capture at fill width does not fill the top third (640 px) | Landscape: `--scale` ≥ `details.minScale`. Portrait window: `layout screen` |
  | `BROLL_TOO_SMALL` / `BROLL_TOO_SHORT` | An explicit `--scale` leaves a blank band (narrower than the canvas / shorter than the top third) | Raise `--scale` to `details.minScale` (the overall minimum) |

  A scale within 1% of the minimum snaps up and the `framed[]` row reports `snapped`;
  crop/frame/framing params no longer bypass the guard. **`BROLL_TOO_SHORT` means two things:**
  from `layout broll` it is the scale refusal above; from the B-roll lint (`gate`, `finish`) it is
  a B-roll under 0.8s on screen — lengthen or drop the shot.
- **No room plate** — `layout screen` and `layout background` print
  `warning: no room plate (<reason>): N span(s) over black — set brand.background.plate …` on
  stderr and carry it in `warnings[]`; `build` carries it in its summary's `warnings[]`. Treat it
  as the gate's `card-background` FAIL in advance, and name it in the hand-off.
- **`layout background`** — swaps blurred face copies for the clear room plate and strips Blur
  from every other blurred clip, now including stills (kind `blurred-media`); `sig:` and
  `motion:` segments are exempt. A Blur is matched by effect id / resource id, not only its
  (localized) name. CapCut's Background → Blur canvas is repaired in place. The result's
  `unblurred` gains `canvases` and `overBlack`, and `track` may be `null`.
- **`build`** — the post-sign-off pipeline; see capcut-editing. Graphics anchor to source words. It
  names all bad cues in one refusal, then all badly placed graphics in one, and prints one line per stage, then
  the gate (`--json`: the whole record). `--dry-run` prints the plan with its times, and no gate. After
  a failed build `export` refuses the older version (`EXPORT_BUILD_FAILED`); `--as-is` exports it on purpose.
- **`gate`** — reads the draft, not pixels or sound; FAIL exits 1. It prints the verdict, then only the
  rows that are not fine, many with the command that fixes them. `--json` has every row. It finds
  the face by its name: call face clips `face …`, a screen recording `screen: …`, the end card `ender: …`.
- **`mograph`** — deterministic HTML/JS graphics, tight-bbox ProRes 4444 or a PNG with native eased
  keys; `importVerified: false` until the CLI's `docs/mograph.md` checklist passes on this CapCut.
  Renders are `<id>-<fingerprint>.mov`; `rerender` keeps the live position (`moved` when it was
  dragged). `MOGRAPH_CANVAS` = profile/draft canvas mismatch; `MOGRAPH_SAFE_ZONE` gives `suggestCenter`.
- **`logo`** — default entrance is the profile's measured pop (0.01 → scale over 0.13s) with its pop
  cue 0.1s ahead; once per brand, first surviving mention. `--motion` recipes are experimental.
- **`polish`** — rebuilds its own transitions on the principal track and keeps hand-placed ones,
  slicing so each transition has a clip on both sides (CapCut drops one that does not). Sound leads
  picture by ~0.14s. `--motivated` = picture changes only.
- **`pace` / `ramp`** — `capcutctl pace --project NAME` compresses waiting B-roll; speed is
  arithmetic; never touches the face; never writes `curve_speed`. `ramp --reach-back S` lets the
  wait start before the in-point; `REACH_LIMITED` names the span it needs, `ANIMATED` refuses a
  keyframed clip.
- **`trim`** — the principal track refuses a length change (`PRINCIPAL_TRACK`); use `cut --keep`
  or `trim --retime`.
- **`split`** — cuts one clip in two. The left half keeps the id; the right id is deterministic
  from (id, T), and the output names `leftId` / `rightId`. `--at` snaps to the frame grid; on an
  existing boundary it changes nothing (`existing: true`). Refusals (exit 2): `SPLIT_EDGE` (within
  a frame of an edge), `SPLIT_OUTSIDE`, `SPLIT_KEYFRAMED` (`keyframe --clear`, split, re-add),
  `SPLIT_ANIMATED` (a combo, or an intro/outro longer than its half), `SPLIT_EXISTS`. Fade-in and
  intro stay left; fade-out, outro and the transition move right.
- **`ripple`** — output has `split`, `relaned` and `dropped`. A video or voice clip spanning the
  range is split: the head keeps its id, the tail gets a new id seeded from the doc id and the
  range. Music beds (track or desc matching music/bed) and text lose the range from their tail. A
  one-shot SFX that would stack moves to the previous sound's end, or to a new `<lane>:ripple`
  track, or is dropped and listed in `dropped`: check `dropped` after every ripple. `ripple` and
  `remove` (`segment.remove`) prune the removed segment's main material once nothing uses it.
- **`new --from SOURCE`** — refuses a source with an active stage (`STAGE_ACTIVE`, exit 2) and
  makes a self-contained copy, every baked path rewritten to it. Without `--from`, `new` copies a draft
  called "Preset 3" when there is one (the author's own end card), and else starts from an empty
  timeline and says so. From `.capcutctl` it carries only `media-map.json`, `meta-ledger.json`, `rl2/`,
  `.video-index/` and `alpha-cache.json`: no history, `build.json`, reviews or verify state. Without `--scenes` it inherits `created.json`
  (`contentEnd`, `contentTrack`, `preserved`) with `template` set to the source's name.
  `localize`, `stage`, `variant` and `new` copy files of 1 MB or more as APFS clones on macOS.
- **`add`** — works on a fresh `new --blank`; refuses audio (`ADD_AUDIO`). `--layer top|under-face` places a new track;
  `TRACK_PLACEMENT` refuses a reused track on the other side. The clip is not framed yet: run the command
  in `layout` of the result (a `layout broll` line), with the row of the action. When the hint says
  `underPrincipal`, run `capcutctl layout auto` after it.
- **`replace-media`** — `--all` relinks every clip sharing the material; `--derived-offset` shifts
  the source window (`SOURCE_BEFORE_START`).
- **`punch`** — `--word` is a timing source like `--at` (`PUNCH_TIMING_CONFLICT`,
  `PUNCH_NO_TRANSCRIPT`, `PUNCH_NO_TIME`). In a split it keeps its focus inside the visible band.
- **`keyframe`** — `--clear` removes the camera keys (scale, position and `KFTypeRotation`) and
  lists every property it cleared in `cleared`. `--focus` on a split mask: an overshoot of a pixel
  or two past the split row is clamped and reported in `note`; a real crossing refuses with
  `FOCUS_MASKED`, whose details name the split `row` and the visible band (`visibleSource`). `--focus`
  and `punch` keep the picture over the whole frame: a focus at the edge lands beside the asked place, and
  `note` says how far. `--hold 0` pushes in and stays.
- **`grade`** — start with `capcutctl grade --project NAME --measure`; it preserves source colour
  by default; corrections are explicit (`--set`) and approximate; compare in CapCut. A row whose
  samples disagree carries `spread` {mid, warmth} and a `warning` (mid > 25 or warmth > 12):
  re-sample before `--apply`.
- **`music` / `loudness`** — `capcutctl music --file` or `--prompt` lays the bed and `--duck` dips
  it under speech; the bed moves, speech and picture never do; loudness limits peaks and
  refuses an unsafe mix rather than clipping; neither emulates CapCut's native DSP. `loudness`
  matches speech; SFX keep their placed level (never raised; name one with `--segments`), parked
  clips are skipped, volume keys scale, duck keyframes no longer block `--measure`, and
  `--peak-only` limits the mix only.
- **`sfx`** — `--sound` or `--file` (`SFX_SOURCE`); overlaps take the next lane (`sfx-keys-2`);
  exact repeats are skipped as `SFX_DUPLICATE`. Word swaps, whooshes and voice patches are
  `capcutctl sfx --file PATH --cues AT[:DUR]`, never an alpha-0 video carrier or a cloned segment.
- **`alpha`** — `capcutctl alpha --project NAME` premultiplies the straight overlays in place,
  keeping audio and metadata, and prints `note: not checked: …` on stderr for any it cannot read.
  `capcutctl alpha FILE --force` on a file already premultiplied exits 2 with
  `ALREADY_PREMULTIPLIED`: it never re-encodes (a second pass darkens soft edges).
- **`captions`** — the text goes to a small language model for typing errors, unless
  `CAPCUTCTL_CAPTION_TEXT_CHAIN=off`. `qa --captions` draws the words on the frames. `captions --replace`
  redoes them, `--reposition [--clamp]` re-places words after a layout change;
  `PYTHON_MISSING_DEPENDENCY` names the install. The report has the whole text to read and a file, `.capcutctl/captions.json`. A wrong word: correct it in that file, then
  `captions --replace --cues FILE`; never listen again for one word. `warnings` is on top;
  `bundle` has `dropped_segments`, `onset_snapped` and `text_polish` (`rejected`, `rejections`).
  A wordless ASR segment outside the worded narration (e.g. trailing) is dropped with a warning; a
  wordless segment mid-narration, or over 10% of the video wordless, still refuses.
- **`preview`** — `--max-minutes` stops a slow render (`PREVIEW_TOO_SLOW`): shorten `--from/--to`,
  or `export --no-gate`. `preview`, `qa --project` and `xray --project` take the edit range from
  the CLI, so a stale `created.contentEnd` no longer cuts the CTA or ender: never edit
  `contentEnd` to fix a short preview.
- **`export`** — CapCut's real renderer, behind the creator's other apps. **Only on an explicit
  request.** One call: it waits for its turn and for the screen by itself, so never wrap it in a
  loop. It also waits for any open CapCut: when the creator is not editing in it, `capcutctl close` first.
  Exit 1 = the gate fails, 2 = stopped (the message says what to do), 3 = not now (the same call later), 6 = the same call gives the same answer: `EXPORT_BLOCKED` is a rulebook check that
  refused the film, so fix the edit.
  Its gate uses the profile/style `build` recorded; `--profile` / `--style` override it.
  `EXPORT_TAIL_PAST_CONTENT` refuses a draft that runs past the edit's end,
  `EXPORT_DURATION_MISMATCH` a render of the wrong length.

## Motion design — read capcut-motion first

`mograph` renders both overlay templates and full-frame scenes, and `build` places them from
`edit.json`:

```bash
capcutctl mograph list                      # overlay templates (keyword, counter, callout, CTA)
capcutctl mograph scenes                    # full-frame scenes (opener, slam, reveal, stinger, name card)
capcutctl mograph scene-preview --scene ID --params JSON --out sheet.png
capcutctl mograph scene-render  --scene ID --params JSON --out clip.mp4 --format mp4
capcutctl mograph add --project NAME --scene ID --params JSON --say WORDS [--dry-run]
```

Decide what each beat becomes with [capcut-motion](../capcut-motion/SKILL.md), not from
this list. The colours and font come from the profile (`capcutctl profile`). Every option: `capcutctl help mograph`.

## What it does not do

No OTIO, no HTTP CapCut API, no headless CapCut renderer, no invented effect/sticker/keyframe
structures (harvest a real one first), no animated mask geometry. Full-frame rendered pictures
are the one exception, and only as `mograph` scenes imported `--generated`.
