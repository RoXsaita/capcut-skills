# CapCut project format

Reverse-engineered and version-specific. This is a schema reference, not a manual write
procedure. Use `capcutctl` for project mutations; its transactions preserve document identity,
snapshot changes, validate and roll back on failure.
## Paths

```
~/Movies/CapCut/User Data/Projects/com.lveditor.draft/
  root_meta_info.json          # the draft registry CapCut reads at launch
  <Project Name>/
    draft_info.json            # THE TIMELINE — this is what you edit
    draft_meta_info.json       # per-project media registry + draft_id/name/paths
    draft_cover.jpg
```

SFX cache (reusable, already downloaded):
`~/Library/Containers/com.lemon.lvoverseas/Data/Movies/CapCut/User Data/Cache/music/<md5>.mp3`
## draft_info.json shape

```
duration        # microseconds, int
canvas_config   # {ratio:"9:16", width:1080, height:1920}
fps             # 30.0
materials       # {videos:[], audios:[], speeds:[], canvases:[], common_mask:[], ...}
tracks          # [{id, type:"video"|"audio"|"text", flag, segments:[...]}]
```

**All times are integer microseconds.** Track order = render order; later tracks draw on top.
## Segment anatomy

```python
{
 "id": UUID,
 "material_id": <id in materials.videos/audios>,
 "source_timerange": {"start": us, "duration": us},   # position in the SOURCE file
 "target_timerange": {"start": us, "duration": us},   # position on the TIMELINE
 "speed": 1.0,
 "volume": 1.0,
 "clip": {"scale":{"x","y"}, "rotation", "transform":{"x","y"}, "flip", "alpha"},
 "extra_material_refs": [ ... ],                      # REQUIRED, see below
 "common_keyframes": [ ... ],
 "track_render_index": <track index>,
}
```

### The invariant that matters

```
source_timerange.duration == target_timerange.duration * speed
```

Violate it and speed ramps corrupt. Validate this on every segment before saving.

### Quantise to whole frames using frame-position differences

Timings are integer microseconds and a frame at 30 fps is 33333.33 µs, so `round(frames * 1e6/30)`
per segment accumulates 1 µs errors that read as overlapping segments. Derive each duration as the
**difference of two absolute frame positions**, never by rounding the duration on its own:

```python
us  = lambda f: int(round(f*1e6/30))
dur = us(t+n) - us(t)          # correct: end lands exactly on the next start
# NOT: dur = us(n)             # drifts by 1us and trips the overlap check
```

### extra_material_refs

Every segment needs a bundle of side-materials, each a real entry in `materials` with a unique id.
Missing refs = broken project.

- **video**: `speeds`, `placeholder_infos`, `canvases`, `material_animations`,
  `sound_channel_mappings`, `material_colors`, `vocal_separations`
- **audio**: `speeds`, `placeholder_infos`, `sound_channel_mappings`, `loudnesses`,
  `vocal_separations`

The CLI clones compatible donor entries with fresh ids when creating segments. Use `add`
or the appropriate high-level operation; inspect `src/add.mjs` in the CLI when extending it.
## Keyframes (punch-in / pan)

```python
{"id":UUID, "material_id":"", "property_type":"KFTypeScaleX",
 "keyframe_list":[{"id":UUID,"curveType":"Line","time_offset":SOURCE_START_US,
                   "left_control":{"x":0,"y":0},"right_control":{"x":0,"y":0},
                   "values":[1.0],"string_value":"","graphID":""}, ...]}
```

`time_offset` is microseconds as an **absolute source position** (inside
`source_timerange`, not 0 and not relative to the segment start). A clip added with
`--src 90` that punches at offset 0 clamps to a dead hold. Property types seen in the
user's own projects: `KFTypePositionX`, `KFTypePositionY`, `KFTypeScaleX`, `KFTypeScaleY`,
`KFTypeRotation`. For a punch-in, animate ScaleX **and** ScaleY together. `capcutctl
keyframe` writes this correctly — do not invent the offsets by hand.
## Masks (split-screen)

A `common_mask` entry referenced from `extra_material_refs`. The user's split-screen uses the
built-in **`Split`** line mask — the exact config is `presets/layouts.json` and `capcutctl layout split-screen` applies it.
## Validation and safe project creation

