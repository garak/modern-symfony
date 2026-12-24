# Symfony 8.0

Upgrade guide: https://github.com/symfony/symfony/blob/8.0/UPGRADE-8.0.md
Requires PHP >= 8.4. Released with 7.4 (Nov 2025), same features, minus everything deprecated.

Path: upgrade to 7.4, fix every deprecation notice (see `symfony-7.4.md` and the earlier 7.x files for the
deprecation -> replacement mapping), bump PHP to 8.4, then bump to 8.0. 8.0 itself deprecates nothing.

## Features

8.0 adds no app-facing feature that 7.4 lacks. What changes is the floor:

| Feature | Since | Package | Replaces |
|---|---|---|---|
| PHP 8.4 language: property hooks, asymmetric visibility, `new Foo()->bar()`, `array_find()` (see modern-php `php-8.4.md`) | 8.0 (PHP 8.4) | all | 8.2-era code |
| Native lazy objects (`ReflectionClass::newLazyGhost()`/`newLazyProxy()`) | 8.0 (PHP 8.4) | var-exporter | `LazyGhostTrait`, `LazyProxyTrait`, `ProxyHelper::generateLazyGhost()` |
| Native HTML5 parser (`\Dom\HTMLDocument`) always on | 8.0 | dom-crawler, browser-kit, html-sanitizer | masterminds/html5, `useHtml5Parser` switch |
| Property info constructor extractor on by default | 8.0 | framework-bundle | `framework.property_info.with_constructor_extractor: true` |
| Optional 7.x arguments become real: `?Vote $vote`, `?AccessDecision $accessDecision`, `?TokenInterface $token` in `checkPostAuth()` | 7.2/7.3, mandatory in signatures 8.0 | security-core | `func_get_args()` shims in 7.x |
| Interface methods made real: `OutputInterface::isSilent()`, `WorkflowInterface::getEnabledTransition()`, `RecoverableExceptionInterface::getRetryDelay()`, `KernelInterface::getShareDir()` | 7.1 to 7.4, on the interface 8.0 | console, workflow, messenger, http-kernel | `method_exists()` checks |
| Signature arguments made real: `UriSigner::sign($uri, $expiration)`, `IpUtils::anonymize($ip, $v4Bytes, $v6Bytes)`, `ResponseHeaderBag::clearCookie(..., $partitioned)`, `Uuid::isValid($uuid, $format)`, `ProgressIndicator::finish($message, $finishedIndicator)` | 7.1 to 8.0 | http-foundation, uid, console | wrappers around the old signatures |
| `return new AcmeConfig([...])` for semantic config (builders take an array) | 8.0 per UPGRADE-8.0 | dependency-injection | fluent `function (AcmeConfig $config)` closures |

## Keep / drop rubric

Most 8.0 breakage comes from 7.x deprecations. Their rules live in the earlier files: `voter-vote-argument`,
`erase-credentials`, `command-get-default-name` (symfony-7.3.md), `checkpostauth-token-arg`,
`urltype-default-protocol`, `url-constraint-require-tld`, `tagged-iterator-attribute` (symfony-7.0-7.2.md),
everything in symfony-7.4.md. The rules below cover what those files do not.

**Missing interface arguments are fatal, not deprecations.** On 8.0 a method that omits a param the interface or
abstract parent declares fails at class load. Add the optional param on 7.x first: it is harmless there.
Bundles supporting older Symfony: an extra optional param is valid PHP against an older parent, and a type
like `?Vote` or `?AccessDecision` is only resolved when a value is passed.

**authorization-checker-access-decision**: keep. Decorators of `AuthorizationCheckerInterface` or
`AccessDecisionManagerInterface` add `?AccessDecision $accessDecision = null` and forward it.

**name-converter-signature**: keep. `normalize()`/`denormalize()` take `?string $class = null, ?string $format = null,
array $context = []`. Drop `AdvancedNameConverterInterface` in the same edit.

