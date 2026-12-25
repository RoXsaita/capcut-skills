#!/usr/bin/env python3
"""Validate the skills against themselves and against the CLI they document.

CI used to check that four SKILL.md files and two licence files existed. That caught a
deleted skill and nothing else. Everything that actually went wrong was invisible to it:
the `capcutctl` surface moved (`status`, `--wait-for-close`, `init-spec`, `layout screen`,
the media-origin flags) while the command table did not, and `capcut-cli/SKILL.md`
promised that "everything that writes takes --dry-run" when four writing commands do not.

A skill that names a flag the CLI does not have sends an agent into a parse error. One
that misses a command means the agent hand-writes draft_info.json instead — the single
thing every one of these documents exists to prevent.

So this checks:

  frontmatter   every SKILL.md has a usable name/description, and the name matches its
                directory, because that is how an agent loads it
  files         every file a skill's own "Files" table lists exists
  links         every relative markdown link resolves
  cli parity    every `capcutctl` command and flag written in a code block or code span
                (including inside $( ) and backticks), in the kit's shell scripts and in
                its 'capcutctl …' string literals exists in the CLI's published contract,
                and some command has each option that a skill names without its command
  coverage      every command in the contract is named as `capcutctl <cmd>` somewhere in
                a SKILL.md or references/*.md, or is on UNMENTIONED_OK with the reason
  hygiene       no retired skill name, every reference opens with an H1, and no
                personal home path, hard-coded hex colour, or token listed in
                $CAPCUT_PERSONAL_TOKENS (comma-separated, kept out of git) in a skill
  budget        the happy path stays under HAPPY_PATH_BUDGET lines
  profile       no skill restates a rule the style profile has since replaced

The contract is docs/cli-contract.json of a clone of capcut-editor-cli: $CAPCUTCTL_CLI, or a
folder `capcut-editor-cli` or `cli` beside this one. No copy of it is kept here. There was one,
and each change of the CLI made it old. The CLI runs this file too, in the checks of its own
pull requests: a new command that no skill names, and a command or option that a skill uses and
that goes away, stop there before the merge.

Run:  python3 scripts/validate.py   (exit 1 on any finding, 2 without a clone of the CLI)
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ["capcut-cli", "capcut-editing", "capcut-motion"]
# What an agent reads on the happy path. Every line here is context spent before the first
# edit; the old four-skill set was ~4,600 lines and 37 commits stale.
HAPPY_PATH = ["capcut-editing/SKILL.md", "capcut-cli/SKILL.md",
              "capcut-editing/references/edit-plan.md", "capcut-editing/references/grammar.md"]
HAPPY_PATH_BUDGET = 1200
# Rules that used to live in prose and now contradict the style profile the CLI enforces.
CONTRADICTIONS = [
    (r"hard cuts only", "the profile decides seams (seams.hardCutsByDefault); `build` applies motivated seams"),
    (r"no transition effects,? ever", "the profile decides seams; motivated seams are the house default"),
    (r"captions happen outside capcut", "the profile decides captions (captions.mode: keywords)"),
    (r"no captions(/subtitles)? anywhere", "keyword supers are part of the profile's grammar"),
    (r"preferred: remotion", "footage stays CapCut-native; rendered media is mograph graphics only"),
    (r"`cta-card`\s*\+\s*endcard", "the house CTA is full face + the endcard keyword; cta-card is opt-in only"),
    (r"full captions are not the house style|keyword supers, not captions",
     "word captions are required (one style); keyword supers are emphasis on top"),
    (r"remotion[^|\n]*normal case|normal case[^|\n]*remotion|remotion for the rest",
     "drawn B-roll is native mograph first; Remotion is a last resort"),
]
# Contract commands no skill has to name, and why. Everything else must appear as
# `capcutctl <cmd>` in a SKILL.md or references/*.md, so a new command of the CLI cannot
# pass while the skills never mention it.
UNMENTIONED_OK = {
    "oracle": "dev-only round-trip capture/diff of a disposable project, never a real edit",
    "version": "prints the installed version; `preflight` and `contract` already carry it",
}
# The skills before the 2026-09 merge. An agent told to load one finds nothing.
RETIRED_SKILLS = ["capcut-editing-talking-head", "capcut-editing-screen-recording"]
RETIRED_EXEMPT = {"CONTRIBUTING.md"}  # explains the merge, so it names them on purpose
# The brand comes from the creator's profile, never from a skill. Neutral placeholders a skill
# may still write: the CLI's shipped default profile colours, black and white.
HEX = re.compile(r"(?<![\w&/])#[0-9A-Fa-f]{6}(?![\w-])")
NEUTRAL_HEX = {"#3D3D3D", "#FFB020", "#0B0B14", "#FFFFFF", "#000000"}
# A creator's own handles and brand words never live in this public repo, not even in the
# guard: list them, comma-separated, in $CAPCUT_PERSONAL_TOKENS (shell profile, never git).
PERSONAL_TOKENS_ENV = "CAPCUT_PERSONAL_TOKENS"
PERSONAL = [
    (re.compile(r"/Users/[^/\s`]+"), "a personal home path"),
    *[(re.compile(re.escape(token.strip()), re.I), "a personal token")
      for token in os.environ.get(PERSONAL_TOKENS_ENV, "").split(",") if token.strip()],
]

findings: list[str] = []


def fail(where: str, message: str) -> None:
    findings.append(f"{where}: {message}")


def skill_docs() -> list[Path]:
    """What an agent reads as a skill: each SKILL.md and its references/."""
    return sorted([*ROOT.glob("*/SKILL.md"), *ROOT.glob("*/references/*.md")])


def markdown_files() -> list[Path]:
    return sorted(p for p in ROOT.rglob("*.md") if ".git" not in p.parts)


# --------------------------------------------------------------------------- frontmatter

# Deliberately not a YAML dependency: the frontmatter here is two keys, and a validator
# that needs `pip install` before it can run is a validator nobody runs.
def read_frontmatter(path: Path) -> dict[str, str] | None:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end == -1:
        return None
    block, fields, key = text[4:end], {}, None
    for line in block.split("\n"):
        match = re.match(r"^([a-z][a-z0-9_-]*):\s*(.*)$", line)
        if match:
            key = match.group(1)
            fields[key] = match.group(2).strip()
        elif key and line.strip():
            # A folded scalar (`description: >`) continues on indented lines.
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def check_frontmatter() -> None:
    for skill in SKILLS:
        path = ROOT / skill / "SKILL.md"
        where = f"{skill}/SKILL.md"
        if not path.exists():
            fail(where, "missing")
            continue
        fields = read_frontmatter(path)
        if fields is None:
            fail(where, "no --- frontmatter block")
            continue
        name = fields.get("name", "")
        if name != skill:
            fail(where, f"frontmatter name is {name!r}, but the directory is {skill!r} — "
                        "an agent loads the skill by directory, so these must match")
        description = fields.get("description", "").strip().lstrip(">").strip()
        if len(description) < 40:
            fail(where, "description is missing or too short to route on")
        if len(description) > 1600:
            fail(where, f"description is {len(description)} chars; keep the hub routable")


# -------------------------------------------------------------------------------- files

def check_referenced_files() -> None:
    """Every file a skill's own Files table lists must exist in that skill."""
    for skill in SKILLS:
        path = ROOT / skill / "SKILL.md"
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf-8").split("\n")
        inside = False
        for number, line in enumerate(lines, 1):
            if re.match(r"^##+\s", line):
                # "## Files" in three skills, "## Reference files" in the hub. Match on the
                # word, not one spelling of the heading.
                inside = bool(re.search(r"\bfiles\b", line, re.I))
                continue
            if not inside or not line.startswith("|"):
                continue
            cell = re.match(r"^\|\s*`([^`]+)`\s*\|", line)
            if not cell:
                continue
            target = cell.group(1)
            if not (ROOT / skill / target).exists():
                fail(f"{skill}/SKILL.md:{number}",
                     f"the Files table lists `{target}`, which does not exist")


