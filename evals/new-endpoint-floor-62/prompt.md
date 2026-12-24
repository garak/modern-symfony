---
tags: [skill-creator]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

Add an endpoint POST /api/newsletter that takes JSON {"email": "..."}, validates the email and returns 201, or 422 with the violations. Put it in a new NewsletterController.

Input files: composer.json, composer.lock, src/
