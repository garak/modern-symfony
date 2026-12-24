# Symfony 6.0 to 6.4

Upgrade guides: https://github.com/symfony/symfony/blob/6.4/UPGRADE-6.1.md (also 6.2, 6.3, 6.4) and
https://github.com/symfony/symfony/blob/7.0/UPGRADE-7.0.md
Requires PHP >= 8.0.2 (6.0), PHP >= 8.1 (6.1 to 6.4). 6.4 is LTS. 6.0 added no features: it is 5.4 minus
deprecated code, plus native types.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| `#[MapEntity]` + `EntityValueResolver` | 6.2 | doctrine-bridge | Sensio `@ParamConverter` / `#[ParamConverter]`, `$repo->find($id)` + 404 in the action |
| `#[IsGranted]` (`Security\Http\Attribute`), expressions and subject | 6.2 | security-http | Sensio `@IsGranted` / `@Security`, `denyAccessUnlessGranted()` as the first line |
| `#[Template]` (`Bridge\Twig\Attribute`) | 6.2 | twig-bridge | Sensio `@Template` |
| `#[Cache]` (`HttpKernel\Attribute`) | 6.2 | http-kernel | Sensio `@Cache`, manual `setPublic()/setMaxAge()/setSharedMaxAge()` |
| `#[MapRequestPayload]` | 6.3 | http-kernel | `json_decode($request->getContent())` or `$serializer->deserialize()` + `$validator->validate()` + 422 |
| `#[MapQueryString]` | 6.3 | http-kernel | building a filter DTO from `$request->query->all()` |
| `#[MapQueryParameter]` (backed enums 6.4) | 6.3 | http-kernel | `$request->query->getInt('page', 1)` and friends |
| `Request::getPayload()` | 6.3 | http-foundation | `json_decode($request->getContent(), true)` / `$request->request` switch for JSON vs form |
| `ParameterBag::getString()`, `getEnum()` | 6.3 | http-foundation | `(string) $bag->get()`, `Enum::from($bag->get())` |
| Backed enum, `DateTime*`, `Uid` controller arguments | 6.1 | http-kernel | `Status::from($status)`, `Uuid::fromString($id)` inside the action |
| `ValueResolverInterface`, `#[ValueResolver]`, `#[AsTargetedValueResolver]` | 6.2 / 6.3 | http-kernel | `ArgumentValueResolverInterface` with `supports()` |
| `#[Autowire]` (value, `%param%`, `service:`, `expression:`) | 6.1 | dependency-injection | `bind:` / `arguments:` entries in `services.yaml` |
| `#[Autowire(lazy: true)]`, nested autowire attributes | 6.3 | dependency-injection | `lazy: true` in YAML |
| `#[AsDecorator]` + `#[AutowireDecorated]` | 6.1 / 6.3 | dependency-injection | `decorates:` + `@.inner` in YAML |
| `#[AsAlias]` | 6.3 | dependency-injection | `App\FooInterface: '@App\Foo'` alias lines |
| `#[Exclude]` | 6.3 | dependency-injection | `exclude:` globs for one class |
| `#[AutowireCallable]`, `#[AutowireServiceClosure]` | 6.3 | dependency-injection | a service locator or subscriber for one lazy service |
| `#[AutowireLocator]`, `#[AutowireIterator]` | 6.4 | dependency-injection | `!tagged_locator` / `!tagged_iterator` in YAML |
| `#[Target]` without argument | 6.4 | dependency-injection | relying on the parameter name to pick a named alias |
| Clock: `ClockInterface`, `MockClock` (6.2); `Clock`, `now()`, `ClockAwareTrait` (6.3); `DatePoint` (6.4) | 6.2 | clock | `new \DateTimeImmutable()` in services, `ClockMock` |
| `#[WithHttpStatus]`, `#[WithLogLevel]` on exceptions | 6.3 | http-kernel | `framework.exceptions` config, `HttpException` subclasses only for the status |
| `Symfony\Bundle\SecurityBundle\Security` with `login()`, `logout()`, `getFirewallConfig()` | 6.2 | security-bundle | `Core\Security`, `UserAuthenticatorInterface::authenticateUser()`, manual logout |
| `access_token` authenticator (OIDC handlers 6.3) | 6.2 | security-bundle | custom `AbstractAuthenticator` reading `Authorization: Bearer` |
| `#[AsMessageHandler]` on methods | 6.1 | messenger | `MessageSubscriberInterface::getHandledMessages()` |
| Scheduler (experimental 6.3, stable 6.4) | 6.3 | scheduler | crontab entries calling `bin/console` |
| AssetMapper + importmap (experimental 6.3, stable 6.4) | 6.3 | asset-mapper | Webpack Encore, Node build step |
| `Requirement::*` constants, `EnumRequirement` (`POSITIVE_INT` 6.2) | 6.1 | routing | hand-written `\d+`, UUID regexes in `requirements:` |
| `Symfony\Component\Routing\Attribute\Route` | 6.4 | routing | `Routing\Annotation\Route` (aliases deprecated 7.4) |
| `#[When]` validator constraint | 6.2 | validator | `Callback` / `Expression` for conditional rules |
| `PasswordStrength`, `NoSuspiciousCharacters` constraints | 6.3 | validator | custom constraints, zxcvbn wrappers |
| `AbstractBundle` | 6.1 | http-kernel | `Extension` + `Configuration` classes (bundles) |
| `StreamedJsonResponse` | 6.2 | http-foundation | building huge arrays for `JsonResponse` |
| `app.current_route`, `app.current_route_parameters` in Twig | 6.2 | twig-bridge | `app.request.attributes.get('_route')` |
| Workflow listener attributes (`#[AsGuardListener]` and others) | 6.4 | workflow | `workflow.<name>.guard` event names in subscribers |
| `UuidV7` (default in 7.0) | 6.2 | uid | `UuidV6`/`UuidV4` for sortable ids |

