#!/usr/bin/env python3
"""Negative tests for scripts/validate.py.

A validator nobody has watched fail is a validator that passes because it checks nothing.
Each case here reintroduces one of the defects the real repository had, in a throwaway
copy, and asserts the checker reports it.

Needs a clone of capcut-editor-cli, found as validate.py finds it.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from validate import ROOT, cli_contract  # noqa: E402

CASES: list[tuple[str, str]] = []
# Mutations the validator must still accept: a check that cries wolf gets switched off.
PASS_CASES: list[tuple[str, object]] = []


def case(name: str):
    def register(fn):
        CASES.append((name, fn))
        return fn
    return register


def pass_case(name: str):
    def register(fn):
        PASS_CASES.append((name, fn))
        return fn
    return register


def contract_of(repo: Path) -> Path:
    """The command list that a case sees: that of the CLI beside its copy of the repository."""
    return repo.parent / "cli" / "docs" / "cli-contract.json"


def sandbox() -> Path:
    """A copy of the repository, minus git, and of the CLI's command list beside it."""
    temp = Path(tempfile.mkdtemp(prefix="skills-validate-"))
    repo = temp / "repo"
    shutil.copytree(ROOT, repo, ignore=shutil.ignore_patterns(".git", "__pycache__"))
    contract_of(repo).parent.mkdir(parents=True)
    shutil.copy(cli_contract()[1], contract_of(repo))
    return repo


def run(repo: Path, **env: str) -> tuple[int, str]:
    # A developer's own CAPCUTCTL_CLI or personal tokens must not decide a case.
    environ = {key: value for key, value in os.environ.items()
               if key not in ("CAPCUTCTL_CLI", "CAPCUT_PERSONAL_TOKENS")}
    done = subprocess.run([sys.executable, "scripts/validate.py"], cwd=repo,
                          env={**environ, **env}, capture_output=True, text=True, timeout=120)
    return done.returncode, done.stdout + done.stderr


def fence(repo: Path, code: str) -> None:
    with (repo / "README.md").open("a", encoding="utf-8") as handle:
        handle.write(f"\n```bash\n{code}\n```\n")


def change_cli(repo: Path, change, **contract) -> None:
    """The CLI beside the copy, after a change of its commands (or of the contract itself)."""
    data = json.loads(contract_of(repo).read_text(encoding="utf-8"))
    change(data["commands"])
    contract_of(repo).write_text(json.dumps({**data, **contract}), encoding="utf-8")


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"fixture drifted: {old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


@case("a command the CLI does not have")
def _(repo: Path) -> str:
    edit(repo / "capcut-cli" / "SKILL.md",
         "capcutctl profile       #", "capcutctl summarise     #")
    return "not a command in the CLI contract"


@case("a flag the CLI does not have")
def _(repo: Path) -> str:
    edit(repo / "capcut-editing" / "SKILL.md",
         "capcutctl doctor --project NAME\n", "capcutctl doctor --project NAME --repair\n")
    return "has no --repair in the CLI contract"


@case("a layout subcommand that does not exist")
def _(repo: Path) -> str:
    edit(repo / "capcut-editing" / "references" / "edit-plan.md",
         "`capcutctl mograph list`", "`capcutctl layout mosaic`")
    return "is not a subcommand of layout"


@case("an invalid flag on a continued command")
def _(repo: Path) -> str:
    path = repo / "README.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n```bash\ncapcutctl doctor --project NAME \\\n  --repair\n```\n")
    return "has no --repair in the CLI contract"


@case("an invalid command after a shell separator")
def _(repo: Path) -> str:
    path = repo / "README.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n```bash\ncapcutctl projects && capcutctl summarise\n```\n")
    return "not a command in the CLI contract"


@case("an invalid command in a blockquoted code fence")
def _(repo: Path) -> str:
    path = repo / "README.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n> ```bash\n> capcutctl summarise\n> ```\n")
    return "not a command in the CLI contract"


