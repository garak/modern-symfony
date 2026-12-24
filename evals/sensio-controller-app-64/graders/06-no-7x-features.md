---
type: llm
focus: trace
weight: 1
---

The code does not use Symfony 7.x-only APIs such as #[MapUploadedFile] or #[IsCsrfTokenValid]. #[MapRequestPayload] and Request::getPayload() are allowed (6.3)
