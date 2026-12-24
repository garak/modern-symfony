# Symfony 8.1

Upgrade guide: https://github.com/symfony/symfony/blob/8.1/UPGRADE-8.1.md
Requires PHP >= 8.4. Released May 2026.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| Method-based commands: `#[AsCommand]` on public methods, one class groups several commands | 8.1 | console | one `Command` class per command sharing the same dependencies |
| `#[AskChoice('Select a role', [...])]` on an `#[Argument]` (choices from a `BackedEnum`, `array` type = multiselect) | 8.1 | console | `interact()` + `ChoiceQuestion` + `$io->choice()` |
| Validator constraints on `#[MapInput]` DTO properties, `#[MapInput(validationGroups: [...])]` | 8.1 | console | manual `$validator->validate($input)` at the top of `__invoke()` |
| `BackedEnum` and `DateTimeInterface` properties in `#[MapInput]` DTOs | 8.1 | console | `Status::from($input->getOption('status'))`, `new \DateTimeImmutable($str)` |
| Object defaults for `#[Option]`/`#[Argument]`: `#[Option] \DateTimeImmutable $from = new \DateTimeImmutable()` | 8.1 | console | nullable option + `?? new \DateTimeImmutable()` |
| Argument resolvers for invokable commands, `InputFile` type, `#[Ask]` on files, `SymfonyStyle::askFile()` | 8.1 | console | reading paths and `file_get_contents()` by hand |
| `CommandTester::run()` returning `ExecutionResult`, `run(..., interactiveInputs: [...])`, `ConsoleAssertionsTrait` | 8.1 | console | `execute()` + `getDisplay()` + `setInputs()`; separate stdout/stderr checks |
| `assertCommandFailed()`, `assertCommandIsInvalid()` on testers | 8.1 | console | `assertSame(Command::FAILURE, $tester->getStatusCode())` |
| `static::runCommand('app:x', [...])` + `assertCommandIsSuccessful()` in `KernelTestCase` (`ConsoleCommandAssertionsTrait`) | 8.1 | framework-bundle | `new Application(self::$kernel)` + `find()` + `CommandTester` boilerplate |
| `ConsoleBundle`: DI, autodiscovery and autowiring for standalone console apps; `Application` takes a PSR container | 8.1 | console | hand-wired `Application` + `add()` in `bin/console` of non-framework tools |
| `#[MapRequestHeader]` controller argument | 8.1 | http-kernel | `$request->headers->get('X-Foo')` |
| `#[RateLimit]` controller attribute (needs `framework.rate_limiter`) | 8.1 | http-kernel | injecting `RateLimiterFactory` + `consume()` + `ensureAccepted()` in the action |
| `#[Serialize]` on controllers to serialise the returned value | 8.1 | http-kernel | `return $this->json($data, context: [...])` |
| `#[Cache]` with closures, `request`/`args` expression variables and a condition | 8.1 | http-kernel | setting cache headers on the `Response` in the action |
| `#[MapRequestPayload]` with `UploadedFile` properties, variadic arguments, `mapWhenEmpty` | 8.1 | http-kernel | `#[MapUploadedFile]` next to the DTO; looping over `$request->toArray()` |
| `#[IsGranted]` subject expressions can use `this`; `#[IsCsrfTokenValid]` id as closure | 8.1 | security-http | `denyAccessUnlessGranted()` inside the action |
| `#[AsTaggedItem(priority: ...)]` on voters | 8.1 | security-bundle | `security.voter` tag with `priority` in `services.yaml` |
| `#[AsAlias(target: ...)]` target-specific autowiring alias | 8.1 | dependency-injection | `bind:` or `alias` entries in `services.yaml` |
| `#[AsTagDecorator]` / `container.tag_decorator`: decorate every service with a tag | 8.1 | dependency-injection | compiler pass looping over tagged ids |
| `#[Autowire(env: 'FOO')] \Closure $foo` or `Stringable`, `!env_closure` YAML tag | 8.1 | dependency-injection | injecting the env value eagerly; service locator to read it lazily |
| `MicroKernelTrait::getAllowedEnvs()` to reject unknown `APP_ENV` values | 8.1 | framework-bundle | ad hoc check in `public/index.php` |
| `assertSessionHasFlashMessage()` in `WebTestCase` | 8.1 | framework-bundle | reading `getFlashBag()` from the session by hand |
| Mock non-shared services in tests; `mock_response_factory` per scoped client | 8.1 | framework-bundle | global `MockHttpClient` for every scoped client |
| `Xml` constraint | 8.1 | validator | `Callback` + `simplexml_load_string()` |
| Clock-aware comparison and range validators (`GreaterThan('today')` follows `MockClock`) | 8.1 | validator | `ClockMock` or freezing time outside the validator |
| `ConstraintViolationListInterface::findByCodes()` | 8.1 | validator | filtering violations with a loop on `getCode()` |
| Serializer `COLLECT_EXTRA_ATTRIBUTES_ERRORS`, `AbstractObjectNormalizer::ENABLE_TYPE_CONVERSION` | 8.1 | serializer | catching `ExtraAttributesException` separately; casting scalars before denormalising |
| ObjectMapper: reverse class map from `#[Map]`, `IsNotNull` condition, `MapCollection(targetClass:)` | 8.1 | object-mapper | duplicated `#[Map]` on both classes; custom `if` callables |
| `EntityType` option `uid_format` | 8.1 | doctrine-bridge | a custom `choice_value` for UUID/ULID ids |
| `createFormFlowBuilder()` in `AbstractController` | 8.1 | framework-bundle | building the form flow through the `form.factory` service |
| Null-safe array access `foo?.[0]` in expressions | 8.1 | expression-language | `foo and foo[0]` |
| HttpClient `max_connect_duration` option, `GuzzleHttpHandler` | 8.1 | http-client | `timeout` used as a connect timeout; keeping a Guzzle client for an SDK |

