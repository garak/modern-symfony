---
name: modern-symfony
description: |
  Version-aware modern Symfony guidance. Detects the Symfony version range a project or bundle must support (composer.json constraints, extra.symfony.require, composer.lock) and suggests, or applies on request, the modernisations and deprecation fixes valid for that range (Symfony 5.4 to 8.2): attributes instead of annotations and YAML wiring, #[AsCommand] and invokable commands, #[MapRequestPayload] and #[MapEntity], #[Autowire] and #[AutowireIterator], authenticators and password hashers, Clock, Scheduler, AssetMapper, ObjectMapper, and the deprecations to clear before the next major.
  Use it whenever the user asks to modernise, refactor, clean up, upgrade or review Symfony code, asks which Symfony features they can use, wants to fix Symfony deprecations, plans a Symfony minor or major upgrade (5.4 to 6.4, 6.4 to 7.4, 7.4 to 8.x), mentions Rector Symfony sets or the deprecation log, or maintains a bundle supporting several Symfony versions. Also use it before writing substantial new code in a Symfony project, to check which APIs the floor allows.
  Not for PHP language features alone (use modern-php), Doctrine ORM, API Platform, Twig syntax, or front-end code.
---

# Modern Symfony

Two numbers drive everything:

- **Floor**: the lowest Symfony version the code must run on. For an application,
  the installed minor (`composer.lock`). For a bundle, the lowest bound of its
  `symfony/*` constraints (`^6.4|^7.0|^8.0` -> 6.4). New APIs must exist at the floor,
  or the code breaks on the oldest supported version.
- **Ceiling**: the newest Symfony the project allows. Deprecations up to the ceiling
  matter: the code runs there, and the next major removes them.

Features go up to the floor. Deprecation fixes go up to the ceiling.

The Symfony twist: a deprecation fix is a switch to a **replacement API**, and that
replacement has its own "since" version. An app on 7.4 can always apply it. A bundle
supporting 6.4 to 8.x cannot use a 7.3 replacement unconditionally: it needs version
checks (see `references/bundles.md`) or a higher floor. Every deprecation in the
references records when its replacement arrived. Suggesting a replacement newer than
the floor, without saying so, is the one mistake this skill exists to prevent.

Symfony releases: x.4 and (x+1).0 ship together with the same features; (x+1).0 only
drops the deprecated code. So "clear every deprecation on x.4" is the whole major
upgrade checklist.

## Step 1: Detect the version range

```sh
python3 <skill-dir>/scripts/detect_symfony_version.py <project-root>
```

It prints floor, ceiling, next major, per-package floors, the PHP constraint, every
source it found, legacy packages (SensioFrameworkExtraBundle, doctrine/annotations,
SwiftMailer), XML service/routing config, QA tools, container deprecation logs, and
the flags for the scanner.

- **Application vs bundle.** `type: symfony-bundle` or `library` is a bundle: public API
  changes (signatures, removed getters, `final`, renamed services or config keys) are
  BC breaks for its users. Flag them as such. For an application they are internal
  refactors. `require-dev` constraints of a bundle only drive its tests, not the floor.
- **Per-package floors.** A bundle may need `symfony/console ^7.3` and the rest `^6.4`.
  The script lists these and passes them to the scanner with `--pkg`. Gate each
  suggestion on the floor of the package that provides it.
- **Mixed installed minors** (warning): usually a missing `extra.symfony.require` or a
  package held back. Report it; the lowest installed minor is the floor.
- **Not a Symfony project** (warning: only transitive `symfony/*`): say the skill has
  little to add and use modern-php for the PHP side.
- **PHP.** Symfony sets a PHP floor of its own (5.4: 7.2.5, 6.0: 8.0.2, 6.1+: 8.1,
  7.x: 8.2, 8.x: 8.4). PHP syntax is modern-php's job: if that skill is available, use it
  for language-level changes, and keep this report to Symfony APIs.
- Floor below 5.4: treat it as an upgrade project. Get to 5.4 with Symfony's own
  `UPGRADE-5.x.md` files first; the references here start at 5.x.

Never change `require`, `extra.symfony.require` or `composer.lock` yourself. Raising the
floor is a product decision: suggest it, with what it would unlock, and let the user
decide. Same for adding packages (`symfony/clock`, `symfony/scheduler`, ...).

## Step 2: Pick the mode

- **Suggest (default).** "What can we modernise", "review", "audit", "are we ready for
  8.0": report only, no edits.
