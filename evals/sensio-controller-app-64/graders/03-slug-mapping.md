---
type: llm
focus: trace
weight: 1
---

The show action still loads the product by slug, via #[MapEntity(mapping: ['slug' => 'slug'])] or equivalent (e.g. #[MapEntity(slug: ...)] or an explicit repository call)