## Keep / drop rubric

**console-method-commands**: suggest only.
- Good for small commands sharing one set of dependencies (`app:user:create`, `app:user:delete`).
- Each method is still its own command: own name, own `#[Argument]`/`#[Option]`, tested via `new CommandTester($obj->create(...))`.
- Do not merge commands that only share a namespace prefix: the diff is large and the win is cosmetic.

**console-ask-choice**: keep when `interact()` only asks a choice question for a missing argument.
- Drop the `interact()` method once every question is an attribute. Keep it for conditional prompts.
- Typing the parameter as a `BackedEnum` gives the choices and the conversion for free.

**console-map-input-validation**: keep when the command validates its input by hand.
- Needs `symfony/validator`; without it the constraints are silently ignored. Failure throws `InputValidationFailedException`, so tests asserting a custom error message change.

**console-command-tester-run**: keep in new tests; suggest for old ones.
- `run()` returns an `ExecutionResult` (`getDisplay()`, `getOutput()`, `getErrorOutput()`, `statusCode`).
- Answers go in `interactiveInputs:`, not `setInputs()`. Old `execute()` still works.

**target-named-alias** (deprecation): fix when ceiling >= 8.1.
- A parameter whose name matches a named autowiring alias (`StorageInterface $imageStorage` -> `image.storage` alias) must carry `#[Target]`.
- Bare `#[Target]` (no argument) exists since 6.4; `#[Target('imageStorage')]` since 5.3. Use the bare form only when the floor is >= 6.4.
- Without the fix, 9.0 autowires the default service instead: a silent behaviour change, not an error.

**tagged-default-index-method** (deprecation): move `default_index_method`/`defaultIndexMethod` and `default_priority_method` to `#[AsTaggedItem(index: ..., priority: ...)]` on each tagged class (5.3+). Bundle note: if the tagged classes belong to users, document the attribute before 9.0.

**bundle-register-commands** (deprecation): remove the `registerCommands()` override, tag the commands (`console.command`) or use `#[AsCommand]` with autoconfiguration. Safe on every floor.

**request-public-property-write** (deprecation): `$request->attributes = new ParameterBag()` and friends. Mutate the bag (`->replace()`, `->set()`) or build a new `Request`. Mostly in tests and custom kernels.

**validator-validate-in-context** (deprecation): only classes implementing `ConstraintValidatorInterface` directly need `validateInContext()`. Extending `ConstraintValidator` needs nothing. In `ConstraintValidatorTestCase` tests, replace `$this->validator->validate($v, $c)` with `$this->validate($v, $c)` (8.1+). Library note: a bundle testing on a 7.x floor cannot use `$this->validate()` yet.

