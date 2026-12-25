# capcut-skills

**Unofficial.** Not affiliated with ByteDance or CapCut. MIT licensed — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

Agent skills for producing production-grade, highly animated CapCut shorts with `capcutctl`.

| Skill | Use it for |
|---|---|
| `capcut-editing` | **Start here.** The whole procedure: style question, A-roll cut and sign-off, shot list, `edit.json`, `build`, `gate`, review, hand-off |
| `capcut-cli` | The rules `capcutctl` enforces. The commands describe themselves: `capcutctl help`, `capcutctl help NAME` |
| `capcut-motion` | Motion design with taste, not templates: the creator's brand from their profile, a style per video type, one idea per video checked against a log; overlay graphics, full-frame scenes and drawn B-roll inserts, all native; the Remotion kit only as a last resort |

Install by symlink into the agent's skills directory; see [the install steps](CONTRIBUTING.md#install).
Set up the CLI with its [SETUP.md](https://github.com/RoXsaita/capcut-editor-cli/blob/main/SETUP.md).

**These skills hold no brand.** A creator's colours, font, rules and per-video-type styles live
in their own profile, `~/.config/capcutctl/profile.json` (`capcutctl profile init` starts one),
merged over the CLI's shipped, brand-neutral `presets/profile.json`. Neither repository stores
it. So the skills can be updated freely, and every creator's videos stay in their own brand.
`capcutctl build` applies the profile and `capcutctl gate` enforces it. Agents check
`capcutctl profile where` before the first write; see `capcut-editing/SKILL.md`.

## Which `capcutctl` these skills describe

The one on the `main` branch of the CLI, which can be newer than its last release. No copy of its command
list is kept here: there was one, and each change of the CLI made it old.

`scripts/validate.py` reads the list in a clone of the CLI (`docs/cli-contract.json`) and checks the
`capcutctl` commands and options in code blocks and inline code against it, including shell continuation
lines, that some command has each option a skill names alone, and that every command is named by a skill.
It does not check the values of options, run the examples or prove what a text says about them. It also
checks skill frontmatter, the files each `Files` table lists, and every relative link. `scripts/test_validate.py` brings back each defect that the checker
exists to catch, and asserts that it is still caught.

CI runs both here. **The CLI runs the first one in the checks of its own pull requests**: a new command
that no skill names, and a command or option that a skill uses and that goes away, stop before the merge.

```bash
# needs a clone of the CLI in ../capcut-editor-cli or ../cli, or its path in CAPCUTCTL_CLI
python3 scripts/validate.py        # exit 1 on any finding
python3 scripts/test_validate.py   # the checker's own regression cases
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Pull requests welcome. Never force-push `main`.
Do not commit live media paths, transcripts, or QA frames.

Companion repo: [`capcut-editor-cli`](https://github.com/RoXsaita/capcut-editor-cli).
A CLI change and the skill that documents it land as a pair; see [CONTRIBUTING.md](CONTRIBUTING.md).
