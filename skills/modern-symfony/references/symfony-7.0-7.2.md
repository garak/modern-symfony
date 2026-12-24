# Symfony 7.0 to 7.2

Upgrade guides: https://github.com/symfony/symfony/blob/7.0/UPGRADE-7.0.md,
https://github.com/symfony/symfony/blob/7.1/UPGRADE-7.1.md, https://github.com/symfony/symfony/blob/7.2/UPGRADE-7.2.md
Requires PHP >= 8.2 (all 7.x).

7.0 ships the same features as 6.4 and only drops code deprecated in 6.x. The removals (annotations,
`$defaultName`, Guard, `ContainerAwareTrait`, `MessageHandlerInterface`, etc.) are covered in `symfony-6.md`:
fix them there before moving to 7.0. 7.0 also adds native return and property types across the codebase, so
classes that extend or implement Symfony types need matching signatures. PHP 8.2 features (readonly classes,
DNF types) are in the modern-php skill.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| `#[AutowireIterator('tag')]`, `#[AutowireLocator('tag')]` | 6.4 | dependency-injection | `#[TaggedIterator]`, `#[TaggedLocator]` (deprecated 7.1) |
| `#[IsCsrfTokenValid('delete-item', tokenKey: '_token')]` on a controller action | 7.1 | security-http | `if (!$this->isCsrfTokenValid('id', $request->request->get('_token'))) { throw ... }` |
| `#[MapUploadedFile([new Assert\File(...)])] UploadedFile $file` | 7.1 | http-kernel | `$request->files->get('file')` plus manual validator call |
| Mapped route parameters `#[Route('/post/{slug:post}')]` | 7.1 | routing | `#[MapEntity(mapping: ['slug' => 'slug'])]`, Doctrine entity auto-mapping (deprecated 7.1) |
| `#[MapRequestPayload(type: Item::class)] array $items` | 7.1 | http-kernel | decoding a JSON list by hand and denormalising each item |
| `#[AutowireMethodOf(UserRepository::class)] \Closure $loadUser` | 7.1 | dependency-injection | injecting a whole service to call one method |
| `#[Lazy]` on a class or argument | 7.1 | dependency-injection | `#[Autowire(lazy: true)]`, `#[Autoconfigure(lazy: true)]`, `lazy: true` in YAML |
| `#[AutowireInline(Foo::class, [...])]` | 7.1 | dependency-injection | one-off service definitions in `services.yaml` |
| `#[AsMessage('async')]` on the message class | 7.2 | messenger | `framework.messenger.routing` entries in `messenger.yaml` |
| `#[WhenNot('test')]` | 7.2 | dependency-injection | `when@dev`/`when@prod` blocks or `#[When]` repeated for every env but one |
| `Filesystem::readFile()` | 7.1 | filesystem | `file_get_contents()` + manual `false` check |
| `HttpException::fromStatusCode(404)` | 7.1 | http-kernel | `match` over status codes to pick the exception class |
| `MockResponse::fromFile()`, `JsonMockResponse::fromFile()` | 7.1 | http-client | `new MockResponse(file_get_contents(...))` in tests |
| `ThrottlingHttpClient`, `rate_limiter` option on scoped clients | 7.1 | http-client, framework-bundle | sleeping or hand-rolled throttling around API calls |
| `trusted_proxies: private_ranges` (7.1), `SYMFONY_TRUSTED_PROXIES` env var (7.2) | 7.1 | framework-bundle | listing RFC 1918 ranges by hand, `%env(TRUSTED_PROXIES)%` wiring |
| Stateless CSRF: `framework.csrf_protection.stateless_token_ids` | 7.2 | framework-bundle, security-csrf | session-backed CSRF tokens on cacheable pages |
| `#[MapQueryParameter(validationFailedStatusCode: 422)]` | 7.1 | http-kernel | catching the 404 and rethrowing |
| `UserCheckerInterface::checkPostAuth($user, $token)` | 7.2 | security-core | reading the token from `TokenStorage` inside the checker |
| `ChoiceType` `choice_lazy` option | 7.2 | form | autocomplete hacks for huge choice lists |
| `CollectionType` `keep_as_list` option | 7.1 | form | re-indexing the collection in a listener |
| `MoneyType` `input: 'integer'` | 7.1 | form | a model transformer for cents |
| Constraints `Charset`, `MacAddress` (7.1), `Week`, `WordCount`, `Yaml` (7.2) | 7.1 | validator | `Regex` or `Callback` constraints doing the same |
| `Type` constraint `list` / `associative_array` | 7.1 | validator | `Callback` with `array_is_list()` |
| `emojify` Twig filter, `symfony/emoji` | 7.1 | twig-bridge, emoji | `EmojiTransliterator` from Intl |
| `AbstractString::kebab()` (7.2), `localeUpper()`/`localeLower()` (7.1) | 7.1 | string | `->snake()->replace('_', '-')` |
| `SnakeCaseToCamelCaseNameConverter` | 7.2 | serializer | custom name converter |
| `secrets:reveal` command (7.1), `lint:translations` (7.2) | 7.1 | framework-bundle | ad hoc scripts |
| PHPUnit bridge extension (clock/DNS mock without listener) | 7.2 | phpunit-bridge | `SymfonyTestsListener` in `phpunit.xml.dist` |
| TypeInfo component (experimental 7.1, stable 7.2) | 7.2 | type-info | PropertyInfo `Type[]` arrays |

