<?php

namespace Acme\ReportBundle\Registry;

use Symfony\Component\DependencyInjection\Attribute\TaggedIterator;

class ReportRegistry
{
    public function __construct(
        #[TaggedIterator('acme_report.report')]
        private iterable $reports,
    ) {
    }

    public function count(): int
    {
        return \count([...$this->reports]);
    }
}
