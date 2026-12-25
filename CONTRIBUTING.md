# Contributing

These are agent skills. A change here that documents a CLI flag which does
not exist yet is a bug — land the CLI change in
[capcut-editor-cli](https://github.com/RoXsaita/capcut-editor-cli) first, or
as a pair.

`scripts/validate.py` checks documented `capcutctl` command names and flags against
`docs/cli-contract.json` in a clone of the CLI, its own published surface, and CI runs it on
every pull request. The clone is `../capcut-editor-cli` or `../cli`, or the path in `CAPCUTCTL_CLI`:

```bash
python3 scripts/validate.py
python3 scripts/test_validate.py
```

**A command or option that is new, renamed or taken away, and the text about it, land as a pair:**

1. Give the two branches the same name, and push both before you open the pull requests: the checks of
   each one then read the other branch too. If one came later, run the red check again.
2. Merge the CLI's half first and this one right after it. Between the two merges every other pull
   request in both repositories is red ("no SKILL.md names it", "is not a command"). Do not correct that
   in your own branch: wait for the second half, or take the first one back.
3. Delete both branches.

A branch in a fork is not seen. Open both pull requests and link them; a maintainer pushes the pair to
branches here.

## Ground rules

- One job per pull request. Never force-push `main`.
- Do not add personal media paths, draft titles, transcripts, or QA frames.
- The style targets live in the CLI's `presets/profile.json`. `style.md` is
  provenance; keep measured facts there, and never restate a rule the profile
  owns (the validator rejects the retired ones).
- Extend `capcutctl` for runtime behavior; top-level `scripts/` contains this
  repository's validation checks.

## Install

From the root of this clone, symlink the three skill directories into the agent you use.
This example selects Codex; set `agent_skills` to another agent's skills directory as needed.
Existing installations are skipped so the command cannot nest links inside an installed skill
or overwrite unrelated customizations. Review an existing entry before replacing it.

```bash
agent_skills="${CODEX_HOME:-$HOME/.codex}/skills"
mkdir -p "$agent_skills"
for skill in capcut-cli capcut-editing capcut-motion; do
  if [ -e "$agent_skills/$skill" ] || [ -L "$agent_skills/$skill" ]; then
    printf 'Skipped existing skill: %s\n' "$agent_skills/$skill"
    continue
  fi
  ln -s "$PWD/$skill" "$agent_skills/$skill"
done
```

`capcutctl` itself is the other repo. See its SETUP.md.

## License

By contributing you agree that your work is licensed under the MIT License
in `LICENSE`.
