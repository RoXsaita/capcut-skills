# Picture and sound review

Use the smallest check that answers the current risk. Ordinary A-roll assembly still
ends with `doctor` and user approval; it does not require a full proxy render.

## While editing

```bash
capcutctl qa --project NAME --times 3,9,15
capcutctl preview --project NAME --out preview.mp4            # add --from 9 --to 15 for a part
```

`qa` writes one frame per time, named by it (`t30.png` for 30s), and draws no guide line unless
you pass `--guide Y` (`--guide 960` is the half line, burned in red). It ends with a
`frames: N in DIR (…)` line naming the files; `--sheet` wraps at min(n, 6) columns. Run `preview` at the default `--fps 6`
(a minute of film takes about 20 seconds, so look at the whole film, not only at a part),
under the heavy lock when the environment sets one (`lockf -k "$CAPCUTCTL_HEAVY_LOCK" capcutctl preview …`).
`PREVIEW_TOO_SLOW` (exit 3) means it would overrun `--max-minutes`: shorten `--from`/`--to`, or, when
export is authorized, watch a non-final native render (`export --no-gate`) instead.

Use timestamped frames for source/action evidence, crops, caption space and camera
rest/peak/return. Use a bounded proxy when the question requires playback, such as a
cut syllable or the time spent waiting for a result. Default previews are 360x640 at
6fps; this is too sparse to approve fast animation. Check that motion in CapCut.

The proxy includes principal-video audio plus audio tracks, with clip volume, speed
and native fade durations. Fades keep their original clip timing when previewing a
subrange; the compositor mix preserves stereo, and volume keyframes count. It does not draw
CapCut's own text (captions), and it does not reproduce native audio effects or every visual
effect. Review audible B-roll in CapCut too.

## Before final delivery

Prefer a CLI-produced grid over repeatedly opening CapCut and manually clicking through
its timeline. When the user explicitly authorizes export, use the native export bridge:

```bash
capcutctl export --project NAME --out final.mp4 --overwrite --grid final-grid.png --times 0,8,15,24
capcutctl export-grid --media final.mp4 --out final-grid.png --times 0,8,15,24
capcutctl check-export --media final.mp4 --project NAME
```

`check-export` measures the rendered file, which the grid cannot do in one look. It checks
for black inside the edit and at either end, stray 1-2 frame flashes and shots, picture
frozen past `density.maxStatic`, late first sound, dead air, integrated loudness, true peak,
and canvas, fps and length against the project. It exits 1 on a FAIL and lists every flagged
time. Pass those times to `export-grid --times` and look before you fix anything.

The export command invokes CapCut's real rendering engine through a macOS UI bridge; it is not a
headless renderer. It waits for its turn and for an unlocked screen, opens CapCut behind the creator's
other apps, and closes the CapCut that it opened. It checks that the right project is open, plays the
film to its end, and keeps the prior output if rendering fails. A failure has a name and says what to
do: do that, never a loop.

Inspect the actual export grid at changed shots and camera rest/peak/return, including the
opening and ending. Check that the pictured prompt, action, price and result match the
spoken words; the text remains readable; split-screen seams and crops are clean; and each
shot has one clear focus. For a browsing montage, show the wider browser and real activity,
then ramp through the search. Hold proof shots long enough to read.

A grid does not prove sound or motion. Check short normal-speed sections of the exported
video when reviewing a ramp, transition, speech seam or SFX hit. Use the house
“Enter / click / select” cue on the actual screen-zoom landing; confirm it is audible under
the voice. Do not substitute a generic whoosh or an intended timeline placement for an
actual audible cue. Recheck only the repaired sections unless a change affects the whole mix.

Deliver the editable project and localized media. Export only when explicitly requested;
“finish/finalise” and edit approval alone are not export requests. Without export permission,
use bounded CLI QA/proxies and reserve native playback for unresolved native-only effects.
Do not open the export dialog speculatively. Report unperformed checks honestly. A clean
`doctor` validates structure, not visual or audio quality.
