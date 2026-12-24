# Symfony 8.2

Upgrade guide: https://github.com/symfony/symfony/blob/8.2/UPGRADE-8.2.md
Requires PHP >= 8.4. Released November 2026. Read "Behaviour changes" below before bumping: this minor changes more runtime behaviour than usual.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| `#[AsFormType]` on a data class + `#[FormField]` on its properties | 8.2 | form | a separate `AbstractType` whose `buildForm()` only lists the DTO's properties |
| Forms build readonly DTOs: constructor gets the field data, promoted readonly props get a new instance | 8.2 | form | `empty_data` closures calling `new Dto(...)`; mutable DTOs only for forms |
| `TypeInfoFormTypeGuesser`, `empty_data` guessed from non-nullable property types | 8.2 | form | explicit field types and `empty_data: ''` everywhere |
| `PolymorphicCollectionType`, `BoundsType`, `ChoiceType` `sort_choices` / `choice_help`, `FormEvents::POST_VALIDATE` | 8.2 | form | custom prototype juggling; `POST_SUBMIT` listeners that re-check validity |
| `#[AsWorkflow]`, `#[Place]`, `#[Transition]` + `WorkflowTrait` on the subject class | 8.2 | workflow | `framework.workflows` YAML definitions |
| `void` controllers return an empty 204 | 8.2 | http-kernel | `return new Response(null, Response::HTTP_NO_CONTENT)` |
| `#[Lock]` controller attribute, `LockInterface` argument injection | 8.2 | http-kernel | `LockFactory::createLock()` + `acquire()` + `release()` in the action |
| `#[RateLimit]` with `{name}` key placeholders, `if:`, `RateLimit` argument, recoverable exception | 8.2 | http-kernel | try/catch around `RateLimitExceededException`; manual keys |
| `#[RecoverableAttribute]`: a controller parameter receives the attribute's exception | 8.2 | http-kernel | `kernel.exception` listeners for one controller |
| `#[Serialize(map: ..., stream: ...)]`: map via ObjectMapper or stream JSON from a controller | 8.2 | http-kernel | `$objectMapper->map()` + `$this->json()`; `StreamedJsonResponse` by hand |
| New `HttpException` subclasses: `PaymentRequired`, `ContentTooLarge`, `TooEarly`, `NotImplemented`, etc. | 8.2 | http-kernel | `new HttpException(402)` |
| `#[Cache(target: 'CDN-Cache-Control')]`, `Response::cacheControl()` (RFC 9213) | 8.2 | http-kernel | `$response->headers->set('CDN-Cache-Control', ...)` |
| `#[MapEntity]` loading a list into an `array` argument, closures in `#[MapEntity]` | 8.2 | doctrine-bridge | `$repo->findBy()` in the action; `expr:` strings |
| `EntityExists` constraint | 8.2 | doctrine-bridge | custom validator querying the repository |
| Route keys `template`, `redirect_to_route`, `redirect_to`; `_query` default; `RequestContext::runWith()` | 8.2 | routing | `TemplateController` / `RedirectController` with `defaults:`; saving and restoring the request context |
| Docker-style sub-commands (`app user create` runs `app:user:create`); class-level `#[AsCommand]` grouping method commands | 8.2 | console | flat `app:user:create` names only |
| `InputOption::HIDDEN`, `InputOption::DEPRECATED`; enum arrays in `#[Argument]`/`#[Option]` via `@param list<Suit>` | 8.2 | console | `setHidden()` on the command; manual `array_map(Suit::from(...))` |
| `before:` / `after:` ordering on `#[AsEventListener]`, `#[AsMessageHandler]`, `#[AsTaggedItem]`, tags | 8.2 | event-dispatcher, messenger, dependency-injection | magic `priority:` numbers |
| `#[AsDecorator(within: ..., around: ...)]` decorator ordering | 8.2 | dependency-injection | `decoration_priority` numbers |
| `#[AsCallable]`, `#[AutowireClassMap]`, per-argument lazy proxy (`!lazy_proxy`, `@~`) | 8.2 | dependency-injection | wrapper services; hand-built class maps; lazy whole services |
| `#[AsMessageHandler(transport: ...)]`, `#[AsMessageMiddleware]`, bus `unwrap_exceptions`, handler `Envelope`/stamp arguments | 8.2 | messenger | `messenger.routing` for one handler; middleware lists in YAML; unwrapping `HandlerFailedException` |
| `messenger:consume --concurrency`, `--stop-when-empty`; outbox/inbox transports; `sync://` with retry | 8.2 | messenger | several worker processes; `--limit`/`--time-limit` workarounds |
| `#[AsCronTask(env: ..., stamps: ...)]`, `scheduler.schedules` stateful/locked config | 8.2 | scheduler | `#[When('prod')]` on the task class; `->stateful()` / `->lock()` in the provider |
| Security: `IS_AUTHENTICATED_RECENTLY`, `entry_point_path`, `user_checker_on_refresh`, `oidc_login` authenticator | 8.2 | security-bundle | custom entry points; custom voters comparing login timestamps; third-party OIDC bundles |
| Twig `logout_form()` / `logout_button()`, `impersonation_*` forms, `switch_user` with CSRF on a POST route | 8.2 | twig-bridge, security-bundle | GET `logout_path()` links and `?_switch_user=` GET links |
| `security.route_loader`: one import loads all firewall routes | 8.2 | security-bundle | `security.route_loader.logout` import |
| `MessengerAssertionsTrait`, `WebhookAssertionsTrait`, `KernelBrowser::sendWebhook()`, `loginUser()` on stateless firewalls | 8.2 | framework-bundle | fetching the `in-memory://` transport service and calling `getSent()` |
| `#[UseRecord]` + `RecorderHttpClient`: record and replay HTTP calls as HAR in tests | 8.2 | phpunit-bridge, http-client | hand-written `MockResponse` fixtures |
| Validator `Cron`, `Audio` constraints, `Callback(message: ...)` returning bool, `Valid(restrictGroups: ...)` | 8.2 | validator | `Callback` building violations; custom constraints |
| Serializer repeatable `#[SerializedName]`/`#[SerializedPath]` per group, `IGNORED_GROUPS`, `SKIP_INVALID_ATTRIBUTES` | 8.2 | serializer | separate DTOs per API version |
| Twig filters `sign_url`, `trans_html`, `normalize`; `trans_default_domain ... for _self` | 8.2 | twig-bridge | signing in the controller; `|raw` on translated HTML |
| `framework.session.isolate_attributes`, `session:clear` | 8.2 | framework-bundle | relying on in-place mutation of session objects |
| `debug:autoconfiguration`, `debug:roles`, `lint:expressions` | 8.2 | framework-bundle, security-bundle | `debug:security:role-hierarchy` |
| `Ulid`/`UuidV7::createBoundaries()`, `TimeOrderedUidInterface` | 8.2 | uid | computing min/max ids for a time range by hand |