**webhook-parser-response-request**: keep. Overrides of `createSuccessfulResponse()`/`createRejectedResponse()`
take `?Request $request = null`.

**output-interface-implementer / workflow-interface-implementer / recoverable-exception-retry-delay**: keep.
Add `isSilent()`, `getEnabledTransition()`, `getRetryDelay()`. Extending the base class (`Output`,
`RecoverableMessageHandlingException`) avoids the next interface change.

**expression-lint-null-names / typeinfo-iterable-as-list / oidc-algorithm-key-options**: keep. Mechanical.

**final-framework-classes**: keep. Classes made `final` in 8.0 can no longer be extended: decorate the service
(`#[AsDecorator]`) instead. Affects `Router`, `Translator`, `DataCollectorTranslator`, `ServicesResetter` and the
core cache warmers.

**Url defaults**: needs a decision. `UrlType` stops prefixing `http://`; set `'default_protocol' => 'https'` to keep
auto-prefixing. The `Url` constraint rejects `http://localhost` unless `requireTld: false`.

## Removed (by area)

Every row was deprecated earlier. Deprecated-in column says which file has the replacement and its "since".

| Area | Removed in 8.0 | Deprecated in | Replacement (since) |
|---|---|---|---|
| Config formats | XML config for services, bundles and routes; `ExtensionInterface::getXsdValidationBasePath()`/`getNamespace()` | 7.4 | YAML, PHP `App::config()`, `#[Route]` |
| Config formats | Fluent config builder methods, `ConfigBuilderCacheWarmer`; `$this` in PHP config | 7.4 | PHP arrays (7.4), `$loader` |
| Config formats | `errors.xml`, `webhook.xml`, `wdt.xml`, `profiler.xml` route files | 7.3 | `.php` equivalents (7.3) |
| DI | `#[TaggedIterator]`, `#[TaggedLocator]` | 7.1 | `#[AutowireIterator]`, `#[AutowireLocator]` (6.4) |
| DI | `!tagged` YAML tag; `ContainerBuilder::getAutoconfiguredAttributes()` | 7.2 / 7.3 | `!tagged_iterator`; `getAttributeAutoconfigurators()` |
| Console | `Application::add()` | 7.4 | `addCommand()` (7.4) |
| Console | `Command::getDefaultName()`/`getDefaultDescription()`; untyped `setCode()` closures | 7.3 | `#[AsCommand]` (5.3); typed closure returning `int` |
| HttpFoundation | `Request::get()`; session options `sid_length`, `sid_bits_per_character`, `use_trans_sid`... | 7.4 / 7.2 | explicit bags; remove options |
| FrameworkBundle | `router.cache_dir`, `validation.cache`, `session.sid_*` options; `RateLimiterFactory` autowiring aliases; `TranslationUpdateCommand`; `debug:container --show-arguments` | 7.1 to 7.3 | remove; `RateLimiterFactoryInterface` (7.3); `translation:extract` |
| DoctrineBridge | Entity auto-mapping in controller args; `DoctrineExtractor::getTypes()` | 7.1 / 7.3 | `#[MapEntity]` or mapped route params (7.1); `getType()` |
| Security | `UserInterface::eraseCredentials()`, `TokenInterface::eraseCredentials()` | 7.3 | `__serialize()` without the secret |
| Security | `hide_user_not_found`; OIDC `algorithm`/`key` | 7.3 / 7.1 | `expose_security_errors` (7.3); `algorithms`/`keyset` |
| Security | `RememberMeDetails` user FQCN, `PersistentTokenInterface::getClass()`, callable firewall listeners, `AbstractListener::__invoke()` | 7.4 | ctor without FQCN; `FirewallListenerInterface` (5.2) |
| Security | `RememberMeToken::getSecret()` (`$secret` ctor arg) | 7.2 | drop the argument |
| Validator | Constraint options arrays, `getRequiredOptions()`, `getDefaultOption()`, implicit YAML/XML options, associative `GroupSequence` | 7.3 / 7.4 | named ctor args |
| Serializer | `Annotation` namespace; `AdvancedNameConverterInterface`; CSV escape char; `withDefaultContructorArguments()` typo | 7.4 / 7.2 / 7.2 / 7.1 | `Attribute` (6.4); `NameConverterInterface`; none; `withDefaultConstructorArguments()` |
| Routing | `Annotation` namespace; attribute getters/setters | 7.4 | `Attribute` namespace (6.4); public properties |
| PropertyInfo | `Type` class, `getTypes()`, `getTypesFromConstructor()` | 7.3 | TypeInfo `Type`, `getType()` (7.1) |
| OptionsResolver | Nested options via `setDefault()` | 7.3 | `setOptions()` (7.3) |
| Workflow | `Event::getWorkflow()` | 7.3 | inject `#[Target('name')] WorkflowInterface` |
| VarExporter | `LazyGhostTrait`, `LazyProxyTrait`, `ProxyHelper::generateLazyGhost()` | 7.3 | native lazy objects (PHP 8.4) |
| Translation | `TranslatableMessage::__toString()`; `CsvFileLoader` `$escape` | 7.4 / 7.2 | `trans()`/`getMessage()` |
| Intl | `Intl\Transliterator\EmojiTransliterator` | 7.1 | `Emoji\EmojiTransliterator` (7.1) |
| Cache | `CouchbaseBucketAdapter` | 7.1 | `CouchbaseCollectionAdapter` |
| HttpKernel | `Kernel::getAnnotatedClassesToCompile()`, `setAnnotatedClassCache()`, `Extension::addAnnotatedClassesToCompile()`, `AddAnnotatedClassesToCachePass` | 7.1 | none |
| TwigBundle | `base_template_class` | 7.1 | none (no-op on Twig 3) |
| MonologBridge | `NotFoundActivationStrategy` | 7.4 | `HttpCodeActivationStrategy` |