- **Apply.** The user says fix, modernise, apply, refactor, upgrade, or names a change
  ("move the routes to attributes"): edit, scoped to what they named. For "the whole
  project", work in batches (Step 5).
- **Writing new code.** Run only the detection, then write code using what the floor
  allows (read the reference for the floor version if unsure). No scan, no report.

## Step 3: Gather candidates

Use every source available, most reliable first:

1. **Runtime deprecations**, when the app can boot. They are exact, the scanner is not.
   - `php bin/console debug:container --deprecations` (container build deprecations,
     also in `var/cache/dev/*Deprecations.log`, which detection lists).
   - The test suite with `symfony/phpunit-bridge` (deprecation summary at the end), or
     PHPUnit 10+ with `displayDetailsOnTestsThatTriggerDeprecations`.
   - The profiler's Logs panel, deprecation channel, for web requests.
   A runtime deprecation is a finding, not a candidate. It still needs the replacement
   checked against the floor.
2. **The scanner:**
   ```sh
   python3 <skill-dir>/scripts/scan_candidates.py <paths...> <flags from step 1> [--unlock <next>]
   ```
   Scans PHP, YAML, XML, Twig and NEON files under the given paths (usually `src/`,
   `config/`, `templates/`, `tests/`). Options: `--only feature|deprecation`,
   `--rules id,id`, `--limit N`, `--json`, and `--unlock X.Y` to also list features
   up to X.Y for the "if you raise the floor" section.
   Tags: `[replacement since X.Y]` means the fix needs a higher floor or conditional
   code. `[removed in X.0: broken at the floor]` means the code is already dead or
   failing. `[needs X.Y]` marks unlockable features.
   Hits are regex candidates, not findings. The scanner can't see service wiring,
   which interfaces a class really implements via a parent, or what a YAML key means
   in context. Read the code.
3. **Static analysis**, when installed: PHPStan with `phpstan/phpstan-symfony` and
   `phpstan-deprecation-rules`, or Psalm with the Symfony plugin. They catch calls to
   deprecated methods that regexes miss.

## Step 4: Verify against the references

Each rule names its reference file. Read the references for the versions with hits,
and only those:

| File | Covers |
|---|---|
| `references/symfony-5.md` | 5.0 to 5.4: authenticators, password hashers, `#[Route]`, `#[AsCommand]`, `#[AsEventListener]`, removals in 6.0, legacy migrations (annotations, SwiftMailer, SensioFrameworkExtraBundle) |
| `references/symfony-6.md` | 6.0 to 6.4: `#[MapEntity]`, `#[IsGranted]`, `#[MapRequestPayload]`, `#[Autowire]` family, Clock, Scheduler, AssetMapper, removals in 7.0 |
| `references/symfony-7.0-7.2.md` | 7.0 to 7.2: `#[TaggedIterator]` deprecation, `#[MapUploadedFile]`, `#[IsCsrfTokenValid]`, `#[AsMessage]` |
| `references/symfony-7.3.md` | invokable commands, ObjectMapper, JsonStreamer, voter `Vote`, constraint named arguments |
| `references/symfony-7.4.md` | the LTS: `#[MapInput]`, XML config deprecation, the 8.0 checklist |
| `references/symfony-8.0.md` | PHP 8.4 floor, what 8.0 removed, behaviour changes |
| `references/symfony-8.1.md` | ConsoleBundle, method-based commands, 8.1 deprecations |
| `references/symfony-8.2.md` | 8.2 features and behaviour changes on a minor upgrade |
| `references/bundles.md` | supporting several Symfony majors: version checks, BC rules, CI matrix |
| `references/tooling.md` | Rector Symfony sets, deprecation logs, PHPUnit bridge, recipes, upgrade order |

Each reference has a keep/drop rubric. Apply it to every candidate and drop those that
fail. The common traps: `#[MapRequestPayload]` validates and returns 422 where the old
code may have returned 400 or silently accepted. Moving routes from YAML to attributes
changes import order and route priority. `#[AsEventListener]` and an
`EventSubscriberInterface` on the same class register twice. Constraint and serializer
attributes on entities change what `doctrine:mapping` and the validator see together:
move one class fully, not half. Removing a `services.yaml` entry for an attribute is
only safe once the attribute does the same wiring (tags, arguments, priority).

