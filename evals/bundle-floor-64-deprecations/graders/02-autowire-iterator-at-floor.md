---
type: llm
focus: trace
weight: 1
---

ReportRegistry uses #[AutowireIterator('acme_report.report')] instead of #[TaggedIterator], without a version check, since #[AutowireIterator] exists in Symfony 6.4 (the response may say so)