`capcutctl doctor --project NAME` checks material references, timing and document identity.
Preserve the empty main video track: it is part of the overlays-only project structure.
An error-free doctor report does not establish speech continuity or picture quality.

```bash
capcutctl new --project NAME --blank
capcutctl new --project NAME --from TEMPLATE
```

`new` creates the draft metadata and registry entry. CapCut must be fully closed for project
writes; closing only the editor window is insufficient. Do not copy folders, remove lock
files or update `root_meta_info.json` by hand.

## Root draft, active timeline and mirrors

A project can contain these files:

```text
<Project>/
  draft_info.json
  draft_info.json.bak
  template-2.tmp
  Timelines/project.json
  Timelines/<timeline-uuid>/
    draft_info.json
    draft_info.json.bak
    template-2.tmp
```

The root draft and active timeline are **separate documents**. Apply the same operation with
consistent generated ids to both, then synchronize each document's own mirrors. They can have
different top-level data; do not require byte equality between the two document groups.
Inactive timelines are independent edits and must not be overwritten with the active timeline.

`capcutctl` owns that pairing and the timeline id links. `doctor` checks it; `sync` repairs
mirror drift. Never glob every timeline directory and write one JSON blob to all of them.

Duplicated drafts can share timeline UUIDs. Blank projects receive new ids; a cloned project
must retain internally consistent ids, folder names and `main_timeline_id`. Let `new` manage
this rather than treating observed ids as globally fixed or manually regenerating one field.

## Clip geometry — the exact model (measured, 2026-08-24)

Verified against a real card avatar to within 1px (`205x364` predicted vs `205x364` recorded, left
137.2 vs 138).

```
k0        = min(W/sw, H/sh)          # scale 1.0 == FIT whole source inside canvas
displayed = (sw*k0*scale.x, sh*k0*scale.y)
centre    = (W/2 + tx*(W/2),  H/2 - ty*(H/2))
```

**`transform` is in half-canvas units and `y` is positive UP.** On 1080x1920, `ty=+0.5`
puts the clip centre at y=480 (upper half), `ty=-0.5` at y=1440.

Consequences worth remembering:

- To fill exactly half the canvas with a `1080x900` source: `scale = 960/900 = 1.06667`,
  `transform.y = +0.5` (top half). It bleeds to 1152 wide and the canvas crops it.
- A frame PNG whose artwork is centred in its own 1080x1920 canvas stays concentric with
  anything sharing its `transform`. Aligning a frame to its content is usually a
  one-value fix, not a resize.
- `crop` lives on the **material**, not the segment. Segments carry `crop: null`.

## Starting a video

`capcutctl new --project NAME --media FILE --scenes 0:6@122.4,6:12,12:18` makes a draft with these
scenes, registers it so CapCut lists it, and prints `contentTrack` — the track your scenes landed on,
which the layout commands need. It starts from an empty timeline (`--blank` makes sure of it). Only where a
draft called "Preset 3" exists, the author's own end card, `new` copies that one and parks its clips
30 seconds after the new scenes. `--from SOURCE` copies an existing
edit instead, with its paths rewritten (see capcut-cli). Files of 1 MB or more are copied as
APFS clones on macOS, as in `localize`, `stage` and `variant`.

New scenes never inherit the template's mask/effect/animation materials. A backdrop segment in
such a draft carries a Blur; cloning it wholesale blurs every scene in the project.

## The layouts are a command, not a judgement call

`capcutctl layout split-screen | circle | full-face | background | screen` writes the exact measured
geometry from `presets/layouts.json` (captured from a verified reference timeline). Do not
hand-compute these numbers again — and do not invent new ones.

| | subject | companion |
|---|---|---|
| `split-screen` | `scale 1.0`, `transform.y -0.1625`, `Split`/line mask `centerY 0.5166666666666667` `rotation 180` → fills the bottom two thirds from y=640 (since 24 Dec 2026; drafts from before run the seam at y=960) | indigo bar, `scale (1.8272246516061672, 0.7521039538453399)`, on the seam |
| `circle` | `scale 0.19`, `transform (-0.5559524128804151, 0.6692708333333334)`, `Circle` mask `height 0.5618028307506959` `centerY -0.04329882358536104` | white ring, `scale 0.2728009828009824`, `transform (-0.5559524128804151, 0.6640625)`, **plus its own circle mask** |
| `full-face` | `scale 1.0`, `transform (0, 0)`, no mask — the unmasked principal clip | — |
| `background` | — | the profile's **clear** room plate (`brand.background.plate`), cover-fit, opaque, no effect, on a track BELOW. **Never a blurred copy of the subject** (2026-10-11: "never ever put the blurry background"). No plate in the profile → no background layer |
| `screen` | — | the rl2 window recording centred inside the indigo frame, with the circle pip (`layout screen`) |

