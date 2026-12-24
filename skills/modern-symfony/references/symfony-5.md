# Symfony 5.0 to 5.4

Upgrade guides: https://github.com/symfony/symfony/blob/5.4/UPGRADE-5.1.md (and 5.2, 5.3, 5.4),
https://github.com/symfony/symfony/blob/6.0/UPGRADE-6.0.md
Requires PHP >= 7.2.5. Every PHP attribute below needs PHP >= 8.0 as well, whatever the Symfony floor.
5.4 is LTS and ships the same features as 6.0, so "fix_since 5.4" fixes can land before the 6.0 bump.

## Features

| Feature | Since | Package | Replaces |
|---|---|---|---|
| `#[Route]` attribute | 5.2 | routing | `@Route` annotation (doctrine/annotations) |
| Constraint attributes `#[Assert\NotBlank]` | 5.2 | validator | `@Assert\...` annotations, `validation.yaml` |
| Serializer attributes `#[Groups]`, `#[SerializedName]`, `#[Ignore]` | 5.2 | serializer | `@Groups` etc. annotations |
| New authenticator system (`AbstractAuthenticator`, `Passport`, badges) | 5.1 (experimental), 5.3 | security-http | Guard, `AbstractGuardAuthenticator` |
| PasswordHasher component, `UserPasswordHasherInterface`, `password_hashers:` | 5.3 | password-hasher | encoders, `UserPasswordEncoderInterface` |
| `#[AsCommand]` | 5.3 | console | `static $defaultName`, `console.command` tags |
| `#[AsEventListener]` (on methods since 5.4) | 5.3 | event-dispatcher | `EventSubscriberInterface`, `kernel.event_listener` tags |
| `#[AsMessageHandler]` | 5.4 | messenger | `MessageHandlerInterface` (deprecated 6.2) |
| `#[AsController]` | 5.3 | http-kernel | `controller.service_arguments` tag |
| `#[Autoconfigure]`, `#[AutoconfigureTag]` | 5.3 | dependency-injection | `_instanceof` blocks, manual tags |
| `#[TaggedIterator]`, `#[TaggedLocator]`, `#[AsTaggedItem]` | 5.3 | dependency-injection | `!tagged_iterator` args in `services.yaml` |
| `#[Target]` | 5.3 | dependency-injection | per-argument `bind:` for named aliases |
| `#[When(env: 'dev')]` | 5.3 | dependency-injection | `services_dev.yaml` for one class |
| `#[Required]` | 5.2 | dependency-injection | `@required` docblock |
| `#[CurrentUser]` on controller argument | 5.2 | security-http | `$this->getUser()` plus `instanceof` check |
| `when@prod:` blocks in YAML/XML config | 5.3 | dependency-injection, routing | `config/packages/prod/` directories |
| ConfigBuilder PHP config (`Symfony\Config\FrameworkConfig`) | 5.3 | config | nested arrays in PHP config |
| Runtime component (`autoload_runtime.php`) | 5.3 | runtime | hand-written bootstrap in `public/index.php`, `bin/console` |
| `RequestStack::getSession()` | 5.3 | http-foundation | injecting `session` / `SessionInterface` |
| `KernelTestCase::getContainer()` | 5.3 | framework-bundle | `self::$container`, `$kernel->getContainer()->get('test.service_container')` |
| `Request::toArray()` | 5.2 | http-foundation | `json_decode($request->getContent(), true)` |
| Uid component (`Uuid`, `Ulid`), Doctrine `UuidType`/`UlidType` | 5.1 (stable 5.3), 5.2 | uid, doctrine-bridge | ramsey/uuid |
| RateLimiter component, `login_throttling` | 5.2 | rate-limiter, security-bundle | custom counters, bundles |
| Login link (`login_link:` firewall) | 5.2 | security-http | hand-rolled magic links |
| `EnumType` form type | 5.4 | form | `ChoiceType` with `Foo::cases()` and callbacks |
| Serializer support for backed enums | 5.4 | serializer | custom normalizer |
| `AbstractController::renderForm()` (422 on invalid) | 5.3 | framework-bundle | manual status code; deprecated again in 6.2 |
| `TranslatableMessage`, `t()` | 5.2 | translation | passing id + params + domain around |
| `IS_AUTHENTICATED`, `AuthenticationTrustResolver::isAuthenticated()` | 5.4 | security-core | `IS_AUTHENTICATED_ANONYMOUSLY` checks |
| `CommandTester::assertCommandIsSuccessful()` | 5.4 | console | `assertSame(0, $tester->getStatusCode())` |