Login throttling (`login_throttling:`) and `#[AsMessageHandler]` on classes predate 6.x: see `symfony-5.md`.

## Keep / drop rubric

**sensio-param-converter / sensio-is-granted-security / sensio-template-cache**: keep, top priority before 7.0. `sensio/framework-extra-bundle` is abandoned.
- `@ParamConverter` -> `#[MapEntity]`. Plain `{id}` routes resolve without the attribute through
  DoctrineBundle's `EntityValueResolver` (DoctrineBundle >= 2.8 registers it). Mapping by other fields needs
  `#[MapEntity(mapping: [...])]` or `expr:`. Check `doctrine.orm.controller_resolver` config.
- `@Security("is_granted('X') and ...")` -> `#[IsGranted(new Expression('...'))]`. `@IsGranted('X', subject="post")` ->
  `#[IsGranted('X', subject: 'post')]`. Status code on deny: `statusCode:` (exceptionCode needs 6.3).
- `@Template` -> `#[Template('path.html.twig')]`. The template name is no longer guessed: spell it out.
- `@Cache` -> `#[Cache]`, same options. Remove the bundle and its config file when the last one goes.

**map-request-payload**: keep for new JSON endpoints, suggest for existing ones.
- Validation runs automatically; failure returns 422 (configurable with `validationFailedStatusCode` from 6.4).
- Changes error response shape: clients that parse your old error JSON break. Tests asserting 400 now get 422.
- DTOs need public props or constructor promotion; missing fields become `null` unless the DTO forbids it.

**request-get-payload**: keep. `$request->getPayload()` returns an `InputBag` for JSON and form bodies alike.
Nested arrays come back through `->all('key')`, not `->get('key')` (which rejects non-scalars). Keep
`toArray()` when a plain array is wanted.

**autowire-attributes**: suggest only. Moving `bind:`/`arguments:` out of `services.yaml` into `#[Autowire]` is a
style choice. Worth it for one-off scalars. Keep global `bind:` for values many services share. `env:`/`param:`
named arguments: check they exist at the floor, the `'%env(FOO)%'` string form works from 6.1.

**as-decorator-attribute** (also `#[AsAlias]`, `#[Exclude]`): keep for new code. Do not mix a YAML definition and an attribute for the
same service: YAML wins silently. Library note: attributes on bundle classes only apply when the app autoconfigures
the bundle's namespace, which it usually does not. Bundles keep explicit service definitions.

**clock**: suggest only. Swap `new \DateTimeImmutable()` for `$this->clock->now()` in services that tests need to
freeze. Ripples into constructor signatures and every test that builds the service. Entities stay as they are.

**scheduler**: needs a decision. Replaces cron with a long-running `messenger:consume scheduler_<name>` worker.
Needs Messenger, a supervisor, and a lock for multi-host setups. Do not migrate crontabs without the user agreeing.

**encore-to-asset-mapper**: needs a decision. Drops the Node build. No TypeScript, JSX or Sass without extra bundles.
Removing Encore touches templates (`encore_entry_*` -> `importmap()`), CI and deploy. Never apply automatically.

**with-http-status**: keep. `#[WithHttpStatus(404)]` on a domain exception avoids the `framework.exceptions` map.

**security-core-security-class**: keep. `Core\Security` -> `SecurityBundle\Security`: same `getUser()`, `isGranted()`,
`getToken()`. Pure import swap, plus `login()`/`logout()` if the code did that by hand.

