# Tooling and upgrade workflow

Docs: https://symfony.com/doc/current/setup/upgrade_major.html and
https://symfony.com/doc/current/setup/upgrade_minor.html

## Where deprecations come from

| Source | Command / place | Catches |
|---|---|---|
| Container build | `php bin/console debug:container --deprecations`; `var/cache/dev/*Deprecations.log` | config keys, service definitions, compiler passes, bundle extensions |
| Tests | `symfony/phpunit-bridge` summary, or PHPUnit 10+ `--display-deprecations` | every code path the tests run |
| Web requests | Profiler, Logs panel, "Deprecations" tab | controllers, Twig, listeners on real pages |
| Console | `-vv` on a command, or the `deprecation` Monolog channel | commands, cron jobs |
| Static | PHPStan + `phpstan/phpstan-deprecation-rules` + `phpstan/phpstan-symfony` | calls to `@deprecated` APIs, without running code |

Runtime sources only report what runs. A green deprecation log with 30% test coverage
proves little: combine it with the scanner and static analysis.

### PHPUnit bridge

- PHPUnit 9 and older: the bridge's own runner. `SYMFONY_DEPRECATIONS_HELPER`:
  `max[direct]=0` fails on deprecations your code triggers, `max[self]=0` on those
  triggered from your own namespace, `baselineFile=...` with `generateBaseline=true` to
  freeze the current list and fail only on new ones.
- PHPUnit 10+: register `Symfony\Bridge\PhpUnit\SymfonyExtension` (7.2+) in
  `phpunit.xml.dist`. It sets up `ClockMock`, `DnsMock` and `DebugClassLoader`. Use
  PHPUnit's own `failOnDeprecation`, `displayDetailsOnTestsThatTriggerDeprecations` and
  `<source ignoreIndirectDeprecations="true">`.
- `DebugClassLoader` adds the "might add a native return type" notices. They are real
  deprecations for 6.0 / 7.0 upgrades.

## Rector

`rector/rector` ships the Symfony rules (the old `rector/rector-symfony` package is
bundled).

```php
return RectorConfig::configure()
    ->withPaths([__DIR__.'/src', __DIR__.'/tests'])
    ->withComposerBased(symfony: true)           // sets for the installed Symfony version
    ->withAttributesSets(symfony: true)          // annotations -> attributes (routes, constraints, serializer)
    ->withSymfonyContainerXml(__DIR__.'/var/cache/dev/App_KernelDevDebugContainer.xml'); // optional, for container-aware rules
```

- Older configs use `SymfonySetList::SYMFONY_64` etc. Same rules, pinned by hand.
- `SymfonySetList::SYMFONY_CODE_QUALITY` and `SYMFONY_CONSTRUCTOR_INJECTION` are style
  sets: run them only when asked.
- Always `--dry-run` first and read the diff. Rector moves annotations to attributes
  well; it doesn't know your bundle's floor, your route priorities or whether a
  YAML service definition is still needed.

## Upgrade order

### Minor (7.2 -> 7.4, 8.1 -> 8.2)

1. Read `UPGRADE-X.Y.md` for `[BC BREAK]` lines and behaviour changes (the reference
   files list the ones that bite).
2. Bump `extra.symfony.require` (Flex) and the `symfony/*` constraints, then
   `composer update "symfony/*" --with-all-dependencies`.
3. `composer recipes:update` (interactive: the user runs it), then review the diff.
4. Clear the cache, run the tests, check the deprecation log: new deprecations from
   this minor are the next major's work.

### Major (6.4 -> 7.x, 7.4 -> 8.x)

1. Be on the last minor of the current major (x.4), latest patch.
2. Clear **every** deprecation: container, tests, profiler, scanner, static analysis.
   Third-party bundles' deprecations count too: update them to versions that support
   the next major.
3. Check the PHP floor of the new major (7.x: 8.2, 8.x: 8.4). Upgrade PHP first, on the
   old Symfony.
4. Bump constraints and `extra.symfony.require` to the new major,
   `composer update "symfony/*" --with-all-dependencies`.
5. `composer recipes:update`, fix what breaks, run everything again.

For a bundle, "upgrade" means widening the range (`^7.4` -> `^7.4|^8.0`): clear the
deprecations without raising the floor (see `bundles.md`), then add the new major to the
constraints and the CI matrix.

## Lint and debug commands worth running after a change

`lint:container`, `lint:yaml config`, `lint:twig templates`, `lint:xliff translations`,
`debug:router` (route moves), `debug:autowiring` and `debug:container <id>` (attribute
wiring), `debug:event-dispatcher` (listener moves: same priority as before?),
`debug:messenger`, `debug:config <bundle>` (config format moves).