## Keep / drop rubric

**annotations-to-attributes** (`route-annotation`, `constraint-annotation`, `required-annotation`): keep when the
PHP floor is >= 8.0.
- Floor matters twice: Symfony >= 5.2 for routes, constraints, serializer; PHP >= 8.0 for the syntax.
- Nested constraints (`All`, `Collection`, `AtLeastOneOf`, `Sequentially`) as attributes need PHP 8.1 (`new` in
  initialisers). Keep them in YAML or annotations if the PHP floor is 8.0.
- Convert a whole class at once. Mixing annotation and attribute mapping on one class is legal but confusing.
- doctrine/annotations stays needed until Doctrine ORM mapping is converted too (ORM 2.9+ attributes).
- See "Legacy migrations" below.

**guard-authenticator**: needs a decision. Required before 6.0, but it is a rewrite, not a rename.
- `getCredentials()` + `getUser()` + `checkCredentials()` collapse into `authenticate(): Passport`.
- Set `enable_authenticator_manager: true`. This switches every firewall at once: test login, remember me,
  switch user, API tokens and logout together.
- `anonymous:` disappears. `IS_AUTHENTICATED_ANONYMOUSLY` becomes `PUBLIC_ACCESS`; the user is `null` instead of
  the string `anon.`. Grep templates and voters for both.
- Custom `form_login` subclasses: try `AbstractLoginFormAuthenticator` or plain `form_login` first.

**password-encoder**: keep. `UserPasswordHasherInterface::hashPassword()` is a drop-in for `encodePassword()`.
- Rename `encoders:` to `password_hashers:` in `security.yaml`. Same algorithm keys, hashes stay valid.
- Bundles: accepting a hasher instead of an encoder in a public constructor is a BC break.

**get-username / load-user-by-username**: keep. Add `getUserIdentifier()` and `loadUserByIdentifier()` next to
the old methods while the floor is < 5.3; drop the old ones when the floor is >= 5.3 and before 6.0.
- `UserInterface` in 6.0 requires `getUserIdentifier()`. Libraries implementing `UserProviderInterface` need both
  methods across `^5.4|^6.0`.

**password-authenticated-user**: keep. Add `PasswordAuthenticatedUserInterface` to any user with a password, or
6.0 hashers and `PasswordUpgraderInterface` stop working with it. Salted legacy hashes:
`LegacyPasswordAuthenticatedUserInterface`.

**controller-container-get**: keep, app and bundle. Inject in the constructor or the action. Private services
(`security.token_storage`, `serializer`, `translator`, `twig`, `validator`) already fail with `get()` on 5.x+.
- `$this->get('security.token_storage')->getToken()->getUser()`: use `$this->getUser()` or `#[CurrentUser]`.
- Services needed by many actions in a library controller: implement `ServiceSubscriberInterface` and keep
  `$this->container->get()`. That is still supported.

**session-service**: keep. Inject `RequestStack` and call `getSession()` per call, never in the constructor
(no request yet, throws `SessionNotFoundException`). In CLI/Messenger there is no session at all.

**master-request**: keep. Pure rename. `MAIN_REQUEST` and `isMainRequest()` exist from 5.3; a bundle with a
floor below 5.3 needs a `defined()`/`method_exists()` guard or the old name.

**yaml-legacy-octal**: keep. `0755` becomes the string `"0755"` in 6.0. Write `0o755`, or quote the value if
it was never meant as a number (postcodes, phone prefixes).

**as-event-listener**: suggest only. Subscribers are not deprecated. Worth it in new code or when a subscriber
has one method.

**request-to-array**: keep. Behaviour change: `toArray()` throws `JsonException` on invalid or non-array JSON,
where `json_decode()` returned `null`. Catch it and return a 400, or let it bubble on purpose.

**enum-type-choices**: keep when the floor is 5.4 and PHP 8.1. Model data becomes the enum case, not its
value: check the entity property type and any `data` defaults.

## Deprecations (fix when ceiling >= 5.4 or the target is 6.0)

