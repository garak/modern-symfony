<?php

namespace Acme\ReportBundle\Security;

use Symfony\Component\Security\Core\User\UserInterface;

class ApiUser implements UserInterface
{
    public function __construct(private string $key, private ?string $secret = null)
    {
    }

    public function getUserIdentifier(): string
    {
        return $this->key;
    }

    public function getRoles(): array
    {
        return ['ROLE_API'];
    }

    public function eraseCredentials(): void
    {
        $this->secret = null;
    }
}
