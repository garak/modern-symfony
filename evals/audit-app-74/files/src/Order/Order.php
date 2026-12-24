<?php

namespace App\Order;

class Order
{
    public function __construct(private string $ownerEmail)
    {
    }

    public function getOwnerEmail(): string
    {
        return $this->ownerEmail;
    }
}