def check_links() -> None:
    """Relative markdown links must resolve."""
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.split("\n"), 1):
            for target in re.findall(r"\]\(([^)]+)\)", line):
                if target.startswith(("http://", "https://", "#", "mailto:")):
                    continue
                resolved = (path.parent / target.split("#", 1)[0]).resolve()
                if not resolved.exists():
                    fail(f"{path.relative_to(ROOT)}:{number}", f"broken link to {target}")


# --------------------------------------------------------------------------- cli parity

def scan_regions(path: Path):
    """Yield (line number, code text) for every fenced block line and inline code span.

    Prose is excluded on purpose. "`presets/layouts.json` in the capcutctl repo" is a
    sentence, not an invocation, and a validator that reads it as `capcutctl repo` cries
    wolf until someone turns it off.
    """
    fence = False
    pending, start = "", 0
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        line = re.sub(r"^\s*(?:>\s?)+", "", line)
        if line.lstrip().startswith("```"):
            if pending:
                yield start, pending
                pending = ""
            fence = not fence
            continue
        code = line
        if fence:
            if not pending:
                start = number
            pending += code.rstrip().removesuffix("\\") + " "
            if not code.rstrip().endswith("\\"):
                yield start, pending
                pending = ""
        else:
            for span in re.findall(r"`([^`\n]+)`", code):
                yield number, span
    if pending:
        yield start, pending