## Keep / drop rubric

**as-form-type**: suggest only, for new forms or forms whose `buildForm()` is a flat list of `->add()` calls.
- Keep the `AbstractType` when it has listeners, conditional fields, `configureOptions()` logic or is reused with options.
- App only. Bundles cannot use it below an 8.2 floor.

**as-workflow**: suggest only.
- Moves the definition next to the subject class; `As*Listener` attributes in that class default to its workflow.
- Big refactor touching config, marking store and the profiler dump. Do it per workflow, never in bulk.

**void-controller-204**: keep when the action ends with `new Response(null, 204)` or `Response::HTTP_NO_CONTENT` and an empty body. Check no `kernel.view` listener exists that expects `null`.

**lock-attribute** / **rate-limit-attribute**: keep when the action only wraps its body in a lock or a limiter. Drop when the lock spans other code paths (commands, handlers) using the same key.

**event-dispatcher-contracts-alias** (deprecation): type `Symfony\Contracts\EventDispatcher\EventDispatcherInterface`.
- The contracts interface only has `dispatch()`. Services calling `addListener()` on the shared dispatcher must stop doing that anyway (see `compiled-dispatcher-add-listener`).
- Safe on every floor. Library note: changing a public constructor type to the narrower contract is fine for callers.

**compiled-dispatcher-add-listener** (deprecation): `event_dispatcher` is now a `CompiledEventDispatcher`.
- In tests, register a listener service in the test container instead of `addListener()` on the shared one.
- At runtime, wrap it: `new ScopedEventDispatcher($dispatcher)` (8.2+), add listeners there, dispatch through it.