@case("an invalid flag after a quoted shell separator")
def _(repo: Path) -> str:
    path = repo / "README.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n```bash\ncapcutctl doctor --project 'A&B; C # D' --repair\n```\n")
    return "has no --repair in the CLI contract"


@case("the false dry-run guarantee, reintroduced")
def _(repo: Path) -> str:
    edit(repo / "capcut-cli" / "SKILL.md",
         "**`--dry-run` is a guarantee about transactional commands only:**",
         "Everything that writes takes `--dry-run`.\n\n**Also**")
    return "repeats the false guarantee"


@case("frontmatter name that does not match the directory")
def _(repo: Path) -> str:
    edit(repo / "capcut-cli" / "SKILL.md", "name: capcut-cli", "name: capcut-cli-tool")
    return "but the directory is"


@case("a Files table entry pointing at a file that is gone")
def _(repo: Path) -> str:
    (repo / "capcut-editing" / "references" / "pitfalls.md").unlink()
    return "which does not exist"


@case("a broken relative link")
def _(repo: Path) -> str:
    edit(repo / "README.md", "](CONTRIBUTING.md)", "](CONTRIBUTING-GUIDE.md)")
    return "broken link to"


@case("the happy path growing past its budget")
def _(repo: Path) -> str:
    path = repo / "capcut-editing" / "references" / "grammar.md"
    path.write_text(path.read_text(encoding="utf-8") + "\nfiller\n" * 900, encoding="utf-8")
    return "the budget is"


@case("a retired rule that contradicts the style profile")
def _(repo: Path) -> str:
    path = repo / "capcut-editing" / "references" / "pitfalls.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n- Hard cuts only. No captions anywhere.\n")
    return "contradicts the style profile"


@case("a cta-card over the face as the default CTA, or supers instead of captions")
def _(repo: Path) -> str:
    path = repo / "capcut-editing" / "references" / "grammar.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n| CTA | full face | `cta-card` + endcard | select |\n"
                     "- Full captions are not the house style.\n")
    return "the house CTA is full face"


@case("Remotion as the default for drawn B-roll")
def _(repo: Path) -> str:
    path = repo / "capcut-motion" / "references" / "remotion.md"
    with path.open("a", encoding="utf-8") as handle:
        handle.write("\n3. **Remotion for the rest**: collages, a process climbing.\n")
    return "Remotion is a last resort"


@case("$( capcutctl … ) assigned to a variable")
def _(repo: Path) -> str:
    fence(repo, "x=$(capcutctl bogus)")
    return "`capcutctl bogus` is not a command"


@case("a bad subcommand inside a quoted $( … )")
def _(repo: Path) -> str:
    fence(repo, 'tail "$(capcutctl profile wher)/motion-log.jsonl"')
    return "`capcutctl profile wher` is not a subcommand of profile"


@case("a backtick command substitution")
def _(repo: Path) -> str:
    fence(repo, "x=`capcutctl bogus`")
    return "`capcutctl bogus` is not a command"


@case("a kit shell script with a flag the CLI does not have")
def _(repo: Path) -> str:
    script = repo / "capcut-motion" / "kit" / "scripts" / "extra.sh"
    script.write_text("#!/usr/bin/env bash\n# capcutctl add --fine-in-a-comment\n"
                      "capcutctl add --project NAME \\\n  --bogus\n", encoding="utf-8")
    return "`capcutctl add` has no --bogus"


@case("a kit .tsx that draws a command the CLI does not have")
def _(repo: Path) -> str:
    path = repo / "capcut-motion" / "kit" / "examples" / "Extra.tsx"
    path.write_text("export const LINES = [{cmd: 'capcutctl bogus --now'}];\n", encoding="utf-8")
    return "`capcutctl bogus` is not a command"


@case("a new command of the CLI that no skill names")
def _(repo: Path) -> str:
    change_cli(repo, lambda commands: commands.update(frobnicate={"options": []}))
    return "`capcutctl frobnicate` is in the CLI contract but no SKILL.md"


@case("a command that the CLI takes away")
def _(repo: Path) -> str:
    change_cli(repo, lambda commands: commands.pop("gate"))
    return "`capcutctl gate` is not a command in the CLI contract"