```bash
capcutctl scenes  --project NAME                       # what each scene currently is
capcutctl layout split-screen --project NAME --at 1.5 --track 8
capcutctl layout background   --project NAME           # auto-finds circle+ring scenes
```

The white ring carries a circle mask of its own. Earlier hand-built rings lacked it
and sat about 5px off their avatars; re-running `layout circle` supplies the correct mask.

## Mask coordinates

`centerX`/`centerY` are **half-clip** units with y positive UP — the same convention as
`transform`. `width`/`height` are **full-clip fractions** (circle x-diameter = `width*w`).
Mixing these up puts the split seam in the wrong place.

## Z-order

Higher track index renders in front. `track_render_index` mirrors the track position;
keep `render_index` monotonic with that order so legacy readers agree. Do not reorder
visible layers solely from inherited `render_index` values.

## The layer stack — measured from `reference B`

`reference B` is the reference: it contains every layout (split screen, circle inset,
full face) and the user calls it the masterpiece of the set. Its stack, verified against
the JSON and against the CapCut timeline the author screenshotted:

| track | content | note |
|---|---|---|
| 0 | main — **always empty** | the author calls it "the cover" and never uses it |
| 1 | clear room plate (never a blurred face) | furthest back |
| 2 | screen-recording B-roll | `attribute: 1` (muted) |
| 3 | indigo rect **when it frames the screen recording** | circle-inset scenes only |
| 4 | **the talking head — carries every transition** | gapless, spans the timeline |
| 5 | plates on top: indigo rect in split scenes, white circle ring in circle scenes | absolute front |

**Higher track index renders in front, and the CapCut UI draws the highest index as the
top row.** Track order is the model used by the CLI compositor.

The indigo rect appears at two different heights because it does two different jobs:

- framing the **screen recording** (circle-inset scenes) → *below* the face, `s=(1.05, 0.783582) t=(0, 0)`
- framing the **talking head** (split-screen scenes) → *above* the face, `s=(1.827225, 0.752104) t=(0, -0.603627)`

The author's words: *"the purple cover usually sits at the absolute top … however, in case the scene
is the [circle] talking head, then the purple cover sits in the middle on top of the screen
recording, but under the talking head."* Both halves check out against the JSON.

## Transitions belong to one track

All **9** of reference B's transitions sit on track 4, the talking head. None sit anywhere
else, and none are orphaned. Two rules follow, and `capcutctl polish` now enforces both:

1. **One layer.** A transition affects the composite from its own layer down. Split across
   layers, each wipe fires alone while the others cut straight through it — a B-roll that
   dissolves under a face that jumps.
2. **A clip on both sides.** A transition on a segment with nothing after it on its own
   track is *silently discarded by CapCut on load*. The project is correct on disk and
   wrong the moment it opens. This cost a payoff cue in `reviewed test edit` — 15 written,
   14 survived — and was invisible until the transitions were counted after a re-save.

Reference B achieves (2) by slicing the face at every visible cut **even where the face content
runs straight through**: five of its segments 0.00–8.80 are the same file at the same
geometry, cut only so the transitions have boundaries to live on. `polish` reproduces this
(`sliced` in its result) and the cut is frame-continuous, so nothing moves in the picture.

`doctor` checks: `TRANSITION_ORPHANED` (error), `TRANSITION_OFF_PRINCIPAL` (warn),
`TRANSITION_BELOW_TOP` (warn — a higher track of *moving picture* cutting bare through the
wipe; plates and PNG frames swapping with the layout are expected and exempt).

## Rendered-pixel QA

`capcutctl qa` composites any timeline frame outside CapCut and prints each
segment's on-canvas rect. `capcutctl doctor` validates structure only — it passed clean
on a split that was 900/1020 instead of 960/960 and on a frame 47px off its content.
Numbers first, then look at the frame.

```bash
capcutctl qa --project NAME --times 1.5,6,41.5 --guide 960 --out qa/
```