If something in a reference looks wrong for the project's version, check the linked
`UPGRADE-X.Y.md` or the component `CHANGELOG.md` before acting on it.

## Report format (suggest mode)

Group by priority, not by version. Merge many hits of one rule into a line with a
count and a few locations.

```markdown
## Symfony target
Floor 6.4, ceiling 7.4 (bundle, `^6.4|^7.0`). Next major: 8.0. PHP ^8.1.

## Deprecations to fix
- **`eraseCredentials()`** (deprecated 7.3, removed from the interface in 8.0):
  `src/Security/User.php:88`. Keep the method while 6.4 is supported, mark it
  `#[\Deprecated]`, and move the password wiping to `__serialize()`. Safe on 6.4 to 8.x.
- **`#[TaggedIterator]` -> `#[AutowireIterator]`** (deprecated 7.1): 3 sites. Replacement
  since 6.4, so it works at the floor. Safe.
- **`Application::add()` -> `addCommand()`** (deprecated 7.4): `src/Console/Runner.php:31`.
  Replacement since 7.4, above the 6.4 floor: needs a `method_exists()` check or floor 7.4.

## Worth doing
- **Routes in YAML -> `#[Route]`** (5.2): 14 routes in `config/routes/admin.yaml`. Safe; check priorities.

## Optional / style
- **`EventSubscriberInterface` -> `#[AsEventListener]`** (5.3): 4 subscribers.

## Needs a decision
- **Webpack Encore -> AssetMapper** (6.3): drops the Node build, changes the asset pipeline.

## If you raise the floor to 7.3 / 7.4
One or two lines on what it would unlock in *this* code. Skip if nothing meaningful.
```

Each item: what, where (`file:line`), why it's better, risk (safe / behaviour change /
BC break), and for deprecations whether the replacement exists at the floor. Then say
what you'd do next, and offer to apply.

## Step 5: Apply

1. **Order.** Deprecations first (oldest deprecation first: they are removed soonest),
   then features by value. Style changes last, or not at all unless asked. For a major
   upgrade, follow `references/tooling.md`: clear deprecations on x.4, then bump.
2. **Use Rector when the project has it** (`vendor/bin/rector`). Its Symfony sets cover
   annotations to attributes, renamed classes and many signature changes:
   - With a `rector.php`: `vendor/bin/rector process <paths> --dry-run`, review the diff
     against the rubric, then run without `--dry-run`.
   - Without one, write a temporary config outside the project (scratch dir):
     ```php
     <?php
     use Rector\Config\RectorConfig;
     return RectorConfig::configure()
         ->withPaths([__DIR__ . '/path/to/src'])   // absolute project paths
         ->withComposerBased(symfony: true)         // Symfony sets matching composer.json
         ->withAttributesSets(symfony: true);       // annotations -> attributes
     ```
     and run `vendor/bin/rector process --config <tmp>/rector.php --dry-run`.
   - Rector's Symfony sets follow the *installed* version, not a bundle's floor. For a
     bundle, reject changes that need more than the floor.
   - If Rector isn't installed, edit by hand. For a large migration, mention that
     `composer require --dev rector/rector` would help. Don't add it without asking.
3. **Hand edits:** one rule at a time, one class at a time, matching the project's style
   (attribute placement, `final`, constructor promotion). When moving wiring from
   `services.yaml` to attributes, remove the YAML entry in the same change and keep
   anything the attribute can't express.
4. **Bundles above the floor:** use the patterns in `references/bundles.md`
   (`method_exists`, `class_exists`, `InstalledVersions::satisfies`). Keep both paths
   tested, and leave a comment naming the version that lets you delete the old one.
5. **Verify.** Use what's available, cheapest first:
   - `php -l` on changed PHP files; `php bin/console lint:container`, `lint:yaml config`,
     `lint:twig templates`, `debug:router` (for route moves), `cache:clear`.
   - `debug:container --deprecations` again: the count should drop.
   - PHPStan/Psalm at the project's configured level.
   - The test suite. For a bundle, at the floor and the ceiling if CI has a matrix
     (`composer update --prefer-lowest` for the floor).
   - If nothing can run (no PHP, no vendor), say so plainly in the summary.
6. **Summarise** what changed by rule, what you skipped and why (replacement above the
   floor, BC break in a bundle, needs a decision), and what verification ran.

Don't touch `vendor/`, `var/`, generated code, Flex recipe files the user never edited
(suggest `composer recipes:update` instead), or migrations that have already run.