## Keep / drop rubric

**tagged-iterator-attribute**: keep (deprecation fix).
- Rename only: `TaggedIterator` to `AutowireIterator`, `TaggedLocator` to `AutowireLocator`. Named args are the same.
- Library note: replacement exists since 6.4. Bundles supporting 6.4+ can switch with no conditional code.
  Below 6.4, keep the old attribute.

**csrf-token-attribute**: suggest only.
- Fits delete/toggle actions that only check the token and throw. `tokenKey` defaults to `_token`.
- Failure throws `InvalidCsrfTokenException` before the action runs. If the action renders a form error or
  flash message on a bad token, keep the manual check.
- `id` accepts an `Expression` for per-entity ids, e.g. `new Expression('"delete-" ~ args["post"].getId()')`.

**map-uploaded-file**: suggest only.
- Validation failure returns 422 before the action runs. Code that renders the form again with errors should
  stay on the Form component.

**doctrine-entity-auto-mapping**: needs a decision.
- 7.1 deprecates resolving entities from route placeholders by field name (`{slug}` to `findOneBy(['slug' => ...])`).
  Removed in 8.0. Make each mapping explicit: `{slug:post}` (Routing 7.1) or `#[MapEntity(mapping: ...)]` (6.2).
- DoctrineBundle has a `controller_resolver.auto_mapping` switch; set it to `false` and run the functional tests to
  find every action that relied on it.

**as-message-routing**: suggest only.
- Moves routing next to the message. YAML routing still wins over the attribute when both are set, so remove the
  YAML entry in the same change.
- Keep YAML when one team owns transport topology, or when routing differs per environment.

**url-constraint-require-tld**: keep. Add `requireTld: true` (the 8.0 default) unless you really accept
`http://localhost`-style URLs, then pass `false`. Applies to `new Url()` and `#[Assert\Url]`.

**urltype-default-protocol**: keep. Set `default_protocol` explicitly on every `UrlType`. Pass `'http'` to keep 7.x
behaviour or `null` for the 8.0 default (no protocol added, HTML5 `type="url"`).

**checkpostauth-token-arg**: keep. Add `?TokenInterface $token = null` as second parameter. Safe on any version
because an extra optional parameter is a valid override.