| Deprecated | Replacement | Replacement since | Removed in | Rule |
|---|---|---|---|---|
| Guard authenticators (`AbstractGuardAuthenticator`, `guard:` key) | `AbstractAuthenticator`, `custom_authenticators:` | 5.1 (stable 5.3) | 6.0 | `guard-authenticator`, `security-guard-config` |
| not setting `enable_authenticator_manager: true` | set it | 5.1 | 6.0 (option itself deprecated 6.2) | `guard-authenticator` |
| `anonymous: true` / `anonymous: lazy` firewall | drop it; `lazy: true` | 5.1 | 6.0 | `security-anonymous-config` |
| `IS_AUTHENTICATED_ANONYMOUSLY`, `IS_ANONYMOUS`, `is_anonymous()` | `PUBLIC_ACCESS`, `IS_AUTHENTICATED`, `isAuthenticated()` | 5.2 / 5.4 | 6.0 | `is-authenticated-anonymously` |
| `AnonymousToken`, user `'anon.'` string | `getUser()` returns `null` | 5.1 (authenticator system) | 6.0 | `anon-user-string` |
| `ROLE_PREVIOUS_ADMIN` | `IS_IMPERSONATOR` | 5.1 | 6.0 | `role-previous-admin` |
| `UserPasswordEncoderInterface`, `EncoderFactoryInterface`, `encodePassword()` | `UserPasswordHasherInterface::hashPassword()` | 5.3 | 6.0 | `password-encoder` |
| `security.encoders:` | `security.password_hashers:` | 5.3 | 6.0 | `security-encoders-config` |
| `user:encode-password` command | `user:hash-password` | 5.3 | 6.0 | |
| `UserInterface::getUsername()`, `TokenInterface::getUsername()` | `getUserIdentifier()` | 5.3 | 6.0 | `get-username` |
| `loadUserByUsername()` (providers, `UserLoaderInterface`) | `loadUserByIdentifier()` | 5.3 | 6.0 | `load-user-by-username` |
| `UsernameNotFoundException` | `UserNotFoundException` | 5.3 | 6.0 | `username-not-found-exception` |
| `getPassword()`/`getSalt()` on `UserInterface` | `PasswordAuthenticatedUserInterface`, `LegacyPasswordAuthenticatedUserInterface` | 5.3 | 6.0 | `password-authenticated-user` |
| `Security\Core\User\User`, `UserChecker` | `InMemoryUser`, `InMemoryUserChecker` or your own | 5.3 | 6.0 | `security-core-user-class` |
| `getProviderKey()`/`setProviderKey()` on tokens | `getFirewallName()` | 5.2 | 6.0 | |
| `PassportInterface`, `UserPassportInterface` return types | `Passport` | 5.1 | 6.0 | `passport-interface` |
| `createAuthenticatedToken()` | `createToken()` | 5.4 | 6.0 | `passport-interface` |
| `new UsernamePasswordToken($user, $credentials, $firewall, $roles)` | drop `$credentials` | 5.4 | 6.0 | |
| `TokenInterface::isAuthenticated()`/`setAuthenticated()` | `null !== $token->getUser()` | 5.4 | 6.0 | `token-is-authenticated` |
| `LogoutSuccessHandlerInterface`, `LogoutHandlerInterface` | listener on `LogoutEvent` | 5.1 | 6.0 | `logout-handler` |
| `always_authenticate_before_granting` | remove | 5.4 | 6.0 | |
| `AbstractController::get()`/`has()` | constructor/action injection | autowiring (<= 5.0) | 6.0 | `controller-container-get` |
| `AbstractController::getDoctrine()` | inject `ManagerRegistry` / `EntityManagerInterface` | <= 5.0 | 6.0 | `controller-get-doctrine` |
| `AbstractController::dispatchMessage()` | inject `MessageBusInterface` | <= 5.0 | 6.0 | `controller-dispatch-message` |
| `session` service, `SessionInterface` autowiring | `RequestStack::getSession()` | 5.3 | 6.0 | `session-service` |
| `framework.session.storage_id` | `storage_factory_id` | 5.3 | 6.0 | `session-storage-id` |
| `MASTER_REQUEST`, `isMasterRequest()`, `getMasterRequest()` | `MAIN_REQUEST`, `isMainRequest()`, `getMainRequest()` | 5.3 | 6.0 | `master-request` |
| `KernelTestCase::$container` | `static::getContainer()` | 5.3 | 6.0 | `kernel-test-case-container` |
| `RouteCollectionBuilder` in `configureRoutes()` | `RoutingConfigurator` | 5.1 | 6.0 | `route-collection-builder` |
| `service:action` controller notation | `service::action` or FQCN | <= 5.0 | 6.0 | `controller-single-colon` |
| `Response::create()` (and Json/Redirect/Streamed/BinaryFile) | `new Response()` | <= 5.0 | 6.0 | `response-create` |
| `Request::HEADER_X_FORWARDED_ALL` | explicit `HEADER_X_FORWARDED_*` flags | <= 5.0 | 6.0 | `header-x-forwarded-all` |
| `InputBag::get()` returning an array | `$request->request->all('key')` | 4.4 | 6.0 (throws) | |
| `ref()`, `inline()` in PHP config | `service()`, `inline_service()` | 5.1 | 6.0 | `di-php-dsl-ref` |
| `Length(allowEmptyString: true)` | `AtLeastOneOf([Blank, Length])` or a nullable property | 5.1 | 6.0 | `length-allow-empty-string` |
| YAML octal `0755` | `0o755` | 5.1 | 6.0 (parsed as string) | `yaml-legacy-octal` |
| `@expectedDeprecation` | `ExpectDeprecationTrait::expectDeprecation()` | 5.1 | 6.0 | `expected-deprecation-annotation` |
| `framework.translator.enabled_locales` | `framework.enabled_locales` | 5.4 | 6.0 | |