**messenger-handler-interface**: keep. Remove `implements MessageHandlerInterface`, add `#[AsMessageHandler]`.
`MessageSubscriberInterface` -> one `#[AsMessageHandler]` per method; options (`bus`, `fromTransport`,
`priority`) become attribute arguments. Check `messenger:debug` before and after.

**di-container-aware**: keep, can be large. Replace `$this->container->get('x')` with constructor injection. For many
lazy services, use `ServiceSubscriberInterface` or `#[AutowireLocator]` (6.4). Doctrine fixtures using the container
lose `ContainerAwareLoader` in 7.0.

**docblock-symfony-annotations**: keep, required for 7.0. Docblock `@Route`, `@Assert\*`, `@Groups`,
`@SerializedName`, `@Ignore`, `@MaxDepth` -> PHP attributes (available since 5.2). Then set
`framework.annotations: false`, rename `enable_annotations` to `enable_attributes`, route `type: annotation` ->
`type: attribute` (6.1), and drop `doctrine/annotations` if nothing else needs it. Nested `@Assert\All({...})`
needs care: attribute form is `#[Assert\All([new Assert\NotBlank()])]`.

**serializer-extends-final-normalizer**: keep before 7.0. Classes extending `ObjectNormalizer` & co must decorate:
inject `#[Autowire(service: 'serializer.normalizer.object')] NormalizerInterface&DenormalizerInterface`.
Add `getSupportedTypes()` in the same edit. Library note: `getSupportedTypes()` needs 6.3, so `^5.4|^6.0` bundles
keep `CacheableSupportsMethodInterface` alongside it.

**framework-7-config-defaults**: keep. Set every option from the 6.4 list explicitly (recipes do it). Setting them to
the 7.0 values early is the real upgrade: `http_method_override: false` breaks `_method` form overrides,
`cookie_samesite: lax` and `cookie_secure: auto` can break cross-site embeds and plain-HTTP dev setups.

