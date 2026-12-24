# Symfony 7.3

Upgrade guide: https://github.com/symfony/symfony/blob/7.3/UPGRADE-7.3.md
Requires PHP >= 8.2.

7.3 is the last minor before 7.4 LTS / 8.0. Most 8.0 removals are deprecated here, so a 7.3 app with a clean
deprecation log is close to 8.0-ready.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| Invokable commands: `__invoke(#[Argument] string $name, #[Option] bool $force = false, SymfonyStyle $io): int` | 7.3 | console | `extends Command` + `configure()` with `addArgument()`/`addOption()` + `execute()` reading `$input` |
| `#[AsCommand(help: '...')]` | 7.3 | console | `setHelp()` in `configure()` |
| `Voter::voteOnAttribute(..., ?Vote $vote = null)` with `$vote?->addReason()` | 7.3 | security-core | silent `false`, reasons lost in the profiler |
| Closures in `#[IsGranted]` and `isGranted()` (`IsGrantedContext $context, mixed $subject`) | 7.3 | security-http, security-core | a one-off voter, `new Expression('...')` strings |
| `Security::isGrantedForUser($user, 'ROLE_X')`, `is_granted_for_user()` in Twig | 7.3 | security-bundle, twig-bridge | faking a token to check another user's access (messages, commands) |
| `security.expose_security_errors: none\|account_status\|all` | 7.3 | security-bundle | `hide_user_not_found` |
| ObjectMapper: `#[Map(target: Entity::class)]` + `ObjectMapperInterface::map()` (experimental) | 7.3 | object-mapper | hand-written DTO to entity copy code |
| JsonStreamer: `#[JsonStreamable]` + `JsonStreamWriterInterface` / `JsonStreamReaderInterface` (experimental) | 7.3 | json-streamer | `json_encode()` of a huge array, Serializer for large plain payloads |
| `EventStreamResponse` + `ServerEvent` | 7.3 | http-foundation | `StreamedResponse` with hand-written `text/event-stream` framing |
| `#[AsTwigFilter]`, `#[AsTwigFunction]`, `#[AsTwigTest]` on runtime methods (Twig 3.21+) | 7.3 | twig-bundle | `AbstractExtension::getFilters()` + separate runtime class |
| `#[Route]` classes get controller argument resolution without `#[AsController]` | 7.3 | framework-bundle | `#[AsController]`, `controller.service_arguments` tag |
| `#[Route(alias: ...)]`, deprecated route aliases | 7.3 | routing | YAML-only route aliases |
| `RateLimiterFactoryInterface` autowiring, compound limiters | 7.3 | rate-limiter, framework-bundle | type-hinting `RateLimiterFactory` |
| `OptionsResolver::setOptions('name', fn (OptionsResolver $r) => ...)` | 7.3 | options-resolver | nested options via `setDefault()` |
| `#[MapQueryString(key: 'filter')]`, `Uid` in `#[MapQueryParameter]` | 7.3 | http-kernel | reading `$request->query->all('filter')` by hand |
| `UriSigner::verify()` (throws) | 7.3 | http-foundation | `if (!$signer->checkRequest($request)) throw ...` |
| `When` constraint `otherwise`, closures in `When` | 7.3 | validator | two `When` constraints with negated expressions |
| `Twig` constraint | 7.3 | twig-bridge | `Callback` that parses user-supplied templates |
| `Unique` constraint `stopOnFirstError: false` | 7.3 | validator | custom collection validator |
| `#[AsAlias(when: 'test')]`, repeatable `#[AsTaggedItem]` | 7.3 | dependency-injection | `when@test` alias blocks in YAML |
| `@>` YAML shorthand for `!service_closure` | 7.3 | dependency-injection | `!service_closure '@foo'` |
| `DatePointType` Doctrine type | 7.3 | doctrine-bridge | `datetime_immutable` + converting to `DatePoint` in getters |
| `Translator::addGlobalParameter()` | 7.3 | translation | passing the same parameter to every `trans()` call |
| `SymfonyStyle::createTree()`, `TreeHelper` | 7.3 | console | hand-indented output |
| `DeduplicateStamp` + `DeduplicateMiddleware` | 7.3 | messenger | lock acquired inside the handler |
| `AbstractString::pascal()` | 7.3 | string | `->camel()->title()` |
| `debug:router --method`, `error:dump` command | 7.3 | framework-bundle, error-handler | grepping route lists, rendering error pages by hand |