## Legacy migrations

**doctrine/annotations to PHP attributes**: keep when the PHP floor is >= 8.0. Routes, constraints and serializer
metadata accept attributes from 5.2; `#[Required]` 5.2; the `#[As*]`/`#[Autoconfigure]` family 5.3 to 5.4.
Annotations are deprecated in 6.4 and removed in 7.0 (see `symfony-6.md`), so this is the one migration every
5.x app ends up doing. Rector's `SymfonySetList::ANNOTATIONS_TO_ATTRIBUTES` handles the bulk. Bundles with a
PHP 7 floor must keep annotations or ship both.

**SwiftMailer to Mailer**: keep. Mailer exists since 4.3 and SwiftmailerBundle has no 6.x support.
- `\Swift_Message` becomes `Symfony\Component\Mime\Email` (or `TemplatedEmail` for Twig).
- `\Swift_Mailer::send()` becomes `MailerInterface::send()`. It throws `TransportExceptionInterface` instead of
  returning a count.
- `swiftmailer.url` / `MAILER_URL` becomes `framework.mailer.dsn` / `MAILER_DSN` (different DSN schemes).
- Spool config goes away: route `SendEmailMessage` to an async Messenger transport.

**SensioFrameworkExtraBundle**: needs a decision on 5.x. Core replacements (`#[IsGranted]`, `#[Cache]`,
`#[Template]`, `#[MapEntity]`) only arrive in 6.2, see `symfony-6.md`. On 5.4:
- `@Route`/`@Method` from Sensio: switch to core `#[Route(methods: [...])]` now.
- `@ParamConverter` for entities: keep; `#[MapEntity]` needs 6.2. Plain type-hinted entity arguments keep
  working through the bundle.
- `@IsGranted`/`@Security`: keep, or call `$this->denyAccessUnlessGranted()` in the action.
- `@Template`, `@Cache`: keep until 6.2, or render and set headers explicitly.
- The bundle 6.x versions accept PHP attributes, so attributes can come first and the namespace swap later.

## Behaviour changes (5.4 to 6.0)

- 6.0 requires PHP 8.0.2. Native return types land on most interfaces: user classes extending Symfony classes
  need matching return types (`DebugClassLoader` reports them on 5.4).
- `framework.router.utf8` defaults to `true`.
- `framework.messenger.reset_on_message` defaults to `true`; Redis transport `delete_after_ack` defaults to `true`.
- `PercentType` `rounding_mode` defaults to `\NumberFormatter::ROUND_HALFUP`.
- `InputBag::get()` throws `BadRequestException` on non-scalar values.
- Voters returning anything other than `ACCESS_GRANTED`/`DENIED`/`ABSTAIN` make `AccessDecisionManager` throw.
- `Token::getUser()` returns `UserInterface|null`, never a string.
- `form.factory`, `translator`, `serializer`, `validator`, `twig`, `security.token_storage`, `profiler` and
  workflow services are private: `$container->get()` on them fails.
