# Symfony 7.4

Upgrade guide: https://github.com/symfony/symfony/blob/7.4/UPGRADE-7.4.md
Requires PHP >= 8.2. LTS. Ships with 8.0 (same features). Every 7.4 deprecation is removed in 8.0, so this
file is the 8.0 upgrade checklist: get to 7.4 with zero deprecation notices, then bump.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| PHP array config `return App::config([...])` with array shapes from generated `config/reference.php` | 7.4 | dependency-injection, framework-bundle | fluent `FrameworkConfig $framework` closures, XML config |
| `Routes::config([...])` arrays (`RoutesReference`) for PHP route files | 7.4 | routing | `RoutingConfigurator` fluent calls, XML routes |
| `resource: routing.controllers`: routes from `#[Route]` on controller services | 7.4 | routing, framework-bundle | `resource: ../src/Controller/` + `type: attribute` |
| `#[Ask('Question?')]` on args, `#[Interact]` on methods of invokable commands | 7.4 | console | `interact()` + `QuestionHelper` boilerplate |
| `#[MapInput]` DTO for command input (public props with `#[Argument]`/`#[Option]`) | 7.4 | console | long `__invoke()` parameter lists |
| `BackedEnum` typed `#[Argument]`/`#[Option]` | 7.4 | console | `Status::from($input->getOption('status'))` |
| `Application::addCommand()` (takes invokable commands) | 7.4 | console | `Application::add()` |
| `CommandTester` with invokable commands, `usages` in `#[AsCommand]`, `Cursor` injection | 7.4 | console | wrapping in a `Command`, `addUsage()` in `configure()` |
| `#[IsSignatureValid]` controller attribute | 7.4 | http-kernel | manual `UriSigner::checkRequest()` + 403 |
| `#[IsGranted(..., methods: ['POST'])]`, subclassable `#[IsGranted]` | 7.4 | security-http | `if ($request->isMethod())` around `denyAccessUnlessGranted()` |
| `#[IsCsrfTokenValid(tokenSource: ...)]` (query string, header) | 7.4 | security-http | manual `isCsrfTokenValid()` for non-form tokens |
| `#[CurrentUser]` with union types | 7.4 | security-http | `getUser()` + `instanceof` |
| `Security::getAccessDecision()`, Twig `access_decision()` | 7.4 | security-bundle, twig-bridge | ad hoc "why denied" logic |
| `#[Target('name')]` for password hashers keyed by name | 7.4 | security-bundle | `PasswordHasherFactoryInterface::getPasswordHasher('name')` |
| `ControllerHelper` (AbstractController helpers as a service) | 7.4 | framework-bundle | extending `AbstractController` only for helpers |
| `FormFlow` / `AbstractFlowType` multistep forms | 7.4 | form | craue/formflow-bundle, session-juggling wizards |
| Enum form type guessing, `input: 'date_point'` on date/time types | 7.4 | form | explicit `EnumType` everywhere, manual `DatePoint` conversion |
| `#[ExtendsValidationFor]`, `#[ExtendsSerializationFor]` | 7.4 | validator, serializer | YAML/XML mapping for third-party classes |
| `Video` constraint | 7.4 | validator | `File` + custom checks |
| `QUERY` HTTP method support | 7.4 | http-foundation, http-kernel | `POST` for safe queries with a body |
| `UrlGenerator` `_query` param | 7.4 | routing | query keys clashing with route params |
| Multiple envs in `#[Route(env: ['dev', 'test'])]` | 7.4 | routing | duplicated routes per env |
| `#[AsEventListener]` with union-typed events, repeated `#[AsDecorator]`, extendable `#[AsAlias]` | 7.4 | event-dispatcher, dependency-injection | one listener per event class, YAML decorators |
| `CachingHttpClient` with RFC 9111 caching, configurable in framework | 7.4 | http-client | `HttpCache` store based client caching |
| `MockUuidFactory`, UUIDv7 microsecond precision | 7.4 | uid | hand-rolled UUID stubs in tests |
| `DatePoint` Doctrine types `day_point`, `time_point` | 7.4 | doctrine-bridge | `date_immutable` + conversion |
| `ClockMock` for `strtotime()` | 7.4 | phpunit-bridge | real time in tests |
| `DefaultStampsProviderInterface`, `MessageSentToTransportsEvent` | 7.4 | messenger | stamping in every dispatch call |
| `StaticMessage` (translatable no-op) | 7.4 | translation | passing raw strings where `TranslatableInterface` is expected |
| Workflow weighted transitions, `BackedEnum` in `MethodMarkingStore`, `workflow:dump` in component | 7.4 | workflow | string markings mapped by hand |
| `%kernel.share_dir%` / `APP_SHARE_DIR` | 7.4 | http-kernel | shared data under `var/cache` |
| FrankenPHP worker mode auto-detected by `SymfonyRuntime` | 7.4 | runtime | `runtime/frankenphp-symfony` package |
| ObjectMapper, JsonStreamer, JsonPath no longer experimental | 7.4 | object-mapper, json-streamer | n/a (safe to adopt in libraries now) |

## Keep / drop rubric