def cli_contract() -> tuple[dict, Path]:
    """What the CLI can do, as its own clone says it, and the file that says it."""
    clones = [os.environ["CAPCUTCTL_CLI"]] if os.environ.get("CAPCUTCTL_CLI") else [
        ROOT.parent / "capcut-editor-cli", ROOT.parent / "cli"]
    for clone in clones:
        path = Path(clone).expanduser() / "docs" / "cli-contract.json"
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8")), path
    print(f"skills validate: no docs/cli-contract.json in {' or '.join(map(str, clones))}. Run "
          "`git clone https://github.com/RoXsaita/capcut-editor-cli.git ../capcut-editor-cli` here, "
          "or set CAPCUTCTL_CLI to your clone.", file=sys.stderr)
    sys.exit(2)


def check_cli_parity(commands: dict) -> None:
    for path in markdown_files():
        for number, region in scan_regions(path):
            scan_invocations(region, commands, f"{path.relative_to(ROOT)}:{number}")
    # The kit's shell scripts print and run capcutctl lines an agent copies verbatim.
    for path in sorted(ROOT.rglob("*.sh")):
        if ".git" in path.parts:
            continue
        for number, line in shell_lines(path):
            scan_invocations(line, commands, f"{path.relative_to(ROOT)}:{number}")
    # And the kit's TypeScript draws command lines on screen ('capcutctl cut …').
    for path in sorted([*ROOT.glob("capcut-motion/kit/**/*.ts"), *ROOT.glob("capcut-motion/kit/**/*.tsx")]):
        for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            for _, literal in re.findall(r"""(['"`])(capcutctl\s[^'"`\n]*)\1""", line):
                scan_invocations(literal, commands, f"{path.relative_to(ROOT)}:{number}")


def shell_lines(path: Path):
    """Yield (line number, logical line) for a shell script: comments out, `\\` joined."""
    pending, start = "", 0
    for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        if not pending:
            start = number
            if line.lstrip().startswith("#"):
                continue
        pending += line.rstrip().removesuffix("\\") + " "
        if not line.rstrip().endswith("\\"):
            yield start, pending
            pending = ""
    if pending:
        yield start, pending


def _closing_paren(text: str, index: int) -> int | None:
    """Index of the `)` closing a `$(` whose body starts at `index`, honouring quotes."""
    depth, quote = 1, None
    while index < len(text):
        char = text[index]
        if quote == "'":
            quote = None if char == "'" else quote
        elif char == "\\":
            index += 1
        elif char == '"':
            quote = None if quote == '"' else '"'
        elif char == "'" and quote is None:
            quote = "'"
        elif char == "(" and quote is None:
            depth += 1
        elif char == ")" and quote is None:
            depth -= 1
            if depth == 0:
                return index
        index += 1
    return None


