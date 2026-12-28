# A film without a take: `lines` in `edit.json`

Use this when there is no talking head to cut: each voice line is a sound file of its own, and the
pictures were rendered or chosen for it. One plan makes the whole film, so do not write a script that
places clips. A take that was cut has the plan in [edit-plan.md](edit-plan.md).

```bash
capcutctl new --project "My Film" --blank
capcutctl build --project "My Film" --edit edit.json --dry-run   # the film as a short table, nothing is written
capcutctl build --project "My Film" --edit edit.json
```

The guide of the CLI (`docs/guide.md`, "A film from voice lines") has a whole example and every key.

- **Count every time from a voice line**: `"proof"`, `"proof+0.8"`, `"proof+20f"`, `"tail"`. A new
  recording of a line then moves everything after it, and you change one row.
- **Change the plan, not the project.** After a change `build` places its clips again: what somebody
  changed by hand on one of them is lost, and a WARN names it first, also with `--dry-run`. A clip that
  somebody added stays.
- **A picture has no sound here, and it keeps its shape.** What must be heard stands in `lines`,
  `sounds` or `music`. A landscape picture leaves black bars on the main track, and nothing warns:
  look at it with `qa`, and give it a `scale`.
- **The levels are final.** Music that must go down under the voice needs that in its own file.
- **Names count.** The word `face` in the name or in the folder marks the talking head for the gate,
  `ender: …` marks the last clip. Render the follow ending on the film's last picture and on its own
  background: `capcutctl ending --frame last.png --plate wall.png --out ender.mp4`.
- **Another opening** is a copy of the plan with other rows for the first line, in a project of its own.

After that it is a film like any other: `preview`, `gate`, `export`.
