# modern-symfony

Agent skill for version-aware Symfony modernisation. It finds the Symfony range a project or bundle must support, then suggests (or applies, on request) the modernisations and deprecation fixes valid for that range. Covers Symfony 5.4 to 8.2.

Companion to [modern-php](https://github.com/garak/modern-php), which handles the PHP language side. Works with Claude Code, claude.ai and any agent that reads `SKILL.md` skills.

## What it does

- **Finds the floor and ceiling.** The floor is the lowest Symfony the code supports, so it caps which APIs are allowed. The ceiling is the highest, so deprecations are fixed up to it. Sources: `symfony/*` constraints in `composer.json`, `extra.symfony.require`, `flex-require`, and installed versions in `composer.lock`.
- **Knows when a fix needs a newer Symfony.** Every deprecation records when its replacement arrived. `#[TaggedIterator]` -> `#[AutowireIterator]` is fine on a 6.4 floor. `Application::add()` -> `addCommand()` is not: the replacement is 7.4. Bundles get version-check patterns instead of code that breaks on their oldest supported version.
- **Tracks per-package floors.** A bundle needing `symfony/console ^7.3` and the rest at `^6.4` gets console features from 7.3 and everything else from 6.4.
- **Uses runtime deprecations first.** `debug:container --deprecations`, the PHPUnit bridge and the profiler give exact findings. The scanner fills the gaps.
- **Scans for candidates.** `skills/modern-symfony/scripts/scan_candidates.py` runs about 200 rules over PHP, YAML, XML, Twig and NEON files, gated by floor and ceiling. Hits are candidates, not findings: the agent reads the code before suggesting anything.
- **Says when not to apply a change.** One reference file per version range, each with notes on what a change ripples into. Examples: `#[MapRequestPayload]` answers 422 where old code may have answered 400, moving routes to attributes changes their order, Scheduler and AssetMapper are decisions, not fixes.
- **Knows bundles from applications.** In a bundle it holds back changes that break users' code (return types on non-final public methods, renamed config keys, `final`) and flags them instead.
- **Flags legacy packages.** SensioFrameworkExtraBundle, doctrine/annotations, SwiftMailer, XML service config.
- **Suggests by default, edits on request.** Asking to fix, modernise or upgrade switches it to apply mode: deprecations first, Rector when the project has it, then hand edits, then lint commands, static analysis and tests where available.
- **Never changes `composer.json`.** Raising the floor is your call. It shows what the bump would unlock.

## Install

Claude Code, as a plugin (recommended, gets updates):

```
/plugin marketplace add garak/modern-symfony
/plugin install modern-symfony@modern-symfony
```

Claude Code, as a plain skill (no plugin):

```bash
git clone https://github.com/garak/modern-symfony /tmp/modern-symfony
cp -r /tmp/modern-symfony/skills/modern-symfony ~/.claude/skills/
```

For a single project, copy it into `.claude/skills/` inside the project instead.

claude.ai: download `modern-symfony.skill` from the [latest release](https://github.com/garak/modern-symfony/releases/latest) and upload it where you manage skills in claude.ai.

Other agents: `npx skills add https://github.com/garak/modern-symfony --skill modern-symfony`.

## Requirements

- Python 3 (standard library only) for the two scripts.
- Optional: a bootable app (`bin/console`) for runtime deprecations, Rector, PHPStan with `phpstan-symfony`, Psalm with the Symfony plugin. The skill uses them when present and works without them.

## Usage

The skill triggers on requests like:

- "We're on 7.4 and want 8.0 next quarter. What do we fix first?"
- "Modernise `src/Controller` for our Symfony version."
- "Fix the deprecations in our bundle. We still support 6.4."
- "Which Symfony features can I use here?"

The scripts also run standalone:

```bash
python3 skills/modern-symfony/scripts/detect_symfony_version.py /path/to/project
python3 skills/modern-symfony/scripts/scan_candidates.py /path/to/project/src /path/to/project/config --min 6.4 --max 8.2
```

Both accept `--json`. Detection prints the scanner flags to use.

## Sources

The version references are built from Symfony's own `UPGRADE-X.Y.md` files and component `CHANGELOG.md` files, 5.0 to 8.2. Where the two disagree on a version, the reference takes the later one. Report anything missing or wrong in an issue.

## Tests

`python3 -m unittest` covers version detection: constraint parsing and the printed range.

`python3 tests/check_rules.py` validates the scanner rules: fields, versions, unique ids, reference links, and a backtracking stress test for every regex.

`evals/` holds five test cases. Run them with `claude plugin eval modern-symfony` once the plugin is installed. Each has a prompt, a small Symfony fixture project and one grader file per check.

## Licence

MIT. See [LICENSE](LICENSE).