## Deprecations (fix when ceiling >= 7.1 / 7.2)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| `#[TaggedIterator]`, `#[TaggedLocator]` (7.1) | `#[AutowireIterator]`, `#[AutowireLocator]` | 6.4 | 8.0 | `tagged-iterator-attribute` |
| Doctrine entity auto-mapping in controllers (7.1) | `{slug:post}` route mapping, `#[MapEntity]` | 7.1 / 6.2 | 8.0 | none |
| `Url` constraint without `requireTld` (7.1) | `requireTld: true` | 7.1 | 8.0 (default `true`) | `url-constraint-require-tld` |
| `UrlType` without `default_protocol` (7.1) | `'default_protocol' => 'http'` or `null` | any | 8.0 (default `null`) | `urltype-default-protocol` |
| `ExpressionLanguage::lint($expr, null)` (7.1) | `lint($expr, [], Parser::IGNORE_UNKNOWN_VARIABLES)` | 7.1 | 8.0 | none |
| `framework.router.cache_dir` (7.1) | nothing, uses `kernel.build_dir` | 7.1 | 8.0 | `router-cache-dir` |
| `setLogger()` on `ScopingHttpClient`, `TraceableHttpClient`, `NoPrivateNetworkHttpClient` (7.1) | set the logger on the wrapped client | any | 8.0 | none |
| `Kernel`/`Extension::addAnnotatedClassesToCompile()`, `getAnnotatedClassesToCompile()` (7.1) | remove the call | any | 8.0 | `annotated-classes-to-compile` |
| HttpKernel `Extension` base class (internal since 7.1) | `Symfony\Component\DependencyInjection\Extension\Extension` | any | 8.0 | none |
| OIDC token handler `algorithm`, `key` (7.1) | `algorithms`, `keyset` | 7.1 | 8.0 | none |
| `twig.base_template_class` (7.1) | remove (no-op on Twig 3) | any | 8.0 | `twig-base-template-class` |
| `withDefaultContructorArguments()` typo (7.1) | `withDefaultConstructorArguments()` | 7.1 | 8.0 | `serializer-contructor-typo` |
| Intl `EmojiTransliterator` (7.1) | `Symfony\Component\Emoji\EmojiTransliterator` | 7.1 | 8.0 | `intl-emoji-transliterator` |
| `Bic::INVALID_BANK_CODE_ERROR` (7.1) | none | n/a | 8.0 | none |
| YAML `!tagged` (7.2) | `!tagged_iterator` | 4.4 | 8.0 | `yaml-tagged-tag` |
| `session.sid_length`, `session.sid_bits_per_character` (7.2) | remove (PHP 8.4 deprecates them) | any | 8.0 | `session-sid-options` |
| `NativeSessionStorage` options `referer_check`, `use_trans_sid`, `use_only_cookies`, `trans_sid_*`, `sid_*` (7.2) | remove | any | 8.0 | `session-sid-options` |
| Making `cache.app` taggable (7.2) | `cache.app.taggable` | 7.2 | not listed in UPGRADE-8.0 | none |
| `UserCheckerInterface::checkPostAuth($user)` without `$token` (7.2) | add `?TokenInterface $token = null` | any (optional param) | 8.0 (argument added) | `checkpostauth-token-arg` |
| Empty string from `getUserIdentifier()` or passed to `UserBadge` (7.2) | non-empty identifier | any | 8.0 (throws) | none |
| `$secret` argument of `RememberMeToken`, `RememberMeAuthenticator` (7.2) | drop the argument | 7.2 | 8.0 | none |
| `AdvancedNameConverterInterface` (7.2) | `NameConverterInterface` (gained `$class`, `$format`, `$context` in 7.1) | 7.1 | 8.0 | `advanced-name-converter` |
| CSV escape char: `csv_escape_char`, `CsvEncoder::ESCAPE_CHAR_KEY`, `withEscapeChar()` (7.2) | remove | any | 8.0 | `csv-escape-char` |
| `AttributeClassLoader::$routeAnnotationClass` (7.2) | `setRouteAttributeClass()` | 7.2 | 8.0 | none |
| Form `VersionAwareTest` trait (7.2) | feature detection | any | 8.0 | none |
| YAML duplicate mapping keys with `null` value (7.2) | remove the duplicate | any | 8.0 | none |

## Behaviour changes

- 7.0 config defaults flip: `http_method_override: false`, `handle_all_throwables: true`, `php_errors.log: true`,
  `session.cookie_secure: auto`, `session.cookie_samesite: lax`, `uid.default_uuid_version: 7`,
  `validation.email_validation_mode: html5`, date/time form `widget: single_text`. Apps that never set them change
  behaviour silently.
- 7.0: `ParameterBag::getInt()`/`getBool()`/`filter()` throw `UnexpectedValueException` on invalid input instead of
  returning a cast value. ExpressionLanguage `in`/`not in` became strict.
- 7.1: default cache namespace hash moved from SHA256 to XXH128: shared caches are cold after deploy.
- 7.1 [BC BREAK]: `ContainerConfigurator::import()` inside `prependExtension()` now prepends.
- 7.1 [BC BREAK]: `EmojiTransliterator` moved to `symfony/emoji`. Install it if you use the class.
- 7.2 [BC BREAK]: Console adds a global `--silent` option. Commands defining their own `silent` option break.
- 7.2: Cache no longer uses `igbinary_serialize()` by default.