## Behaviour changes

- Form: `UrlType` `default_protocol` defaults to `null`. `example.com` stays `example.com` (rule `urltype-default-protocol`).
- Validator: `Url` constraint `requireTld` defaults to `true` (rule `url-constraint-require-tld`).
- HttpFoundation: `_method` override to GET, HEAD, CONNECT or TRACE is ignored. `Response::sendHeaders()` after
  headers were sent triggers a PHP warning.
- Security: `UserBadge` with an empty identifier throws `BadCredentialsException`. The remember-me cookie no longer
  carries the user FQCN. `AuthenticatorManager` accepts only `ExposeSecurityLevel` for `$exposeSecurityErrors`.
- DI: a service without `class` whose id is not an existing class throws. Config nodes with both `isRequired()` and a
  default throw.
- Routing: non-array `_query` in `UrlGenerator` throws `InvalidParameterException`.
- TypeInfo: a list `CollectionType` that is not an array throws. `Type::iterable(..., asList: true)` -> `Type::list()`.
- Yaml: duplicate mapping keys with `null` values no longer parse.
- Console: `#[AsCommand]` is `final`. Commands passed to `setCode()` need typed params and an `int` return.
- [BC BREAK] Classes made `final`: FrameworkBundle `Router`, `Translator`, `DataCollectorTranslator`,
  `ServicesResetter`, all core cache warmers (rule `final-framework-classes`).
- [BC BREAK] New required interface params/methods for implementers: `VoterInterface::vote()`,
  `Voter::voteOnAttribute()`, `UserCheckerInterface::checkPostAuth()`, `AccessDecisionManagerInterface::decide()`,
  `AuthorizationCheckerInterface::isGranted()`, `AccessDecisionStrategyInterface::decide()`,
  `NameConverterInterface`, `UserAuthenticatorInterface::authenticateUser()`, Webhook `RequestParserInterface`,
  `OutputInterface::isSilent()`, `WorkflowInterface::getEnabledTransition()`, Ldap `saslBind()`/`whoami()`.