**php-array-config**: suggest for apps; needs a decision when the app already has YAML.
- 7.4 deprecates the fluent builders (`return static function (FrameworkConfig $framework)`), not PHP config itself.
  Target: `return App::config(['framework' => [...]]);` in the `Symfony\Component\DependencyInjection\Loader\Configurator`
  namespace. 8.0 also accepts `return new FrameworkConfig([...]);`.
- `App` lives in the generated `config/reference.php`. It is for apps only. Bundles must not use it.
- YAML stays first class. Do not mass-convert YAML to PHP arrays; convert only fluent-builder and XML files.

**fluent-php-config-builder**: keep (removed in 8.0). One file at a time, run `debug:config` before and after.

**xml-service-config / xml-routing-config / xml-config-import**: keep for apps, needs a decision for bundles.
- `xml-config-import` skips the four bundle route files; `routing-config-xml-files` (symfony-7.3.md) covers those.
- Apps: convert `config/*.xml` to YAML or PHP; routes to `#[Route]`. Swap `@FrameworkBundle/.../errors.xml`
  and `@WebProfilerBundle/.../wdt.xml`/`profiler.xml` imports for the `.php` files (exist since 7.3).
- Bundles: internal `Resources/config/*.xml` must move to PHP. Users' XML config of your bundle stops working on 8.0.
  Keep `getXsdValidationBasePath()` only if you still support < 7.4, and add `@deprecated` on it.
- Validator/Serializer XML mapping files are not this deprecation, only their implicit-option form is.

**request-get-generic**: keep. `Request::get()` searched attributes, then query, then request. Pick the bag the
value actually comes from: route params `attributes`, `?q=` `query`, form posts `request` (or `getPayload()`).
Reading the wrong bag silently returns `null`, so check each call site.

**console-application-add**: keep. Mostly in `bin/console` scripts for standalone apps and in tests. Bundles
supporting < 7.4 need `method_exists($app, 'addCommand')`.

**command-ask-interact / command-map-input / command-backed-enum-input**: suggest only, invokable commands only.
- `#[Ask]` replaces `interact()` that only prompts for missing arguments. Keep `interact()` for custom flows.
- `#[MapInput]` pays off from about 4 inputs or when input is shared between commands. DTO props must be public.
- Enum typing changes error output for bad values. Check tests that assert on messages.
- Library: needs console >= 7.4 at the floor.

**constraint-options-array / choice-constraint-positional**: keep.
- Custom constraints: typed constructor args, `parent::__construct(null, $groups, $payload)`. On 7.x add
  `#[HasNamedArguments]` (dropped again in the 8.0 examples). Delete `getRequiredOptions()`/`getDefaultOption()`.
- `#[Assert\Choice(['a', 'b'])]` -> `#[Assert\Choice(choices: ['a', 'b'])]`. Works since 5.2.
- Library: changing a public constraint constructor is a BC break for users passing an options array.

**validator-yaml-implicit-option / validator-xml-implicit-option**: keep. `- Choice: [a, b]` ->
`- Choice: { choices: [a, b] }`. The XML form wraps bare `<value>` in `<option name="...">`.

**kernel-sleep-wakeup**: keep. Switch to `__serialize()`/`__unserialize()`. Same for custom data collectors.

**remember-me-user-fqcn / persistent-token-get-class**: keep. 8.0 drops the user class from the cookie. Custom
`RememberMeDetails` subclasses drop the `$userFqcn` constructor argument.

**is-signature-valid**: suggest. Attribute returns 404/403 via `#[WithHttpStatus]` on the exceptions. Check error
pages or tests that expected the old manual response.

**routing-controllers-resource**: suggest for apps on a fresh 7.4 recipe. Only services tagged as controllers are
picked up; controllers outside the service locator need the old directory import.

**craue-form-flow**: needs a decision. Different API, sessions and templates. Plan a migration, do not auto-apply.