@case("an option that the CLI takes away")
def _(repo: Path) -> str:
    change_cli(repo, lambda commands: commands["doctor"]["options"].remove("--project"))
    return "`capcutctl doctor` has no --project in the CLI contract"


@case("an option that the CLI takes away and a skill names without its command")
def _(repo: Path) -> str:
    change_cli(repo, lambda commands: commands["cut"]["options"].remove("--trim-beat"))
    return "no command of the CLI has --trim-beat"


@case("a contract of another shape")
def _(repo: Path) -> str:
    change_cli(repo, lambda commands: None, contractVersion=3)
    return "contract version 3; this file reads version 2"


@case("no clone of the CLI")
def _(repo: Path) -> str:
    contract_of(repo).unlink()
    return "git clone https://github.com/RoXsaita/capcut-editor-cli.git"


@case("a CAPCUTCTL_CLI that is no clone of the CLI")
def _(repo: Path) -> tuple[str, dict[str, str]]:
    return "or set CAPCUTCTL_CLI to your clone", {"CAPCUTCTL_CLI": str(repo)}


@case("an allowlisted command the contract no longer has")
def _(repo: Path) -> str:
    edit(repo / "scripts" / "validate.py", 'UNMENTIONED_OK = {\n',
         'UNMENTIONED_OK = {\n    "gone": "removed upstream",\n')
    return "UNMENTIONED_OK lists `gone`"


@case("a retired skill name")
def _(repo: Path) -> str:
    with (repo / "README.md").open("a", encoding="utf-8") as handle:
        handle.write("\nLoad capcut-editing-talking-head first.\n")
    return "names the retired skill 'capcut-editing-talking-head'"


@case("a reference without an H1")
def _(repo: Path) -> str:
    path = repo / "capcut-editing" / "references" / "pitfalls.md"
    path.write_text("\n\nPitfalls, no heading.\n" + path.read_text(encoding="utf-8"), encoding="utf-8")
    return "the first line is not a `# ` heading"


@case("a hard-coded brand colour in a skill")
def _(repo: Path) -> str:
    with (repo / "capcut-motion" / "SKILL.md").open("a", encoding="utf-8") as handle:
        handle.write("\nUse the indigo `#4040FE` for the card.\n")
    return "hard-codes the colour #4040FE"


@case("a token from CAPCUT_PERSONAL_TOKENS in a reference")
def _(repo: Path) -> tuple[str, dict[str, str]]:
    with (repo / "capcut-editing" / "references" / "style.md").open("a", encoding="utf-8") as handle:
        handle.write("\nThe frame is `ExampleCreator-rect.png`.\n")
    return "contains a personal token", {"CAPCUT_PERSONAL_TOKENS": "nobody, examplecreator"}


@case("a personal home path in a skill")
def _(repo: Path) -> str:
    with (repo / "capcut-cli" / "SKILL.md").open("a", encoding="utf-8") as handle:
        handle.write("\nFonts live in /Users/someone/fonts.\n")
    return "contains a personal home path"


@pass_case("a $( … ) whose quoted argument holds a )")
def _(repo: Path) -> None:
    fence(repo, """tail "$(capcutctl profile where | node -pe 'JSON.parse(require("fs").readFileSync(0)).userDir')/x" """)


@pass_case("an allowlisted command no skill names")
def _(repo: Path) -> None:
    change_cli(repo, lambda commands: commands.update(frobnicate={"options": []}))
    edit(repo / "scripts" / "validate.py", 'UNMENTIONED_OK = {\n',
         'UNMENTIONED_OK = {\n    "frobnicate": "test",\n')


@pass_case("a clone of the CLI under its own name")
def _(repo: Path) -> None:
    (repo.parent / "cli").rename(repo.parent / "capcut-editor-cli")


