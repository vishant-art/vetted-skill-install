# vetted-skill-install

Install someone else's skill safely: quarantine it, scan and read every script, refuse curl-to-shell installers, swap paid APIs for local tools, record what it is for. Includes a scanner script.

A Claude Code skill. It is part of [cosmisk-skills](https://github.com/vishant-art/cosmisk-skills), a set of skills for running Meta ads for D2C brands. The lessons come from Smashed, our performance marketing agency. Published by [Cosmisk](https://cosmisk.com).

## Install

```bash
git clone https://github.com/vishant-art/vetted-skill-install ~/.claude/skills/vetted-skill-install
```

Start a new Claude Code session and the skill loads. To use it in one project only, clone it into that project's `.claude/skills/` folder.

## Needs

- Python 3 (standard library only) for the scanner.
- `git` to clone skills into a quarantine folder.
- Ten to twenty minutes per skill to read its scripts. The scanner does not replace reading.

## First run

Scan this skill itself, as practice:

```bash
cd ~/.claude/skills/vetted-skill-install
python3 scripts/vet_skill.py . --code-only --no-urls
```

You see the file list, the licence it found, a count of flags by level, and one line per flagged line. Here the flags are the scanner's own pattern list, which is a good first lesson: a flag means "read this line", not "this is bad". Exit code 1 means there are lines to read. Then in Claude Code, say "vet and install this skill: <GitHub link>".

## Inside

- `SKILL.md`: the method and the rules, with the reason for each.
- `scripts/`: helper scripts. Run any of them with `--help` first.

## Use with care

Read the rules in SKILL.md and check what Claude produces before you use it. Example numbers are labelled as examples. Nothing here promises a result.

## Licence

MIT. See [LICENSE](LICENSE).