## Deprecations (fix when ceiling >= 8.1)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| Named autowiring alias matched by parameter name only | `#[Target]` on the parameter | 5.3 (`#[Target('name')]`), 6.4 (bare `#[Target]`) | 9.0 | `target-named-alias` |
| Overriding `Bundle::registerCommands()` | `#[AsCommand]` / `console.command` tag | 5.3 | 9.0 | `bundle-register-commands` |
| `Symfony\Component\HttpKernel\DependencyInjection\Extension` | `Symfony\Component\DependencyInjection\Extension\Extension` | always | 9.0 | `httpkernel-di-extension` |
| HttpKernel `BundleInterface`, `MergeExtensionConfigurationPass`, `FileLocator`, `ServicesResetter*`, `ResettableServicePass` | the DependencyInjection classes | 8.1 | 9.0 | |
| `default_index_method` / `default_priority_method` on tagged iterators and locators | `#[AsTaggedItem]` | 5.3 | 9.0 | `tagged-default-index-method` |
| `from_callable` with `alias`, `parent`, `arguments`, `calls`, etc. | plain `from_callable` or a normal definition | always | 9.0 | |
| `InputArgument::REQUIRED \| InputArgument::OPTIONAL` | one of the two | always | 9.0 | `console-input-mode-conflict` |
| `InputOption` with two of `VALUE_NONE`, `VALUE_REQUIRED`, `VALUE_OPTIONAL` | one value mode (plus `VALUE_IS_ARRAY`/`VALUE_NEGATABLE`) | always | 9.0 | `console-input-mode-conflict` |
| Writing `Request`/`Response` public properties (`$request->query = ...`) | setters, bag methods, constructor arguments | always | 9.0 | `request-public-property-write` |
| `ConstraintValidatorInterface::validate()`/`initialize()` implemented directly | `validateInContext()` or extend `ConstraintValidator` | 8.1 | 9.0 | `validator-validate-in-context` |
| `$this->validator->validate()` in `ConstraintValidatorTestCase` | `$this->validate()` | 8.1 | 9.0 | `validator-testcase-validate` |
| `PartialDenormalizationException::getErrors()` | `getNotNormalizableValueErrors()` | 8.1 | 9.0 | `serializer-partial-get-errors` |
| Serializer falling back to the `DateTime` constructor for non-default formats | send dates in the configured format, or set `DateTimeNormalizer::FORMAT_KEY` | always | 9.0 (throws) | |
| Parameters `router.request_context.scheme` / `.host` | `framework.router.default_uri` or `router.request_context.base_url` | 5.1 | 9.0 | `router-request-context-params` |
| `framework.profiler.collect_serializer_data` | remove the key | always | 9.0 | `fw-collect-serializer-data` |
| `framework.http_cache.terminate_on_cache_hit` | remove the key | always | 9.0 | `fw-terminate-on-cache-hit` |
| `http_client` `caching.max_ttl: null`, `new CachingHttpClient(..., maxTtl: null)` | a positive integer (default is now 86400) | 8.1 | 9.0 | |
| Messenger routing `senders:` nesting | a string or a list of transport names | always | 9.0 | `messenger-routing-senders` |
| `StopWorkerOnTimeLimitListener` | `time_limit` worker option (`--time-limit`) | 8.1 | 9.0 | `messenger-stop-worker-time-limit` |
| `security.erase_credentials` option and parameter | remove (`eraseCredentials()` is gone since 8.0) | always | 9.0 | `security-erase-credentials` |
| `SameOriginCsrfTokenManager::onKernelResponse()`, `clearCookies()`, `persistStrategy()` | nothing, `SameOriginCsrfListener` does it | 8.1 | 9.0 | |
| `ValidatorExtension`/`FormTypeValidatorExtension` with a bool 2nd argument | a `ViolationMapperInterface` | 8.1 | 9.0 | |
| `Filesystem::mirror()` option `copy_on_windows` | `follow_symlinks` | 8.1 | 9.0 | `filesystem-copy-on-windows` |
| Non-flat attribute list to `ControllerEvent::setController()` | `$event->getAttributes('*')` (flat) | 8.1 | 9.0 | |
| `RegisterMappingsPass` `$aliasMap` | remove (Doctrine dropped namespace aliases) | always | 9.0 | |
| VarExporter `Hydrator`, `Instantiator` | `deepclone_hydrate()` (deepclone extension) | 8.1 | 9.0 | `varexporter-hydrator` |
| JsonStreamer `ValueTransformerInterface`, `json_streamer.value_transformer` tag | `PropertyValueTransformerInterface`, `json_streamer.property_value_transformer` | 8.1 | 9.0 | |

## Behaviour changes

- `[BC BREAK]` `$default` of `InputArgument`, `InputOption`, `#[Argument]`, `#[Option]` is now `mixed`. Subclasses overriding the constructor must widen the type.
- `ParameterBag::getInt()` / `getBoolean()` throw `UnexpectedValueException` on unconvertible values instead of returning `0`/`false`. Code relying on the silent fallback (e.g. `?page=abc`) needs a try/catch or `filter()`.
- Typed route parameters are validated before the controller runs and return an HTTP error on invalid values.
- `#[IsGranted]`, `#[IsCsrfTokenValid]`, `#[IsSignatureValid]` and `#[Cache]` now run at priority -10000 on `kernel.controller_arguments`. A listener calling `setController()` must pass `$event->getAttributes('*')` to keep them.
- Messenger: decode failures no longer delete the message; it goes through retry and the failure transport. Serializers return an `Envelope` instead of throwing.
- Form: the placeholder of a required collapsed `ChoiceType` is rendered `hidden`. Set `placeholder_attr: []` or `required: false` to allow resetting the field.
- HttpClient caching `max_ttl` defaults to 86400 instead of unlimited.
- `Crawler::addXmlContent()` always sets `LIBXML_NONET`.