def split_substitutions(region: str) -> tuple[str, list[str]]:
    """Lift each `$( … )` and backtick body out of `region`.

    shlex reads `x=$(capcutctl bogus)` as the words `x=$(capcutctl` and `bogus)`, and a quoted
    "$(capcutctl …)" as one word, so neither was ever checked. Each body comes back to be
    scanned on its own, and the region keeps a placeholder word in its place. A `)` inside a
    quoted argument (JSON, a `node -pe` one-liner) does not end the substitution.
    """
    out, bodies, index, quote = [], [], 0, None
    while index < len(region):
        char = region[index]
        if quote == "'":
            quote = None if char == "'" else quote
            out.append(char)
            index += 1
            continue
        if region.startswith("$(", index) and not region.startswith("$((", index):
            end = _closing_paren(region, index + 2)
            if end is None:
                return region, bodies
            bodies.append(region[index + 2:end])
            out.append("_subst_")
            index = end + 1
            continue
        tick = 2 if region.startswith("\\`", index) else 1 if char == "`" else 0
        if tick:
            end = region.find("`", index + tick)
            if end == -1:
                return region, bodies
            bodies.append(region[index + tick:end].removesuffix("\\"))
            out.append("_subst_")
            index = end + 1
            continue
        if char == "\\":
            out.append(region[index:index + 2])
            index += 2
            continue
        if char == '"':
            quote = None if quote == '"' else '"'
        elif char == "'" and quote is None:
            quote = "'"
        out.append(char)
        index += 1
    return "".join(out), bodies


def scan_invocations(region: str, commands: dict, where: str) -> None:
    if not re.search(r"\bcapcutctl\s+[a-z]", region):
        return
    region, bodies = split_substitutions(region)
    for body in bodies:
        scan_invocations(body, commands, where)
    if not re.search(r"\bcapcutctl\s+[a-z]", region):
        return
    lexer = shlex.shlex(region, posix=True, punctuation_chars="|;&")
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError as error:
        fail(where, f"invalid quoted CLI example: {error}")
        return
    for index, token in enumerate(tokens[:-1]):
        if token != "capcutctl" or not re.fullmatch(r"[a-z][a-z0-9-]*", tokens[index + 1]):
            continue
        name = tokens[index + 1]
        rest = []
        for value in tokens[index + 2:]:
            if value == "capcutctl" or set(value) <= set("|;&"):
                break
            rest.append(value)
        entry = commands.get(name)
        if entry is None:
            fail(where, f"`capcutctl {name}` is not a command in the CLI contract")
            continue
        allowed = set(entry["options"])
        subcommands = set(entry.get("subcommands", []))
        # A placeholder (`capcutctl layout …`, `capcutctl trim PROJECT`) is not a claim
        # about a subcommand. Only a real lowercase token is.
        first = rest[0] if rest else ""
        looks_like_subcommand = bool(re.fullmatch(r"[a-z][a-z0-9-]*", first))
        if subcommands and looks_like_subcommand and first not in subcommands:
            fail(where, f"`capcutctl {name} {first}` is not a subcommand of {name} "
                        f"({', '.join(sorted(subcommands))})")
        for flag in re.findall(r"--[a-z][a-z0-9-]*", " ".join(rest)):
            if flag not in allowed:
                fail(where, f"`capcutctl {name}` has no {flag} in the CLI contract")


# Options in the texts that no command has: of other programs, or a second name that `notes` takes.
OTHER_OPTIONS = {"--add", "--cask", "--decision", "--grep", "--help", "--key", "--opaque", "--outstanding", "--take"}


def check_bare_options(commands: dict) -> None:
    """`cut --trim-beat`, without `capcutctl` in front, is a claim too: some command must have the option."""
    known = OTHER_OPTIONS.union(*(entry["options"] for entry in commands.values()))
    for path in skill_docs():
        for number, region in scan_regions(path):
            for flag in re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*", region):
                if flag not in known:
                    fail(f"{path.relative_to(ROOT)}:{number}", f"no command of the CLI has {flag}")