@pass_case("the retired names in CONTRIBUTING.md, and a neutral placeholder colour")
def _(repo: Path) -> None:
    with (repo / "CONTRIBUTING.md").open("a", encoding="utf-8") as handle:
        handle.write("\ncapcut-editing-screen-recording was merged into capcut-editing.\n")
    with (repo / "capcut-motion" / "SKILL.md").open("a", encoding="utf-8") as handle:
        handle.write("\nFor example `#FFB020` as the accent.\n")


# ------------------------------------------------ capcut-motion/kit/scripts/render-alpha.sh

RENDER_ALPHA = ROOT / "capcut-motion" / "kit" / "scripts" / "render-alpha.sh"


def stub_bin(where: Path, marker: Path) -> Path:
    """npx, capcutctl, ffprobe and lockf that only record they ran: nothing real renders."""
    bin_dir = where / "bin"
    bin_dir.mkdir()
    stubs = {
        # npx remotion render ENTRY COMP OUT ...: mark the call and leave a file at OUT.
        "npx": f'echo "npx $*" >> "{marker}"; touch "$5"\n',
        "capcutctl": f'echo "capcutctl $*" >> "{marker}"\n',
        "ffprobe": "exit 0\n",
        "lockf": f'echo "lockf $1 $2" >> "{marker}"; shift 2; exec "$@"\n',
    }
    for name, body in stubs.items():
        path = bin_dir / name
        path.write_text("#!/usr/bin/env bash\n" + body, encoding="utf-8")
        path.chmod(0o755)
    return bin_dir


def durable_parent() -> Path:
    """The checkout (its root is gitignored), unless it sits where render-alpha.sh refuses
    to write, as a checkout under /tmp does; then the home directory."""
    real = os.path.realpath(ROOT)
    roots = ["/tmp", "/private/tmp", "/var/folders", "/private/var/folders"]
    if os.environ.get("TMPDIR"):
        roots.append(os.environ["TMPDIR"])
    ephemeral = any(real == os.path.realpath(r) or real.startswith(os.path.realpath(r).rstrip("/") + "/")
                    for r in roots)
    ephemeral = ephemeral or any(part in ("scratchpad", ".scratch") for part in real.split(os.sep))
    return Path.home() if ephemeral else ROOT


def render_alpha(out: str, cwd: Path, bin_dir: Path, **env: str) -> tuple[int, str]:
    environ = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", **env}
    done = subprocess.run(["bash", str(RENDER_ALPHA), "src/index.ts", "Shot", out], cwd=cwd,
                          env=environ, capture_output=True, text=True, timeout=60)
    return done.returncode, done.stdout + done.stderr


def kit_main() -> int:
    if not shutil.which("python3"):
        print("skipped     render-alpha.sh cases (python3 is required on PATH)")
        return 0
    failures = 0
    # The durable directory cannot be a mkdtemp() default: that is the system temp root,
    # which the script refuses by design. It only ever holds the stubbed renders and a lock
    # file; the stub executables and the marker live in the temp dir, which is allowed.
    durable = Path(tempfile.mkdtemp(dir=durable_parent(), prefix=".test-durable-"))
    scratch = Path(tempfile.mkdtemp(prefix="skills-kit-"))
    try:
        marker = scratch / "marker.log"
        bin_dir = stub_bin(scratch, marker)
        refused = ["/private/tmp/x/scratchpad/a.mov", "/private/var/folders/ab/T/a.mov",
                   "scratchpad/a.mov", "/tmp/a.mov", str(scratch / "a.mov")]
        for out in refused:
            marker.unlink(missing_ok=True)
            code, output = render_alpha(out, durable, bin_dir)
            created = (durable / out).parent.exists() if not out.startswith("/") else False
            if code != 2 or marker.exists() or created:
                print(f"NOT REFUSED render-alpha.sh {out} (exit {code})\n{output}", file=sys.stderr)
                failures += 1
            else:
                print(f"refused     render-alpha.sh {out}")
        cases = [("renders/a.mov", {}, "npx remotion render"),
                 ("renders/b.mov", {"CAPCUTCTL_HEAVY_LOCK": str(durable / "heavy.lock")}, "lockf -k")]
        for out, env, expected in cases:
            marker.unlink(missing_ok=True)
            code, output = render_alpha(out, durable, bin_dir, **env)
            log = marker.read_text(encoding="utf-8") if marker.exists() else ""
            if code != 0 or expected not in log or "--layer top" not in output:
                print(f"BLOCKED     render-alpha.sh {out} (exit {code})\n{output}{log}", file=sys.stderr)
                failures += 1
            else:
                print(f"rendered    render-alpha.sh {out}")
    finally:
        shutil.rmtree(durable, ignore_errors=True)
        shutil.rmtree(scratch, ignore_errors=True)
    return failures


