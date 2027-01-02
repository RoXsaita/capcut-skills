---
name: capcut-editing
description: >
  Edit a talking-head + screen-recording short into a production-grade, highly animated CapCut
  project that is ready to post, with capcutctl. THE skill for any CapCut editing request: the
  first-run style question, the A-roll cut and sign-off, the shot list, writing edit.json (the
  judgement: hook, graphics on words, brands, CTA, music brief), `capcutctl build`, the blocking
  `capcutctl gate`, review and hand-off. The rules that the commands enforce are in capcut-cli.
---

# CapCut editing

The deliverable is a **CapCut project** the user can still drag, not a rendered file. The
CLI does the mechanics; you make the calls a transcript cannot: which take, which order, which
shot proves which sentence, which words deserve a graphic, and what the music should feel like.

**The loop:** cut the face → user signs it off → shot list → `edit.json` → `build` →
`capcutctl captions --project NAME` → fix until `gate` passes → review frames → hand off; a final export checks the film itself (§6).
`build` assembles the whole edit from `shots.json` and `edit.json` in one command. Captions, review and
hand-off are separate steps after it.

## 0. Setup and the one style question

`capcutctl` must be on PATH (see the CLI's SETUP.md; ffmpeg required; Playwright + Chromium for
graphics). Run `capcutctl preflight` once: it checks this Mac, and says what failed in the last week.

The creator's brand, styles and preferences live in **their profile**, outside every repo:
`~/.config/capcutctl/profile.json`, merged over the CLI's shipped, brand-neutral defaults.
Run `capcutctl profile where` first.

- **A user layer exists:** that is their style. Use it; don't ask again.
- **None:** ask **once, before the first write**:
  1. **Set up their profile** — `capcutctl profile init`, then fill `brand`, `tokens.color`,
     `tokens.font` and `styles` with them. [capcut-motion](../capcut-motion/SKILL.md) says what each part is for.
  2. **Measure their own edits** — `capcutctl harvest --profile FILE`, and copy what it measured
     into their profile (or pass `"profile": FILE` in `edit.json` for this video only).
  3. **The neutral defaults** — the shipped profile as it is. Placeholder colours, and the indigo bar of this
     kit's author on the seam (SETUP.md of the CLI recolours it); say so in the hand-off.
  4. **Blank** — `capcutctl new --blank`, and ask what they want before adding graphics or seams.

  The user said not to ask, or nobody can answer: take 3, go on, and say it in the hand-off.

Never apply one creator's brand to another. Don't write a brand into a skill or a repo either.

If they hand over a **reference reel** ("edit it like this"), measure it before you plan:
`capcutctl reference --media reel.mp4 --sheet shots.png --profile-out ref-profile.json`.
Read the pacing numbers and the shot sheet, say in plain words what you would copy, and hold the
edit to it with `gate --profile ref-profile.json`. A lasting recalibration goes in the user profile,
never the CLI's shipped presets. Details: [references/render-qa.md](references/render-qa.md).

## Every session: read the creative log first

`capcutctl notes --project NAME --brief` prints what was already tried and rejected, the accepted
look, the decisions, and what is still owed. Read it before proposing anything, and summarise the
last state in one sentence. When the user rejects something, record it with the reason
(`notes --reject … --why …`); when something lands, record that too (`notes --accept … --why …`).
The log lives outside snapshots, so it survives `restore`, a compaction and a new session.
Without it, the next round proposes the rejected look again.

## Non-negotiables