## Keep / drop rubric

**console-invokable-command**: suggest only.
- Good: new commands, and simple commands where `configure()` only declares input. Arguments and options become
  typed parameters; `?string`/default value decides required vs optional, `bool` makes a flag `#[Option]`.
- Not needed to extend `Command`. `LockableTrait` and `SignalableCommandInterface` work since 7.3. Interactive
  `interact()`/`initialize()` hooks still need the `Command` subclass.
- Tests that use `CommandTester` keep working through `Application::find()`.
- Library note: the attribute-based signature needs console 7.3. Bundles supporting older versions keep
  `execute()`. Do not mix: a class extending `Command` with both `execute()` and `__invoke()` is confusing.

**voter-vote-argument**: keep the signature fix, suggest the reasons.
- Add `?Vote $vote = null` as fourth parameter of `voteOnAttribute()` (or `vote()` for `VoterInterface`
  implementations). 8.0 adds it to the parent signature, so a 3-parameter override becomes a fatal error.
- Safe on any version: an extra optional parameter is a valid override, and an unknown class in a type
  declaration is only resolved when an argument is passed. No conditional code needed in bundles.
- `$vote?->addReason('...')` shows in the profiler and `AccessDeniedException`. Do not put secrets in reasons.

**erase-credentials**: keep.
- `eraseCredentials()` is deprecated on `UserInterface` and `TokenInterface` and gone in 8.0.
- Empty body: mark the method `#[\Deprecated]` (silences the notice) and delete it once the floor is 8.0.
- Body that clears a plain password: move that to `__serialize()` (unset the property there), so it stops
  reaching the session. The UPGRADE example also unsets the hashed `password`: that is safe only from 7.3,
  which stores a crc32c of the hash in the session for the "user changed" check. Below 7.3 a user serialised
  without its password looks changed on refresh and is logged out.
- Library note: user classes shipped by bundles must keep the method while the floor is below 8.0.

**validator-constraint-array-options**: keep.
- `new Assert\Length(['min' => 3, 'groups' => ['x']])` and `#[Assert\Length(['min' => 3])]` are deprecated, removed
  in 8.0. Use named arguments: `new Assert\Length(min: 3, groups: ['x'])`. Named args work since 5.2.
- Not affected: a list passed as the first argument of `Choice` (the choices), `All`, `Sequentially`,
  `AtLeastOneOf` (the nested constraints), and `Collection` with a field map. Only an options map is deprecated.
  `['choices' => [...]]` or `['fields' => [...]]` maps are.
- Custom constraints taking `array $options`: add `#[HasNamedArguments]` to a constructor with explicit
  parameters, promote the options to properties and call `parent::__construct(null, $groups, $payload)`.
  In 8.0 the base class no longer evaluates option arrays or `getRequiredOptions()`/`getDefaultOption()`.
- YAML/XML mapping with implicit options (`- Callback: method`) is deprecated in 7.4, not here.
- Library note: changing a custom constraint constructor is a BC break for callers passing an array. Accept
  both during a transition or bump the major.

**is-granted-closure**: suggest only.
- `#[IsGranted(static fn (IsGrantedContext $context, mixed $subject) => ..., subject: 'post')]` needs PHP 8.5
  (closures in constant expressions). On PHP 8.2 to 8.4 only the runtime form works:
  `$this->isGranted(static fn (IsGrantedContext $c, mixed $s) => ..., $post)`.
- Keep a voter when the rule is reused or needs services. Closures fit one-off checks.

**object-mapper / json-streamer**: suggest only, experimental in 7.3 (no BC promise until stable). Not for
libraries. ObjectMapper fits DTO to entity copying; JsonStreamer fits large lists of plain objects, not
payloads that rely on normalizers, groups or circular references.