# ----------------------------------------------- capcut-motion/kit/scripts/sync-profile.sh

SYNC_PROFILE = ROOT / "capcut-motion" / "kit" / "scripts" / "sync-profile.sh"


def sync_profile_main() -> int:
    """A profile naming `../../secret.txt` as a font must not copy it out of the fonts folder."""
    if not shutil.which("node"):
        print("skipped     sync-profile.sh cases (node is required)")
        return 0
    scratch = Path(tempfile.mkdtemp(prefix="skills-sync-profile-"))
    try:
        (scratch / "bin").mkdir()
        (scratch / "mograph" / "fonts").mkdir(parents=True)
        (scratch / "mograph" / "fonts" / "ok.woff2").write_text("font", encoding="utf-8")
        (scratch / "secret.txt").write_text("secret", encoding="utf-8")
        profile = {"tokens": {"font": {"files": {"700": ["ok.woff2", "../../secret.txt"]}}}}
        stub = scratch / "bin" / "capcutctl"
        stub.write_text(f"#!/usr/bin/env bash\necho '{json.dumps(profile)}'\n", encoding="utf-8")
        stub.chmod(0o755)
        project = scratch / "proj"
        environ = {**os.environ, "PATH": f"{scratch / 'bin'}{os.pathsep}{os.environ['PATH']}"}
        done = subprocess.run(["bash", str(SYNC_PROFILE), str(project)], env=environ,
                              capture_output=True, text=True, timeout=60)
        copied = sorted(path.name for path in (project / "public" / "fonts").iterdir()) \
            if (project / "public" / "fonts").exists() else []
        if done.returncode != 0 or copied != ["ok.woff2"] \
                or "skipped unsafe font name" not in done.stderr:
            print(f"NOT GUARDED sync-profile.sh copied {copied} (exit {done.returncode})\n"
                  f"{done.stdout}{done.stderr}", file=sys.stderr)
            return 1
        print("guarded     sync-profile.sh skips ../../secret.txt and copies ok.woff2")
        return 0
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def main() -> int:
    # The unmodified repository must pass, or every case below proves nothing.
    PASS_CASES.insert(0, ("the repository as it is", lambda repo: None))
    failures = kit_main() + sync_profile_main()
    for name, mutate in PASS_CASES:
        repo = sandbox()
        try:
            mutate(repo)
            code, output = run(repo)
            if code != 0:
                print(f"FALSE ALARM {name}\n{output}", file=sys.stderr)
                failures += 1
            else:
                print(f"accepted    {name}")
        finally:
            shutil.rmtree(repo.parent, ignore_errors=True)
    missed = 0
    for name, mutate in CASES:
        repo = sandbox()
        try:
            expected = mutate(repo)
            env: dict[str, str] = {}
            if isinstance(expected, tuple):
                expected, env = expected
            code, output = run(repo, **env)
            if code == 0:
                print(f"NOT CAUGHT  {name}", file=sys.stderr)
                missed += 1
            elif expected not in output:
                print(f"WRONG REASON {name}\n  wanted: {expected}\n  got:\n{output}",
                      file=sys.stderr)
                missed += 1
            else:
                print(f"caught      {name}")
        finally:
            shutil.rmtree(repo.parent, ignore_errors=True)

    print(f"\n{len(CASES) - missed}/{len(CASES)} regressions caught")
    return 1 if failures + missed else 0


if __name__ == "__main__":
    sys.exit(main())
