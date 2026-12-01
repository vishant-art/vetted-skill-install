# vetted-skill-install

Install someone else's skill safely: quarantine it, scan and read every script, refuse curl-to-shell installers, swap paid APIs for local tools, record what it is for. Includes a scanner script.

A Claude Code skill. It is part of [cosmisk-skills](https://github.com/vishant-art/cosmisk-skills), a set of skills for running Meta ads for D2C brands. The lessons come from Smashed, our performance marketing agency. Published by [Cosmisk](https://cosmisk.com).

## Install

```bash
git clone https://github.com/vishant-art/vetted-skill-install ~/.claude/skills/vetted-skill-install
```

Start a new Claude Code session and the skill loads. To use it in one project only, clone it into that project's `.claude/skills/` folder.

## Inside

- `SKILL.md`: the method and the rules, with the reason for each.
- `scripts/`: helper scripts. Run any of them with `--help` first.

## Use with care

 echo "Read the rules in SKILL.md before letting Claude change a live ad account. Start with dry runs and check every change it reports.";; *) echo "Read the rules in SKILL.md and check what Claude produces before you use it.";; esac ) Example numbers are labelled as examples. Nothing here promises a result.

## Licence

MIT. See [LICENSE](LICENSE).
