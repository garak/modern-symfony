<?php

namespace App\Command;

use App\User\UserImporter;
use Symfony\Component\Console\Command\Command;
use Symfony\Component\Console\Input\InputArgument;
use Symfony\Component\Console\Input\InputInterface;
use Symfony\Component\Console\Input\InputOption;
use Symfony\Component\Console\Output\OutputInterface;
use Symfony\Component\Console\Style\SymfonyStyle;

class ImportUsersCommand extends Command
{
    private UserImporter $importer;

    public function __construct(UserImporter $importer)
    {
        $this->importer = $importer;
        parent::__construct();
    }

    protected function configure(): void
    {
        $this
            ->setName('app:import-users')
            ->setDescription('Imports users from a CSV file')
            ->addArgument('file', InputArgument::REQUIRED, 'Path to the CSV file')
            ->addOption('dry-run', null, InputOption::VALUE_NONE, 'Do not write anything')
            ->addOption('batch-size', 'b', InputOption::VALUE_REQUIRED, 'Rows per flush', 100);
    }

    protected function execute(InputInterface $input, OutputInterface $output): int
    {
        $io = new SymfonyStyle($input, $output);
        $file = $input->getArgument('file');
        if (!is_readable($file)) {
            $io->error(sprintf('Cannot read %s', $file));

            return Command::FAILURE;
        }

        $count = $this->importer->import($file, (int) $input->getOption('batch-size'), (bool) $input->getOption('dry-run'));
        $io->success(sprintf('%d users imported', $count));

        return Command::SUCCESS;
    }
}