**session-attribute-mutation** (deprecation): `$session->get('cart')->add($item)` no longer persists in 9.0. Read, mutate, then `$session->set('cart', $cart)`. Opt in early with `framework.session.isolate_attributes: true`.

**fw-redirect-template-controller** (deprecation): replace `controller: Symfony\Bundle\FrameworkBundle\Controller\RedirectController` with `redirect_to_route:` / `redirect_to:` and `TemplateController` with `template:` in routes. Keys exist only from 8.2: a bundle on a lower floor can point at `Symfony\Component\Routing\Controller\RedirectController` only from 8.2 too, so keep the old class until the floor is 8.2.

**access-control-many-roles** (deprecation): `roles: [ROLE_A, ROLE_B]` meant "any of". Rewrite as `allow_if: "is_granted('ROLE_A') or is_granted('ROLE_B')"`, or add a parent role in `role_hierarchy`. A rule with both `roles` and `allow_if`: fold the roles into `allow_if`.

**scheduler-schedule-with** (deprecation): `->with()` returned a new empty schedule and dropped lock and state. Use `->add()` on the same schedule, or `clone` it.

**fw-config-root-keys**: suggest only. `framework.messenger`, `framework.cache`, etc. keep working as aliases. Moving to root keys (`messenger:`, `asset:`, `translation:`, `workflow:`) is churn with no runtime gain; `debug:config framework messenger` no longer resolves, use `debug:config messenger`.

