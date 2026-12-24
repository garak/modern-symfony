# Bundles and libraries across Symfony versions

A bundle with `"symfony/http-kernel": "^6.4|^7.4|^8.0"` runs on all three. Every line
of it must work at the floor (6.4) and must not trigger deprecations at the ceiling
(8.x). That is the whole problem.

## Decide first: raise the floor or branch the code

| Situation | Do |
|---|---|
| Replacement exists at the floor | Apply it. No branching. |
| Replacement newer than the floor, small surface (one method, one attribute) | Branch on a version check (below). Note the version that deletes the old path. |
| Replacement newer than the floor, large surface (many classes, config tree) | Suggest raising the floor. Present it as a decision: users on the old version lose updates. |
| Old Symfony version is out of security support | Raising the floor is usually the answer. Check dates at https://symfony.com/releases, not from memory. |

Raising the floor is a new minor or major of the bundle (dropping a Symfony major is a
BC break for users who are stuck on it: most bundles do it in a minor with a release
note, some in a major). Never change `require` without asking.

## Version checks

Prefer checks on the API itself. They survive backports and forks.

```php
// a method that appeared in 6.3
if (method_exists(Request::class, 'getPayload')) { ... }

// a class or attribute that appeared later (7.1)
if (class_exists(MapUploadedFile::class)) { ... }

// a whole package version, when no single symbol tells
use Composer\InstalledVersions;
use Composer\Semver\VersionParser;
if (InstalledVersions::satisfies(new VersionParser(), 'symfony/security-core', '^7.3')) { ... }

// HttpKernel version, only if the bundle requires symfony/http-kernel
if (Kernel::VERSION_ID >= 70300) { ... }
```

`Kernel::VERSION_ID` reports http-kernel, not the other components. Components can be
on different minors in the same app (rare with Flex, common in non-Flex apps).

## Attributes from newer versions

PHP ignores an attribute whose class doesn't exist until something calls
`newInstance()`. Symfony only instantiates the attributes it looks for.

- **Metadata-only, with a fallback:** safe to add early. `#[AsCommand]` next to
  `protected static $defaultName` (both work on 5.3 to 6.x; drop the static on 7.0+
  floors). `#[AsEventListener]` is not one of these: without it there is no listener.
- **Wiring:** not safe. `#[AutowireMethodOf]` (7.1) on a floor of 6.4 is ignored there and
  the argument stays unwired. Keep the YAML/PHP service definition, or branch in the
  extension.
- An unknown attribute breaks static analysis at the floor. PHPStan run on the lowest
  dependencies (`--prefer-lowest`) catches it.

## Return types and DebugClassLoader

From 5.4, `DebugClassLoader` reports "Method X::y() might add "void" as a native return
type declaration in the future". Symfony added the real types in 6.0 and 7.0.

- App: add the native return type.
- Bundle overriding a Symfony method: add the native type when every supported
  Symfony version has it on the parent. Otherwise add `@return void` (or the type) in
  the docblock: it silences the notice without breaking the older parent.
- Bundle's own public non-final methods: adding a return type breaks every user who
  extends the class. Docblock first, native type in the next major.

## Bundle structure

| Topic | Old | New | Since |
|---|---|---|---|
| Extension + Configuration | `Extension` + `Configuration` classes | `AbstractBundle` with `configure()`, `loadExtension()`, `prependExtension()` | 6.1 |
| Directory layout | `src/Resources/config`, `src/Resources/views` | `config/`, `templates/` at the bundle root (`AbstractBundle::getPath()`) | 6.1 (5.0 for the convention) |
| Service config format | XML (`services.xml`) | PHP (`services.php`, `ContainerConfigurator`) | PHP format since 3.4; XML deprecated 7.4, removed 8.0 |
| XSD hooks | `getXsdValidationBasePath()`, `getNamespace()` | remove once XML config is gone; keep with `@deprecated` while older versions are supported | deprecated 7.4 |

Moving from `Extension` to `AbstractBundle` changes the extension alias resolution
and the bundle path. Test that `config/packages/<alias>.yaml` in a sample app still
loads, and that templates still resolve under `@BundleName/`.

## Deprecating your own API

```php
trigger_deprecation('acme/foo-bundle', '2.3', 'Calling "%s()" is deprecated, use "%s()" instead.', __METHOD__, 'bar');
```

From `symfony/deprecation-contracts` (require it directly). Add `@deprecated` in the
docblock too, and `#[\Deprecated]` when the bundle's PHP floor is 8.4.

For config options: `->setDeprecated('acme/foo-bundle', '2.3', 'The "%node%" option is deprecated.')`.
For services: `->deprecate('acme/foo-bundle', '2.3', 'The "%service_id%" service is deprecated.')`.

## CI matrix

- Lowest and highest: one job with `composer update --prefer-lowest`, one with the
  newest Symfony. Add the middle LTS if the range spans three majors.
- Pin Symfony per job with Flex: `SYMFONY_REQUIRE=7.4.*` and
  `composer global require symfony/flex` (or `composer config extra.symfony.require`).
- Fail on your own deprecations, not your dependencies':
  `SYMFONY_DEPRECATIONS_HELPER='max[self]=0'` (phpunit-bridge), or PHPUnit 10+ with
  `failOnDeprecation` and `<source ignoreIndirectDeprecations="true">`.

## Keep / drop rubric for bundles

- A change that removes a public method, adds a return type to a non-final public
  method, makes a class `final`, renames a config key or service id: BC break. Flag it,
  don't apply it in a minor.
- A change that needs a newer Symfony than the floor: branch or skip, and say which.
- A change that only touches tests, CI, or private code: treat as in an application.