**routing-config-xml-files**: keep. Change `errors.xml`, `webhook.xml`, `wdt.xml`, `profiler.xml` imports in
`config/routes/*.yaml` to the `.php` files. Flex recipes updated this; apps created before 7.3 often have the XML.

**rate-limiter-factory-class**: keep in apps. Library note: the interface exists only since 7.3.

## Deprecations (fix when ceiling >= 7.3)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| Options array in constraint constructors | named arguments | 5.2 | 8.0 | `validator-constraint-array-options` |
| Custom constraints with `array $options` constructor | `#[HasNamedArguments]` + explicit params | 6.4 or earlier | 8.0 | `validator-custom-constraint-options` |
| `UserInterface::eraseCredentials()`, `TokenInterface::eraseCredentials()` | `__serialize()`; `#[\Deprecated]` on the old method | any | 8.0 | `erase-credentials` |
| `Voter::voteOnAttribute()`/`VoterInterface::vote()` without `$vote` | add `?Vote $vote = null` | any (optional param) | 8.0 (argument added) | `voter-vote-argument` |
| `security.hide_user_not_found` | `security.expose_security_errors` | 7.3 | 8.0 | `security-hide-user-not-found` |
| `Command::getDefaultName()`, `getDefaultDescription()` | `#[AsCommand]` | 5.3 | 8.0 | `command-get-default-name` |
| Untyped or non-`int` closure in `Command::setCode()` | `function (InputInterface $i, OutputInterface $o): int` | any | 8.0 | `command-setcode-untyped` |
| Nested options via `setDefault('x', fn (OptionsResolver $r) ...)` | `setOptions()` | 7.3 | 8.0 | `options-resolver-nested-setdefault` |
| `RateLimiterFactory` autowiring aliases | `RateLimiterFactoryInterface` | 7.3 | 8.0 | `rate-limiter-factory-class` |
| `errors.xml`, `webhook.xml`, `wdt.xml`, `profiler.xml` route imports | `.php` equivalents | 7.3 | 8.0 | `routing-config-xml-files` |
| Not setting `framework.property_info.with_constructor_extractor` | set it (`true` is the 8.0 default) | 7.3 | 8.0 (default `true`) | none |
| `framework.validation.cache` | remove | any | 8.0 | none |
| `framework.profiler.collect_serializer_data: false` | `true`, inject `NormalizerInterface` not concrete normalizers | 7.3 | 8.0 (option deprecated 7.4) | none |
| `debug:container --show-arguments` | nothing, always shown | 7.3 | 8.0 | none |
| PropertyInfo `Type`, `getTypes()`, `getTypesFromConstructor()` | TypeInfo `Type`, `getType()`, `getTypeFromConstructor()` | 7.1 (stable 7.2) | 8.0 | `propertyinfo-type-class` |
| `DoctrineExtractor::getTypes()` | `getType()` | 7.1 | 8.0 | `propertyinfo-type-class` |
| Workflow `Event::getWorkflow()` | inject the workflow (`#[Target('name')]`) or `#[AutowireLocator('workflow', 'name')]` | any | 8.0 | `workflow-event-get-workflow` |
| `LdapUser::eraseCredentials()` | `__serialize()` | any | 8.0 | none |
| `ContainerBuilder::getAutoconfiguredAttributes()` | `getAttributeAutoconfigurators()` | 7.3 | 8.0 | none |
| `LazyGhostTrait`, `LazyProxyTrait`, `ProxyHelper::generateLazyGhost()` | native lazy objects | PHP 8.4 | 8.0 | `varexporter-lazy-traits` |
| `CompiledClassMetadataFactory`, `CompiledClassMetadataCacheWarmer` | default metadata factory | any | 8.0 | none |
| TypeInfo `iterable(..., asList: true)` | `Type::list()` | 7.2 | 8.0 | none |

`#[AsCommand]` is `@final` since 7.3: extending it triggers a notice. Use a separate attribute.

## Behaviour changes

- `Request::getPreferredLanguage()` now favours a more preferred language over an exact locale match.
- `AssetMapper` `ImportMapRequireCommand` takes `projectDir` as required third constructor argument (only
  matters if you construct it).
- Lazy services use PHP 8.4 native lazy objects when running on PHP 8.4+.