## Deprecations (fix when ceiling >= 8.2)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| `Symfony\Component\EventDispatcher\EventDispatcherInterface` autowiring alias | `Symfony\Contracts\EventDispatcher\EventDispatcherInterface` | always | 9.0 | `event-dispatcher-contracts-alias` |
| `addListener()`/`addSubscriber()`/`remove*()` on the `event_dispatcher` service | listener services, or a `ScopedEventDispatcher` | 8.2 | 9.0 | `compiled-dispatcher-add-listener` |
| Mutating a session attribute without `set()` | `$session->set()` after the change | always | 9.0 | `session-attribute-mutation` |
| `UriSigner::sign($uri)` with no expiration and no default | `sign($uri, $expiration)` or `framework.uri_signer.expiration` | 7.1 (argument), 8.2 (default) | 9.0 | `uri-signer-no-expiration` |
| FrameworkBundle `RedirectController` / `TemplateController` | route keys `redirect_to_route`, `redirect_to`, `template` | 8.2 | 9.0 | `fw-redirect-template-controller` |
| FrameworkBundle `Routing\RouteLoaderInterface` | `#[AsRouteLoader]` (Routing) | 8.2 | 9.0 | `fw-route-loader-interface` |
| FrameworkBundle `Routing\Attribute\AsRoutingConditionService` | `Symfony\Component\Routing\Attribute\AsRoutingConditionService` | 8.2 | 9.0 | `fw-as-routing-condition-service` |
| FrameworkBundle cache, router, translation, serializer, validator warmers and commands | the component counterparts | 8.2 | 9.0 | |
| `render_hinclude()`, `framework.fragments.hinclude_default_template`, `HIncludeFragmentRenderer` | `render_esi()`, `render()` or UX Turbo frames | always | 9.0 | `render-hinclude` |
| `framework.ide` | `SYMFONY_IDE` env var | 6.1 | 9.0 | `fw-ide-option` |
| `security.route_loader.logout` route import | `security.route_loader` | 8.2 | 9.0 | `security-route-loader-logout` |
| Access control rule with several `roles` | `allow_if` or `role_hierarchy` | always | 9.0 | `access-control-many-roles` |
| Access control rule with both `allow_if` and `roles` | `allow_if` only | always | 9.0 | `access-control-roles-and-allow-if` |
| `remember_me` option on `form_login`, `json_login`, `login_link`, `access_token` | remove (no effect) | always | 9.0 | `security-authenticator-remember-me-option` |
| `oidc` token handler without `enforce_at_jwt_type` | set it (`true` recommended, default in 9.0) | 8.2 | 9.0 | |
| `debug:security:role-hierarchy` | `debug:roles --format=mermaid` | 8.2 | 9.0 | |
| `migrate_from` on `plaintext`, `pbkdf2`, `sha512`-style hashers | `auto` hasher | always | 9.0 | |
| Custom `TokenInterface` without `get/setAuthenticationProofs()`; custom trust resolver without `isAuthenticatedRecently()` | extend `AbstractToken` / implement the methods | 8.2 | 9.0 | |
| `AccessDecisionManager::decide()` with several attributes | one attribute per call | always | 9.0 | |
| ExpressionLanguage `constant()` / `enum()` in a custom `ExpressionLanguage` | `ConstantFunctionProvider` listing allowed constants | 8.2 | 9.0 | `expression-language-constant` |
| `RedispatchMessageHandler`, `RedispatchMessage` outside schedules | `$bus->dispatch($msg, [new TransportNamesStamp('async')])` | 6.2 | 9.0 | `messenger-redispatch-message` |
| Signing only messages whose handler has `sign`; `SigningSerializer` with a type list | `sign: true` on the transport | 8.2 | 9.0 | |
| `scheduler.use_messenger_routing` not set | set it (defaults to `true` in 9.0) | 8.2 | 9.0 | |
| `Schedule::with()` | `->add()` on the schedule, or `clone` | always | 9.0 | `scheduler-schedule-with` |
| `new Schedule($dispatcher)` | `new Schedule()` (listeners live on the schedule) | always | 9.0 | `scheduler-schedule-dispatcher` |
| `JsonStreamWriter` / `JsonStreamReader` autowiring | `StreamWriterInterface` / `StreamReaderInterface` | 7.3 | 9.0 | `json-streamer-concrete-alias` |
| Mailer/Notifier webhook parser aliases; Webhook `RequestParser` alias | `RequestParserInterface` + `#[Target('mailer.mailgun')]` / `#[Target('webhook')]` | 8.2 | 9.0 | |
| S/MIME sent unencrypted when a recipient has no certificate | `mailer.smime_encrypter.on_missing_certificate: fail\|encrypt\|skip` | 8.2 | 9.0 | |
| Non-boolean `Dsn::getBooleanOption()` values, `verify_peer`/`auto_tls` | `true`/`false`, `1`/`0`, `yes`/`no`, `on`/`off` | always | 9.0 (throws) | |
| `DoctrineCloseConnectionMiddleware`, `DoctrineOpenTransactionLoggerMiddleware` | `DoctrineDbal*Middleware` (arguments differ) | 8.2 | 9.0 | `doctrine-orm-messenger-middleware` |
| Serializer: denormalising a non-list into a `list` property; a key by PHP name when a name converter maps it | send a list; send the serialised name | always | 9.0 (throws / ignored) | |
| `TimezoneType` `regions` option | remove (no effect since 5.0) | always | 9.0 | `form-timezone-regions` |
| `FormTypePasswordHasherExtension`, `PasswordHasherListener::registerPassword()`/`hashPasswords()` | `hash_property_path` with the validator extension | 8.2 | 9.0 | |
| `Path::isBasePath('', ...)` | `Path::isBasePath('/', ...)` | always | 9.0 | `path-is-base-path-empty` |
| Extending `ServicesResetter` | implement `ServicesResetterInterface` | 8.1 | 9.0 | |

## Behaviour changes