## Deprecations (fix when ceiling >= 7.4)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| `Request::get()` | `->attributes`, `->query`, `->request` / `getPayload()` | 2.0 (`getPayload()` 6.3) | 8.0 | `request-get-generic` |
| `Application::add()` (console and FrameworkBundle) | `addCommand()` | 7.4 | 8.0 | `console-application-add` |
| XML service and semantic config | YAML, PHP `App::config()` | 2.0 (arrays 7.4) | 8.0 | `xml-service-config` |
| XML routing | `#[Route]`, YAML, PHP | 2.0 | 8.0 | `xml-routing-config` |
| `errors.xml`, `webhook.xml`, `wdt.xml`, `profiler.xml` route imports | same name `.php` | 7.3 | 8.0 | `routing-config-xml-files` (7.3) |
| Any other `.xml` import (`resource: services.xml`) | YAML/PHP file | 2.0 | 8.0 | `xml-config-import` |
| Fluent config builders `function (AcmeConfig $config)` | `App::config([...])` or `$container->extension()` | 7.4 | 8.0 | `fluent-php-config-builder` |
| `$this` / loader internals in PHP config files | `$loader` variable, public API | 2.0 | 8.0 ([BC BREAK] already throws in 7.4) | |
| `ExtensionInterface::getXsdValidationBasePath()`, `getNamespace()` | none, drop with XML | n/a | 8.0 | `extension-xsd-namespace` |
| Config node with `isRequired()` and a default | pick one | 2.0 | 8.0 | `config-required-with-default` |
| Service without class whose id is a missing FQCN | set `class:` | 2.0 | 8.0 | |
| `Routing\Annotation\*` aliases | `Routing\Attribute\*` | 6.4 | 8.0 | `routing-annotation-namespace` |
| `Serializer\Annotation\*` aliases | `Serializer\Attribute\*` | 6.4 | 8.0 | `serializer-annotation-namespace` |
| Getters/setters on Routing/Serializer attribute classes | public properties | 7.4 | 8.0 | |
| `Choice` choices as first positional arg | `choices:` named arg | 5.2 | 8.0 | `choice-constraint-positional` |
| `Constraint` options array, `getRequiredOptions()`, `getDefaultOption()`, `normalizeOptions()` | typed ctor args | 7.3 (`#[HasNamedArguments]`) | 8.0 | `constraint-options-array` |
| `Composite` options array | init nested props before `parent::__construct()` | 7.3 | 8.0 | `constraint-options-array` |
| Associative `GroupSequence(['value' => ...])` | plain list | 2.0 | 8.0 | `group-sequence-assoc` |
| Implicit constraint option in YAML/XML mapping | named option | 2.0 | 8.0 | `validator-yaml-implicit-option`, `validator-xml-implicit-option` |
| `UniqueEntity::getRequiredOptions()`/`getDefaultOption()` | none | n/a | 8.0 | |
| `__sleep()`/`__wakeup()` on kernels, data collectors, Mime parts, String classes, metadata | `__serialize()`/`__unserialize()` | 2.0 | 8.0 | `kernel-sleep-wakeup` |
| `RememberMeDetails` ctor with `$userFqcn`, `getUserFqcn()` | ctor without FQCN | 7.4 | 8.0 | `remember-me-user-fqcn` |
| `PersistentTokenInterface::getClass()` | none | n/a | 8.0 | `persistent-token-get-class` |
| Callable firewall listeners, `AbstractListener::__invoke()` | `FirewallListenerInterface` (`supports()`/`authenticate()`) | 5.2 | 8.0 | `callable-firewall-listener` |
| `LazyFirewallContext::__invoke()` | none (internal) | n/a | 8.0 | |
| Disabling HTML5 parsing (`useHtml5Parser(false)`), `MastermindsParser` | native parser, `NativeParser` | 7.4 | 8.0 | `html5-parser-disabled` |
| HTTP method override to GET/HEAD/CONNECT/TRACE | real method; `framework.allowed_http_method_override` | 7.4 | 8.0 (ignored) | |
| `Response::sendHeaders()` after headers sent | `StreamedResponse` | 2.0 | 8.0 (PHP warning) | |
| `Request::setFormat(null, ...)` | non-null format | 2.0 | 8.0 | |
| `CachingHttpClient` with `StoreInterface` | `TagAwareCacheInterface` | 7.4 | 8.0 | |
| amphp/http-client < 5 | amphp/http-client 5 | 7.4 | 8.0 | |
| `TranslatableMessage::__toString()` | `trans()` or `getMessage()` | 5.2 | 8.0 | |
| `twig.exception_controller: null` | remove the key | 5.0 | 8.0 | `twig-exception-controller-null` |
| `NotFoundActivationStrategy` | `HttpCodeActivationStrategy` | 5.0 | 8.0 | `monolog-not-found-activation` |
| FrameworkBundle `WorkflowDumpCommand` | `Workflow\Command\WorkflowDumpCommand` (same `workflow:dump`) | 7.4 | 8.0 | |
| `AbstractDoctrineExtension` (bridge) | Doctrine bundles' own extension code | 7.4 | 8.0 | |
| `ConfigBuilderCacheWarmer` | PHP arrays | 7.4 | 8.0 | |
| JsonStreamer `PropertyMetadata` stream/native transformer methods | `getValueTransformers()`, `withValueTransformers()` | 7.4 | 8.0 | |
| Serializer `ClassMetadataFactoryCompiler` | none | n/a | 8.0 | |

## Behaviour changes

- [BC BREAK] DI: PHP config files that use `$this` or loader internals now throw. Use `$loader`.
- [BC BREAK] Form: `CurrencyType` lists only active legal-tender currencies. Set `active_at` and `legal_tender`
  to `null` to get the old list.
- [BC BREAK] HtmlSanitizer: custom `ParserInterface::parse()` can return `\Dom\Node`; native HTML5 parser on PHP 8.4.
- Uid: `UuidFactory` defaults to UUIDv7. Set `framework.uid.default_uuid_version` if code depends on the version.
- HttpFoundation: `Request::createFromGlobals()` parses PUT, DELETE, PATCH and QUERY bodies into `$request->request`.
- Twig form themes add `aria-invalid` and `aria-describedby` on invalid fields. Update HTML snapshot tests.
- `router.request_context` `_locale` defaults to `%kernel.default_locale%`.