def check_commands_mentioned(commands: dict) -> None:
    """A command no skill names is a command an agent never reaches for."""
    corpus = "\n".join(path.read_text(encoding="utf-8") for path in skill_docs())
    for name in sorted(commands):
        if name in UNMENTIONED_OK:
            continue
        if not re.search(rf"\bcapcutctl\s+{re.escape(name)}(?![\w-])", corpus):
            fail("coverage",
                 f"`capcutctl {name}` is in the CLI contract but no SKILL.md or references/*.md "
                 "names it — document it, or add it to UNMENTIONED_OK in scripts/validate.py "
                 "with the reason")
    for name in sorted(set(UNMENTIONED_OK) - set(commands)):
        fail("scripts/validate.py", f"UNMENTIONED_OK lists `{name}`, which the contract no longer has")


def check_hygiene() -> None:
    """Retired skill names, reference headings, and the creator's brand leaking into a skill."""
    for path in markdown_files():
        relative = path.relative_to(ROOT)
        if str(relative) in RETIRED_EXEMPT:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            for retired in RETIRED_SKILLS:
                if re.search(rf"(?<![\w-]){re.escape(retired)}(?![\w-])", line):
                    fail(f"{relative}:{number}", f"names the retired skill {retired!r}; the "
                                                 "skills are capcut-cli, capcut-editing and capcut-motion")
    for path in sorted(ROOT.glob("*/references/*.md")):
        first = next((line for line in path.read_text(encoding="utf-8").split("\n") if line.strip()), "")
        if not first.startswith("# "):
            fail(str(path.relative_to(ROOT)), "the first line is not a `# ` heading; an agent "
                                              "opening a reference reads its title first")
    for path in skill_docs():
        relative = path.relative_to(ROOT)
        for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            for colour in HEX.findall(line):
                if colour.upper() not in NEUTRAL_HEX:
                    fail(f"{relative}:{number}", f"hard-codes the colour {colour}; colours come "
                                                 "from the profile (`capcutctl profile`, tokens.color)")
            for pattern, what in PERSONAL:
                if pattern.search(line):
                    fail(f"{relative}:{number}", f"contains {what}; the skills are public and "
                                                 "creator-neutral, the brand lives in the profile")


def check_dry_run_claim(guarantee: str) -> None:
    """The claim that broke: "Everything that writes takes --dry-run" was false."""
    for path in markdown_files():
        text = path.read_text(encoding="utf-8")
        for number, line in enumerate(text.split("\n"), 1):
            if re.search(r"every(thing)?\b[^.]*\bwrites\b[^.]*--dry-run", line, re.I):
                fail(f"{path.relative_to(ROOT)}:{number}",
                     "this repeats the false guarantee that everything which writes takes "
                     f"--dry-run. The CLI's actual claim is: {guarantee!r}")


def check_budget() -> None:
    total = 0
    for relative in HAPPY_PATH:
        path = ROOT / relative
        if path.exists():
            total += len(path.read_text(encoding="utf-8").split("\n"))
    if total > HAPPY_PATH_BUDGET:
        fail("happy path", f"{total} lines across {', '.join(HAPPY_PATH)}; the budget is "
                           f"{HAPPY_PATH_BUDGET}. Move detail into a reference an agent opens on demand.")


def check_profile_contradictions() -> None:
    for path in markdown_files():
        if "docs" in path.relative_to(ROOT).parts:
            continue
        for number, line in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
            for pattern, why in CONTRADICTIONS:
                if re.search(pattern, line, re.I):
                    fail(f"{path.relative_to(ROOT)}:{number}", f"contradicts the style profile: {why}")


def main() -> int:
    contract, source = cli_contract()
    if contract.get("contractVersion") != 2:       # another shape: the checks below could pass without a look
        fail(str(source), f"contract version {contract.get('contractVersion')}; this file reads version 2")
    check_budget()
    check_profile_contradictions()
    check_frontmatter()
    check_referenced_files()
    check_links()
    check_cli_parity(contract["commands"])
    check_bare_options(contract["commands"])
    check_commands_mentioned(contract["commands"])
    check_hygiene()
    check_dry_run_claim(contract["dryRun"]["guarantee"])
    if findings:
        print(f"{len(findings)} finding(s):\n", file=sys.stderr)
        for finding in sorted(set(findings)):
            print(f"  {finding}", file=sys.stderr)
        return 1
    print("skills validate: frontmatter, files, links, commands and flags, command coverage, hygiene, "
          f"budget and profile all pass against {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