- **Overlays only.** The main track (CapCut's "cover") stays empty; every clip is on an overlay.
- **Every decision stays a CapCut property.** Import full-frame originals from durable paths;
  crops, zooms, speed and cuts are native (`add` refuses `PREFRAMED_MEDIA` / `EPHEMERAL_MEDIA`).
  The only rendered media are `mograph` graphics and scenes, imported `--generated` with a
  re-render sidecar. Motion design is the one thing that *is* rendered: `capcutctl mograph`
  scenes and templates become `--generated` clips and the edit around them stays native.
  Brand, style and the video's own idea: [capcut-motion](../capcut-motion/SKILL.md).
- **The face is always 1×.** Recut length with `cut`; never speed or trim-stretch the talking head.
- **Never hand-write `draft_info.json`.** If the CLI cannot express an edit, extend the CLI.
- **CapCut open: stage multi-step work** (`capcutctl stage start --project NAME`); otherwise run
  `capcutctl close` yourself before a write (`CLOSE_CANCELLED`: see [capcut-cli](../capcut-cli/SKILL.md)).
  `doctor` error-free before any hand-off.
- **Export only when the user explicitly asks.** "Finish/polish/finalise" means the editable project.

## 1. The talking head — then stop

```bash
capcutctl cut FACE.mp4                                             # table + FACE.aroll.json; --lang CODE when the speech mixes two languages
capcutctl cut FACE.mp4 --keep 0,2-9 --order 0,2,3,4,5,6,7,8,9 --dry-run
capcutctl cut FACE.mp4 --keep 0,2-9 --order 0,2,3,4,5,6,7,8,9 --project NAME
capcutctl scenes --project NAME --transcript                       # read the final script
capcutctl doctor --project NAME
```

Read the whole transcript in story order and decide: which complete take, which instance of a
repeated line (usually the last, if it is also the most complete), false starts (the table marks a
probable one `false start?`: read it, then drop it or keep it), near-duplicates,
and the running order (hook → explanation → proof → payoff → CTA). Boundaries, dead air and seam
repair are arithmetic (gate `seam-silence` measures every seam) — never hand-pick timestamps. Details: [references/aroll.md](references/aroll.md).
**The CTA always goes at the end**, wherever it was said (use `--order`); the follow ending comes after it.
**Content fills the frame by default.** When the face shows together with a screen, use the split. Use the
circle only when a split leaves the screen too small to read, and keep the whole head and some shoulder inside it.
The built-in split gives the recording the top third (y 0–640) and the face the rest. When the creator's rules
ask for equal halves, see [references/broll.md](references/broll.md#equal-halves). The ~80% boxed card on the plate is for a portrait window, zoomed so that the UI reads.
Full face only for the hook, the key line and the CTA, a few seconds each.

**Replace the room before sign-off** when `brand.background` in the profile has a `rule` or a `plate`
(`capcutctl profile show`). The `rule` comes first: when it wants a picture per video, make one yourself, sharp,
from this video's topic or footage, and use it behind the face, behind the graphics and in the ending. Otherwise
composite the talking head onto that exact `plate` on every A-roll, unless the creator opts out for this video.
Follow the framing and matting notes and the `pipeline` file. Keep the derived face 1:1 with the
original and swap it in with
`capcutctl replace-media --project NAME --segments ID --all --file COMP --derived-from ORIGINAL`:
`--all` relinks every clip sharing that material and keeps windows and keyframes. Check a frame
against the plate. No plate in the profile → leave the room as shot. Never blur it (gate `clear-background`).
Without a plate, `layout screen`, `layout background` and build's `warnings[]` say
`no room plate (<reason>): N span(s) over black`: that is the gate's `card-background` FAIL in
advance, so name it in the hand-off.
**The derived face keeps the original's words.** After `replace-media --derived-from ORIGINAL`,
build finds the original's transcript and energy index by provenance, with the offset applied.
Set edit.json `"words"` to the ORIGINAL face's `.whisper` JSON only if build reports
`ANCHOR_NO_WORDS` or `DUCK_NO_SPEECH_INDEX`. Always read build's exit code: `ANCHOR_ORPHANED`, or
a build rolled back, keeps the previous graphics while `gate` still passes.

**Stop and get the cut signed off.** Everything else anchors to it. After sign-off a recut is
cheap — `build` re-anchors every graphic to its words — but a wrong keep-list poisons all of it.
The user said not to ask: go on, and put the lines you kept, dropped and moved in the hand-off.

**Prep before the A-roll exists** builds nothing. Write edit.json with `say` anchors from the
script lines (no `at` seconds, no `shots`), render graphics with `mograph preview` on the real
text, draft the scenes and the music brief, and put open questions in `notes`. Never build into a
placeholder face: `say` without a transcript refuses (`ANCHOR_NO_WORDS`), and `at` is never
re-anchored. Once the take lands, run the normal loop: cut, sign-off, match,
`build --edit`. On `ANCHOR_ORPHANED`, reword the `say` to what Whisper heard.

## 2. The shot list

```bash
capcutctl match --project NAME --screen SCREEN.mp4 --out shots.json   # sentence → moment
```

`shots.json` has one entry per sentence. `match` sets `"decision"` to `place`, `flag` (not sure) or
`none`; `build` takes only `place`. Decide each `flag` yourself, or write an entry by hand. This one is complete:

```json
[ { "id": "s1", "sentence": "what is said here", "decision": "place", "media": "SCREEN.mp4",
    "timeline": { "start": 9, "end": 12 }, "source": { "in": 5, "out": 8 } } ]
```

`timeline` is its place in the edit, `source` the moment in the recording, both in seconds and of the same
length: a shorter `source` plays in slow motion, a longer one faster. The file says the rest: a portrait
window goes into the framed card with the face as the circle, a landscape recording into the split. The card
needs the room plate (`brand.background.plate` in the profile). Without one it stands on black and fails
`card-background`: give the shot its own `ops` with `layout.broll`, which puts it into the split
([broll.md](references/broll.md#an-entry-of-shotsjson)). A clip that you add yourself with `capcutctl add` is not framed yet: run the
`layout broll` line that `add` prints, with the row of the action, then `layout auto`.

To change a shot later, change the file (the `ops` of the entry, where it has them) and run `build` again.
A new shot comes in, a changed one is placed anew, a dropped one goes. Every other shot stays as it stands,
with what was changed on it in CapCut.

`match` needs a take of `rl2`, the screen recorder of this kit's author: it writes a list of the screen's
changes and clicks beside the video. Any other recording gives `MATCH_NO_CHANGES`: search it with
`capcutctl find "WORDS" --media SCREEN.mp4 --shows`, look at the frames, and write the entries by hand.

A weak match means another moment, a still or a graphic; full face is the last resort. The picture must **prove the
words**: verify the verb on before/action/after frames, separate waiting (ramp it) from the action
(readable) and the result (hold it), one focus per shot, and the first 1.5s must show proof.
Details and OCR discipline: [references/broll.md](references/broll.md).

When a line is about something a Claude Code session did ("the agent studied Apple's video"), don't hand-search a long rl2 take: `python3 <capcut-editor-cli repo>/tools/claude_timeline.py --take <take> --grep "words"` returns the take, video time (`vt`) and session of that moment (it also writes `<take>/claude-timeline.jsonl`); seek there, then verify the frame. `*` means the session was likely on screen, a hint, not proof.
On a restarted (multi-part) take the rows also carry `file`, `file_t` and `gap`: seek `file` at
`file_t`, never `vt`; a `gap` row is in no file.
The creator re-records a screen take after the build: conform it, don't rebuild the shots
([broll.md](references/broll.md#replace-a-re-recorded-take)).

## 3. Write `edit.json` — the judgement

```json
{
  "version": 1,
  "shots": "shots.json",
  "graphics": [
    { "template": "slab-super",    "say": "بنيت موقع كامل", "params": { "text": "موقع كامل بدقيقة" } },
    { "template": "slab-super",    "say": "مجاني",          "params": { "text": "مجاني بالكامل" } },
    { "template": "number-pop",    "say": "تسعين",          "params": { "value": 90, "suffix": "%", "label": "أسرع" } },
    { "template": "callout-box",   "at": 21.4,               "params": { "box": [210, 640, 520, 120], "label": "Publish" } }
  ],
  "logos": "auto",
  "endcard": { "text": "KEYWORD" },
  "sound": { "music": { "file": "bed.wav" } }
}
```

Use the profile's `brand.house` pieces (here `slab-super`), else `hook-title` / `keyword-super`.
`endcard` carries the KEYWORD: the word the CTA line asks viewers to comment. The speaker asks for
nothing: leave `endcard` out, and write `"ending": true`, because the gate wants an ending on the last frame.
Never patch its position after the build: the top 290 px sit under the platform's top bar. If a script that
you copied from an earlier video sets the `transform` of `sig-endcard`, delete that line.

- **`say`** anchors a graphic to the words as spoken in the cut (Whisper's spelling; hamza/dots fold).
  It lands the profile's lead frames before the word. Use `occurrence` for the Nth time it is heard.
  `at` is only for things with no word (a callout on a screen moment).
- **Hook:** frame 0 is the built result at its most striking, never the raw input photo or an
  empty starting screen. Something must move after 0s and by `density.hookEventBy` (0.5s in the
  shipped profile): a snap punch, a cut, or a hook super entering early enough. A shot at 0s does
  not count. If the creator names the input, flash it for 0.5–1s in a split, then return to the
  result. More in [references/style.md](references/style.md) ("Structure that works").
- **Claims:** one super of 1–3 words, never the whole sentence, at most one per ~6s. **Numbers:**
  `number-pop`. **Instructions:** `punch` onto the element, or a `callout-box` on a *static* shot
  (never both on one target). Leave rests: not every sentence gets a graphic.
- **Which band is whose:** the captions own y 634 in a split and y 1402 on a full face, about 95 px high.
  Graphics stand above that line, and between y 290 and 1500: the apps cover the rest. The default places do
  this for one line of text. In a split, `number-pop` and a `hook-title` of two lines reach down over the
  captions: give them a full face, or use `slab-super` there.
- **CTA:** the line moved last (`--order`), full face, nothing drawn over the face; the endcard
  carries the keyword in the last 2–4s; the profile's `ending.auto` follow ender comes after.
- **Ending:** the 3-second follow ending comes after the last frame and opens on it. A profile with
  `ending.auto` adds it by itself; the shipped one does not, so write `"ending": true`. `"ending": false` skips it; `"ending": { "pill":
  "…", "badge": "2" }` swaps the copy for one video (a two-parter), and `"plate": "FILE"` gives the card this
  video's own background. `ENDING_PLATE` = the profile wants one from every video. Read the `ending` line that `build`
  prints: "its first frame is not exact" names why (eased keys, masks, effects on the last clip);
  "cut away where it starts" lists the layers that CapCut draws over it (the endcard).
- **Brands:** `"logos": "auto"` pops each brand once, on its first surviving mention; a brand with no
  artwork becomes a text `brand-chip`. A versus video pops both or neither.
- **Music:** a local `file` first. Give the brief (mood, where it opens up) to the creator's own
  music tool, wait for the WAV and pass `file`. `prompt` uses a paid Gemini/Lyria key: only when
  the creator or the profile allows it. Without either, `build` refuses before its first write
  (`MUSIC_BRIEF_REQUIRED` / `NO_API_KEY`, pointing at `sound.music.file`), so nothing is half-built.
  The bed aligns to the graphics and picture changes, ducks under speech, and never moves the picture.

Full schema, every template's params, and defaults: [references/edit-plan.md](references/edit-plan.md).
The grammar behind these choices: [references/grammar.md](references/grammar.md).

## 4. Build, then pass the gate

```bash
capcutctl mograph preview --template number-pop --params '{"value":90,"suffix":"%"}' --out /tmp/n.png   # look first
capcutctl build --project NAME --edit edit.json --dry-run # the plan with its times; no gate
capcutctl close                                          # or `capcutctl stage start --project NAME`, and CapCut stays open
capcutctl build --project NAME --edit edit.json          # exit 1 while the gate fails
capcutctl gate --project NAME                            # re-check on its own at any time
```

`build` applies, in order: reviewed shots → `layout auto` → stress pushes → graphics and
`scenes` on their words with their sounds → logo pops → endcard → follow ending → motivated seams →
music bed → loudness → duck → gate.
Every stage replaces its own output; an unchanged plan on an unchanged cut is a no-op.
`ANCHOR_NO_WORDS` or `DUCK_NO_SPEECH_INDEX` means the take's index is wrong or missing: run `cut`
on that take ([pitfalls](references/pitfalls.md)).

**`build` never writes captions**, so the first gate always FAILs `captions`. Run
`capcutctl captions --project NAME` once after the first build, when the cut is final. **It sends the text of the captions to a small language model** (the creator's own
signed-in `codex` or `claude` command) that corrects typing errors. With
`CAPCUTCTL_CAPTION_TEXT_CHAIN=off` in front of the command, nothing leaves the computer: use it when the
text is private, or when the creator does not want this. After any layout change, run `capcutctl captions --reposition --project NAME`
(the `caption-face` FAIL prints it).
After keyframes that shrink or grow a circle face, run it with `--clamp`, then look at each move: no word
may cross the face, even for a few frames.

The report gives the verdict, then only the rows that are not fine; `--json` has every row. Many rows print
the command that fixes them: put `capcutctl` in front and `--project NAME` behind it where they are missing.
This table has what a row does not say. Fix every **FAIL**, then rebuild.

| Row | What to do |
|---|---|
| `hook` | Something moves after 0s and by 0.5s: a snap punch, a cut, or the hook super anchored early enough. A shot at 0s does not count |
| `proof` / `first-picture` | The result shot at 0s |
| `max-static` | A `punch` or a graphic on the spoken beat inside each stretch; never split a shot just to satisfy the gate. A NOTE is a stretch inside a finished clip: the export is measured |
| `simultaneity` / `entrance-spacing` | Move one graphic to a different word; drop it if the camera already moves |
| `template-repeat` | A different template, or drop the second one |
| `safe-zones` | The row says how many px to move it: `params.center` (or `params.layout`) into the text band |
| `opening-snap` | Start the shot on its final framing: drop the snap keys, and set the clip to the scale and position after the snap |
| `chip-and-logo` | Remove the `brand-chip`: the logo pop already names the brand |
| `same-screen-transitions` / `seam-variety` | Build again (motivated seams). Never decorate an A-roll splice |
| `seam-silence` | Run the `ripple` with the numbers that it prints. A deliberate pause: `--pause SECONDS` on `gate`/`export`. "Not checked": run `cut` on that take, or let the export be measured |
| `seam-words` (warn) | Listen to 1s each side of each time it names; move the cut into the nearest quiet frame, or remove the repeat. A pass is not proof: it misses soft lead-ins, tails clipped by about 30 ms and missing sentences |
| `caption-face` | A FAIL is a word on the face; a warn is a word close to the chin: look at the frame (`qa --captions`). No room under the chin: the face is too big there. Take its zoom out with `capcutctl keyframe --clear --segments ID`, or give the moment a split |
| `layout-filled` | A look belongs to a whole face clip, so a recording that covers only a part of one leaves the rest of the top empty. Cut the face there (`capcutctl split --project NAME --at S --track content`: the track of the face, `capcutctl timeline` names it) and run `layout auto`, or make the recording longer |
| `clear-background` | Never send the user into CapCut for it: `layout background` also repairs CapCut's own canvas blur |
| `captions` | None yet: run `captions`. To redo them, or with two layers: `captions --replace`, never `restore` or a `track.remove` spec |
| `caption-style` | The command it prints keeps text and timing |
| `ending` | After a recut outside `build`, run `capcutctl ending` again. Your own last clip is the ending when it is named `ender: …` |
| `length` (warn) | Over 90s: say so in the hand-off; 45–60s is ideal, 75s fine |

The gate finds things by name. Call face clips `face …`, a screen recording `screen: …` and your own end
card `ender: …`; without a face it says `not checked`.

The final gates below run on the export (`export`, or `gate --xray DIR`) and are measured on the
export itself, not the draft. Speech timing comes from voice-band energy in the export's audio;
Whisper only says which words exist (its word clock stretches over silences and hides a late
start, a gap or a clipped tail). A music bed within 20 dB of the voice can hide a pause:
look at the waveform in `xray window` when the bed is loud.

| FAIL | Fix |
|---|---|
| `first-word` | The first word lands after 0.5s: trim the head of the first clip. The onset needs 250 ms of sustained voice within 12 dB of the speech level, so an opening whoosh or music bed does not count as the first word |
| `speech-gaps` | A silence over 0.7s between words: `capcutctl ripple`. A deliberate pause: `--pause SECONDS` on `export`/`gate` (it covers seams too), and say so in the hand-off |
| `last-word` | The voice is cut at its end: extend the last face clip's tail |
| `export-format` / `export-audio` | Not 1080x1920@30, no audio stream, or silence before the ender: fix the draft or the export settings, re-export |
| `speech` | No transcript of the export: re-run with the X-ray's `--speech` (export does it) |
| `export-loudness` / `loudness-jumps` | Integrated loudness outside -14 ±2.5 LUFS (`final.loudnessTolerance`): `capcutctl loudness --project NAME`, then re-export. A step over 6 LU in 1s is one segment much louder than its neighbour |
| `xray:video.frozen` / `xray:video.opens_black` | The picture stuck past `maxStatic`, or a black open: check the frames with `xray window` first; a real one is a media or seam bug. A single repeated frame (`video.stutter`) is only a NOTE |
| `review` | Gemini blockers not yet verified, or accepted ones still in the export (§6) |

**WARN** rows are not blockers: in the hand-off, every WARN by name; NOTEs as one line. Gate
`parked-tail` (clips parked past the end) is a WARN; `meta-restored`, `mograph-import` and
`unseen-layers` are NOTEs, and an export X-ray (`gate --xray`) clears the last two, and each NOTE about
a finished clip. It clears nothing when it is of another project, was made without `--project`, or is older
than the draft.
`export` judges with the profile and style the build recorded (`--profile`/`--style` override).
`EXPORT_TAIL_PAST_CONTENT` (the draft runs past the edit's end): remove the parked clips with a
`track.remove` or `segment.remove` spec, then `timeline.set` to the edit's length, and export again.

### The creator's rulebook: a note is given once

`gate` and `export` also run the creator's own rulebook (`capcutctl profile where` shows the
user dir; the file is `rulebook.json` there, shape in the CLI's `presets/rulebook.template.json`).
Its rows are `rule:*` and `eye:*`:

- `rule:forbidden-text` FAIL: a private term (email, phone, a family name) is in a draft text
  or the export's speech. Remove it or re-cut the footage. Never cover it with a blur unless the
  creator asked for one.
- `rule:<id>` FAIL: one of the creator's own checks failed (for example a spelling gate or an
  every-frame scan). Read its message and fix the cause. A check that could not run also FAILs:
  make it run, never skip it.
- `rule:<id>` NOTE "export check": it runs on `export` or `gate --xray DIR`, not on a draft gate.
- `eye:*` lines are the notes code cannot judge. Check each one before the hand-off and say
  in the hand-off that you did.

When the creator gives a new note, turn it into a rule the same day: a `forbiddenText` term,
a check command, or an `eye` line, and one case in `evals/cases.json` (known input, expected
result). `capcutctl evals --record` must pass after any change to the pipeline, and its
score history shows if an old note came back.

## 5. Review and hand off

```bash
capcutctl qa --project NAME --times 0.4,3.2,9.8 --sheet        # hook, each graphic's hold, each punch
capcutctl preview --project NAME --out /tmp/film.mp4            # the whole film: about 20 s for a minute of it
capcutctl doctor --project NAME
```

On every image inspection, including targeted checks, review the whole frame: lines and borders,
caption presence and readability, positioning, alignment, spacing, crops, geometry, overlaps,
and consistency with adjacent shots and the creator's brand. Graphics must read at phone size,
clear the face and relevant UI, and support the spoken point. Fix concrete issues systematically
within the requested edit, then inspect the complete updated frame again.

Apply the brand to the layout elements the profile's `brand.rules` assign it to (frames, dividers,
captions). A frame around the watched video must follow its position and resize with it, keeping
consistent spacing throughout the motion.

**Before the first hand-off, check the two things the gate cannot**: a miss in either one costs the
creator a full review round. When `seam-silence` says `not checked`, measure that seam
by energy yourself.

1. **Every hit on its frame.** For each SFX, find the frame its event happens (frame-diff the
   render or the source: the dialog changes, the number lands, the lid shuts) and put the sound
   there. A click goes on the frame the UI reacts, not at the shot start; every graphic beat that
   moves (a tag landing) gets its sound. Polish places click and typing sounds only from the rl2
   trace (`click`, `typing_burst`): dictated prompts and empty traces get nothing. For every
   visible typed command, Enter or click with no `polish:click`/`polish:type` cue, find the frame,
   run `capcutctl sfx --project NAME --sound click --cues AT:DUR --dry-run` (`typing`, `click` or
   `enter`), then the same without `--dry-run`. `click`, `enter`, `pop` and `impact` always work;
   `typing` needs the recording in CapCut's own cache.
   Word swaps and local sounds use `capcutctl sfx --project NAME --file PATH --cues AT[:DUR]`,
   never an alpha-0 video carrier or a cloned segment; `add` refuses audio files (`ADD_AUDIO`)
   and points here. Overlapping cues take the next lane (`sfx-keys-2`…); exact repeats are
   skipped as `SFX_DUPLICATE`.
2. **Captions on the frames.** `capcutctl qa --project NAME --times … --captions` draws each word where it
   will stand. Look at one frame of each graphic and each layout: `gate` does not see a graphic on a word.
   CapCut draws the words itself, so its own look can differ a little.

Then look for the review rules the gate does not check either:

- the top third of a split is never empty or black (gate `layout-filled` catches an empty one; look for
  one that is filled but reads black);
- never blur a device screen the viewer must read (a deliberate tease blur is the exception);
- process videos use full-size, readable screens;
- a named input is flashed for 0.5–1s.

You worked on a stage (`stage start`): `capcutctl close`, then `capcutctl stage commit --project NAME`, or the
creator opens the old draft. Check the opening and one dense section with sound. Then tell the user, in this order:

1. The project name, and that it is ready in CapCut.
2. The gate verdict, with the rulebook's `eye` lines checked: every WARN by name (a `not checked` row above all; missing SFX); NOTEs as
   one line (`mograph-import` until the Mac checklist in the CLI's `docs/mograph.md` has passed,
   `unseen-layers`); every `SKIPPED <stage>` line build printed, and any review WARN
   (`REVIEW_ROUNDS_EXHAUSTED`, `REVIEW_DISCARDED_AGAIN`).
3. What you could not check (sound in native effects, motion easing at full speed), and each choice that
   you made because nobody could be asked: the style, the cut, the ending.
4. Ask how many minutes of manual fixing it took, and record it — the target is under ten.

**Any rendered file** — an authorized export, or one the user supplies — gets an X-ray:
`capcutctl xray scan FILE --project NAME --speech` (or `export --xray DIR` at export time). It
measures every frame and sample of the render and reads every caption, against the draft and the
profile: PASS / FAIL / UNKNOWN / NOT CHECKED, exit 1 on FAIL. Read `score.txt`, then look at the
queue's windows with `xray window` (exact frames) before calling anything a defect, and fold it into
the gate with `gate --project NAME --xray DIR`. Every UNKNOWN and NOT CHECKED goes in the hand-off.
How to read it, what each verdict means, the measured catch rates and blind spots:
[references/render-qa.md](references/render-qa.md). `check-export` is the quick summary.

## 6. Final export: the checks of the film, and Gemini where the creator wants it

A final export (only when the user asks for one) is the last loop, and `export` runs it without
being told: **edit → export → checks → fix → re-export**. A Gemini review comes after the checks
only where the creator switched it on: `--gemini` for one export, or `"final": {"gemini": true}` in
their own profile.

```bash
capcutctl export --project NAME --out final.mp4 [--script script.txt] [--review-copy]   # exit 1 until it all passes
capcutctl review-video --decide final.review/round-1/review.json --issue G3 --verdict reject --reason "…"
capcutctl gate --project NAME --xray final.xray --review final.review/round-1/review.json
```

`export` does the CapCut part alone, behind the creator's other apps: they can go on working. Call it
once, as a background command: no loop around it, no `sleep`, no `caffeinate`. It checks the media and
the disk, then waits up to `--wait` seconds (900) for another export, a locked screen, a screen recording
and an open CapCut; it says on stderr what it waits for. **Any open CapCut makes it wait, also one that
nobody uses**: when the creator is not editing in it, run `capcutctl close` first. It repeats what CapCut
did not react to, and ends only the CapCut that it opened.

- Exit 0: done. Exit 1: exported, the gate fails; fix the rows.
- Exit 2: stopped. The message names the fix (`EXPORT_MEDIA_*`: the command to run). Do that, then
  export again once.
- Exit 3: not now, and nothing is wrong with the edit. The message names what is in the way.
  `EXPORT_CAPCUT_IN_USE`: `capcutctl close`, then the same export. Anything else: the same export later.
- Exit 6: the same export gives the same answer. `EXPORT_BLOCKED`: a rulebook check refused the film,
  so fix the edit. `EXPORT_NOT_OFFERED`, `EXPORT_WINDOW_IN_WAY`: CapCut shows a window that only the
  creator can answer, so tell them what it says.

A film called `capcutctl-unchecked-….mp4` has not passed its checks: never hand it on.

`--review-copy` adds a small `final-720p.mp4` to send for review.

1. `export` plays the film to its end and, beside that, runs the creator's rulebook checks that can stop
   a film. One that refuses ends the export with exit 6: the film is kept as `final.BLOCKED.mp4`, and
   there is no X-ray. Then the X-ray with its own transcript (`final.xray/`) measures the film while the
   other rulebook checks read it, and the gate puts the answers together. A FAIL there is exit 1: fix
   (tables above), re-export. Gemini never sees a failing export.
2. With Gemini on, `export` then runs `review-video`: Gemini (the free web app in the creator's
   own signed-in Chrome, driven through Claude in Chrome; Chrome comes to the front for about a
   minute) watches a proxy with sound and returns JSON into `final.review/round-N/`.
3. **Gemini is a second opinion, not ground truth.** A review is discarded automatically unless
   Gemini proves it heard the sound: its quote of the first spoken sentence must match the
   transcript (words ≥0.6) and cover it (≥0.75; a model reading captions off a muted copy
   scored 0.5), and its audio-only answer (music in the last 2s) must match the draft. A
   discarded review is retried and does not use a round; after two discards it hands off. For every issue, open its evidence
   (`evidence/G*-frames.png`, `-audio.wav`; `xray window` for exact frames) and decide it with
   `--verdict accept|reject --reason "one line"`. Reject what is wrong, vague, not in the frames,
   or against the approved script or the creator's style (`notes`, the profile). Never act on an
   undecided issue.
4. Fix only accepted issues, then re-export: that is round 2. Only accepted **blockers** block
   (`gate --review`); the rest is advice.
5. After two rounds `review-video` refuses (`REVIEW_ROUNDS_EXHAUSTED`): hand off with the remaining
   notes and the accepted/rejected log (`review.json`). Never loop on a score. `--reset-rounds`
   only for a genuinely new edit.

If the review cannot run (login wall, Claude in Chrome not connected, usage limit, timeout), the
export fails by name: say so, never fall back to a paid API. **Never the Gemini API**: the
review is the gemini.google.com page in the creator's own Chrome, and the headless driver runs
with every API key stripped from its environment. In the hand-off, give the gate
verdict, the Gemini model and round, and each issue with its verdict and reason.

**For anything that will be published, get a fresh-eyes critique before hand-off.** Give a
sub-agent with no context the grid or contact sheet, the `check-export` report, the creative log
and any reference sheet. Brief it to find problems, not to praise: a verdict, then ranked problems
with timecodes and evidence, then the five fixes to do first. You stop seeing your own edit; a
reader with no context still sees a payoff line cut short or text too small to read at phone size.

**Hook or trial variants:** `capcutctl variant --project NAME --hooks hooks.json --hook b --dry-run`,
then the same without `--dry-run`. Never hand-duplicate a project.

**Revisions.** For a note like "change only X", snapshot, make the change, then prove its scope
before saying it is done: `capcutctl diff --project NAME --snapshot LABEL --allow SEGMENT-ID,track:NAME`.
It exits 1 and names every change outside that scope, including a reframe, keyframe, speed or
caption change on a clip that did not move. An intended change goes into `--allow`; never treat
exit 1 as noise. Record rejections in `notes` as they come.
After CapCut has opened or saved the draft, read [pitfalls.md](references/pitfalls.md#after-capcut-has-opened-or-saved-the-draft)
before the next write: keep the creator's edits, repair what the save did.

## Reference files

| File | Use it for |
|---|---|
| `references/edit-plan.md` | The `edit.json` schema, template catalogue and parameters, defaults |
| `references/film-plan.md` | A film without a take: voice lines and finished pictures, one `edit.json` with `lines` |
| `references/grammar.md` | Motion grammar: what each beat gets, density, rest, the never-list |
| `references/aroll.md` | Talking-head judgement, the acoustic boundary rules, escalation |
| `references/aroll-indexing.md` | The three indexes and the linter's calibration — when diagnosing a seam |
| `references/broll.md` | Shot evidence, `find`/`match`/`verify-shots`, OCR discipline, framing and bbox rules |
| `../capcut-motion/SKILL.md` | Motion design: brand from the profile, a style per video type, one idea per video; overlay graphics, full-frame scenes, drawn B-roll |
| `references/render-qa.md` | `check-export` thresholds, reference reels, scoped revisions with `diff --allow`, the creative log |
| `references/preview-loop.md` | Frame/proxy review, export permission, the native export bridge |
| `references/capcut-format.md` | The draft format, mirrors, geometry and layer stack |
| `references/pitfalls.md` | Traps already hit. Read before a first edit |
| `references/style.md` | Where the house style came from (provenance); the targets live in the profile |
| `references/project-state.md` | Reading current drafts, caches and decisions that must not be undone |