Config and container:
- Bundle options that pick services or shape the container (`router.utf8`, `property_access.magic_get`, `security.firewalls.*.stateless`, `framework.test`, `framework.disallow_search_engine_index`, `asset_mapper.server`, any `enabled:` of `canBeEnabled()` sections) now resolve env vars at compile time. `enabled: '%env(bool:FOO)%'` really disables now, and compilation fails when `FOO` is undefined at build time. Rebuild the container when these vars change. `debug:container --env-vars` shows an "Inlined" column.
- Most `framework.*` sections moved to component bundles, still reachable as `framework.*` aliases. `ValidationBundle` no longer enables the validator because forms are enabled: set `validation.enabled` explicitly if needed.
- Secrets vault: no vault directory at build time means no vault env loader, and `framework.secret` is no longer derived from `SYMFONY_DECRYPTION_SECRET`.
- `[BC BREAK]` `#[AutowireCallable]` / `#[AutowireMethodOf]` are lazy by default; pass `lazy: false` to keep eager instantiation.
- `[BC BREAK]` `priority` on `#[AsEventListener]`, `#[AsMessageHandler]`, `#[AsDecorator]`, `#[AsTagDecorator]`, Workflow `As*Listener` is `?int` = `null`. Code reading it: `$attr->priority ?? 0`.
- `event_dispatcher` is a `CompiledEventDispatcher`; `TraceableEventDispatcher` bypasses custom `dispatch()` logic in debug.

HTTP:
- `void` controllers return 204 unless a `kernel.view` listener sets a response.
- 4xx exceptions are logged at `warning`, not `error`: a `fingers_crossed` handler with `action_level: error` no longer triggers on them.
- `router.strict_requirements` defaults to `null` in non-debug: invalid parameters generate a URL instead of throwing.
- Scheme redirects are answered by `RouterListener` at priority 32; the firewall no longer runs on them.
- HttpClient no longer follows `https://` to `http://` redirects. `http_version: 2.0` now requires HTTP/2.
- 308 `RedirectResponse` loses its default `Cache-Control: no-cache, private`; `#[Cache]` now applies to 308.
- `SerializerErrorRenderer` serves problem documents as `application/problem+json`.
- `#[RateLimit]` consumes on `kernel.controller`, before `#[IsGranted]`, so denied requests consume tokens.

Security:
- Failed `#[IsCsrfTokenValid]` throws `Security\Http\Exception\InvalidCsrfTokenException` (403), not the `Security\Core` one: no login redirect, update `catch` blocks.
- `AccessTokenAuthenticator` becomes the entry point when no other exists (401 with `WWW-Authenticate: Bearer`), and its 401 bodies are no longer empty.
- Unknown usernames cost a password hash (anti-enumeration); add `login_throttling` if CPU matters.
- `framework.test` lowers bcrypt/argon2 costs and disables `NotCompromisedPassword` unless configured.
- `#[IsGranted]` subjects reading a `#[MapRequestPayload]` argument now receive the mapped object.

Console, forms, messaging, tests:
- Console exits with 128 + signal (130, 143) when stopped by a signal. Systemd units need `SuccessExitStatus=143` or a `SIGTERM` handler.
- `app:import users` runs `app:import:users` if that command exists; use `app:import -- users` for the argument.
- Console commands start with `framework.default_locale`, not the php.ini locale.
- `CollectionType` builds entries from view data; `allow_delete`/`delete_empty` act on view data.
- `asset_mapper.missing_import_mode` defaults to `strict` in debug: a missing import throws. Set `warn` to keep the old behaviour.
- `RedispatchMessage` with no transport now goes to the configured senders. Batch handlers flush in their own dispatch.
- `KernelTestCase` reads `KERNEL_CLASS`, `APP_ENV`, `APP_DEBUG` from `$_SERVER` first: use `<server>` instead of `<env>` in `phpunit.dist.xml`.
- Test session storage defaults to `mock_file`; `kernel.test_state` services are cleared between tests; BrowserKit assertions are no longer verbose; mailer assertions see emails from earlier requests of the same client.
- `UniqueEntity` throws on array or to-many fields with the default `findBy`. `File` checks `extensions` and `mimeTypes` independently.
- Serializer: `SerializedName` now applies to `$isActive`/`isActive()` props (context keys become `isActive`); PHPDoc types are inherited from parents, so overridden props may start denormalising to objects.