## Deprecations (fix when ceiling >= 6.1)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| `Command::$defaultName`, `$defaultDescription` (6.1) | `#[AsCommand]` | 5.3 | 7.0 | `command-default-name` |
| not setting `framework.http_method_override` (6.1) | set it, `false` in 7.0 | 6.1 | 7.0 | |
| `framework.messenger.reset_on_message` (6.1) | remove, `--no-reset` | 6.1 | 7.0 | |
| `ContextAwareNormalizerInterface`, `ContextAwareDenormalizerInterface` (6.1) | `NormalizerInterface` / `DenormalizerInterface` with `$context` | 6.1 | 7.0 | `serializer-context-aware-interface` |
| `ExpressionLanguageSyntax` constraint (6.1) | `ExpressionSyntax` | 6.1 | 7.0 | |
| `Request::getContentType()` (6.2) | `getContentTypeFormat()` | 6.2 | 7.0 | `request-get-content-type` |
| `Symfony\Component\Security\Core\Security` (6.2) | `Symfony\Bundle\SecurityBundle\Security` | 6.2 | 7.0 | `security-core-security-class` |
| `Security::LAST_USERNAME`, `AUTHENTICATION_ERROR`, `ACCESS_DENIED_ERROR` | `SecurityRequestAttributes::*` | 6.4 | 7.0 | `security-request-attribute-constants` |
| `security.enable_authenticator_manager` (6.2) | remove | 6.0 | 7.0 | `security-enable-authenticator-manager` |
| `AbstractController::renderForm()` (6.2) | `render()` with the form | 6.2 | 7.0 | `controller-render-form` |
| `ArgumentValueResolverInterface` (6.2) | `ValueResolverInterface` | 6.2 | 7.0 | `argument-value-resolver-interface` |
| `MessageHandlerInterface`, `MessageSubscriberInterface` (6.2) | `#[AsMessageHandler]` | 5.4 (methods 6.1) | 7.0 | `messenger-handler-interface` |
| `ObjectNormalizer` / `PropertyNormalizer` autowiring aliases (6.2) | type-hint `NormalizerInterface` | any | 7.0 | |
| `Email::attachPart()` (6.2) | `addPart()` | 6.2 | 7.0 | `mime-attach-part` |
| `Email` constraint `loose` mode (6.2) | `html5` | 5.4 | 7.0 | `validator-email-loose-mode` |
| `RequestMatcher`, `ExpressionRequestMatcher` (6.2) | `ChainRequestMatcher`, `RequestMatcher\*` | 6.2 | 7.0 | |
| YAML `!php/const:` tag in keys (6.2) | `!php/const` | 3.4 | 7.0 | |
| `@required` docblock (6.3) | `#[Required]` | 5.2 | 7.0 | `di-required-annotation` |
| `#[MapDecorated]` (6.3) | `#[AutowireDecorated]` | 6.3 | 7.0 | `di-map-decorated` |
| `CacheableSupportsMethodInterface` (6.3) | `getSupportedTypes(?string $format)` | 6.3 | 7.0 | `serializer-cacheable-supports-method` |
| extending `ObjectNormalizer`, `DateTimeNormalizer` and 8 other normalizers (6.3) | decoration | any | 7.0 (final) | `serializer-extends-final-normalizer` |
| Doctrine event subscribers on `ContainerAwareEventManager` (6.3) | `#[AsDoctrineListener]` / `doctrine.event_listener` tag | DoctrineBundle | 7.0 | `doctrine-event-subscriber` |
| date/time form types without `widget` (6.3) | set `'widget' => 'single_text'` | any | 7.0 (default flips) | `form-date-widget-unset` |
| `Messenger\Transport\InMemoryTransport` (6.3) | `Transport\InMemory\InMemoryTransport` | 6.3 | 7.0 | `messenger-in-memory-transport-namespace` |
| `Http\Client\HttpClient` service (6.3) | `Psr\Http\Client\ClientInterface` | any | 7.0 | |
| `Twig_Environment` autowiring alias (6.3) | `Twig\Environment` | any | 7.0 | |
| `logout.csrf_token_generator` (6.3) | `logout.csrf_token_manager` | 6.3 | 7.0 | `security-logout-csrf-token-generator` |
| SecurityBundle enabled without firewalls (6.3) | configure one, or remove the bundle | any | 7.0 | |
| `ContainerAwareInterface`, `ContainerAwareTrait` (6.4) | constructor injection, service subscriber | any | 7.0 | `di-container-aware` |
| Doctrine annotations integration (6.4) | PHP attributes, `framework.annotations: false` | 5.2 | 7.0 | `docblock-symfony-annotations` |
| `enable_annotations` for validation/serializer (6.4) | `enable_attributes` | 6.4 | 7.0 | `framework-enable-annotations-option` |
| routing `type: annotation`, `routing.loader.annotation*` (6.4) | `type: attribute` | 6.1 | 7.0 | `routing-type-annotation` |
| not setting the 6.4 `framework` defaults (6.4) | set them explicitly | 6.4 | 7.0 | |
| `require_previous_session` (6.4) | remove | any | 7.0 | |
| `HttpKernel\UriSigner` (6.4) | `HttpFoundation\UriSigner` | 6.4 | 7.0 | |
| `HandlerFailedException::getNestedExceptions()`, `...OfClass()` (6.4) | `getWrappedExceptions()` | 6.4 | 7.0 | `messenger-nested-exceptions` |
| `PostSetDataEvent::setData()`, `PostSubmitEvent::setData()` (6.4) | `PreSetDataEvent` / `PreSubmitEvent` / `SubmitEvent` | any | 7.0 (throws) | |
| Templating component (6.4) | Twig | any | 7.0 | |

## Behaviour changes

- 6.1: public and protected properties of Symfony classes are treated as final. Overriding one in a subclass
  is reported by `DebugClassLoader`; set the value in the constructor.
- 6.2: `UserBadge` rejects identifiers over 4096 characters. `JsonLoginAuthenticator` rejects empty username or
  password.
- 6.3: HttpClient requires TLS 1.2 minimum by default (`crypto_method` to lower it). Default user agent strings
  changed: anything matching on `Symfony HttpClient/Curl` breaks.
- 6.4 [BC break]: `HeaderBag::getDate()`, `Response::getDate()`, `getExpires()`, `getLastModified()` return
  `DateTimeImmutable`. Code calling `->modify()` on the result and ignoring the return value silently stops working.
- 6.4: `AbstractController::render()` no longer calls `renderView()`. Overrides of `renderView()` in a base
  controller are skipped for `render()`.
- 6.4 [BC break]: `DefaultLoginRateLimiter` requires a `$secret` argument (custom limiter services only).
- 7.0: `ParameterBag::getInt()`/`getBoolean()` throw on invalid values instead of returning `0`/`false`
  (deprecated in 6.3). `$request->query->getInt('page')` with `?page=abc` now gives a 400 via `BadRequestException`
  on `InputBag`.
- 7.0: ExpressionLanguage `in` / `not in` use strict comparison. Security expressions and `#[IsGranted]` with
  `in` on mixed string/int arrays change result.
- 7.0: `framework` defaults flip (see the 6.4 table): `uid.default_uuid_version` 7 changes new ids generated by
  `UuidFactory`; `validation.email_validation_mode: html5` rejects some addresses `loose` accepted.
