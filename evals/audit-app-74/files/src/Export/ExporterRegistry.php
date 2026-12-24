<?php

namespace App\Export;

use Symfony\Component\DependencyInjection\Attribute\TaggedIterator;

final class ExporterRegistry
{
    public function __construct(
        #[TaggedIterator('app.exporter')]
        private iterable $exporters,
    ) {
    }

    public function names(): array
    {
        $names = [];
        foreach ($this->exporters as $exporter) {
            $names[] = $exporter::class;
        }

        return $names;
    }
}
