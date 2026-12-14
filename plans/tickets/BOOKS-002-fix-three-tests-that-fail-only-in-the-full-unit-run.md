---
id: "BOOKS-002"
title: "Fix three tests that fail only in the full unit run"
type: "ticket"
parent: "<parent>"
status: "Blocked"
owner: "Josef Lindbom"
assignee: ""
reviewer: ""
start: ""
due: "2027-01-31"
priority: "low"
labels: "news-2026-12-14"
created: "2026-12-14"
updated: "2026-12-14"
---

# BOOKS-002 — Fix three tests that fail only in the full unit run

**Plan:** <parent> · **Owner:** Josef Lindbom

## Description

In a full `npx vitest run --project unit` (33,678 tests, 14 December) three failed: event-route-init (period lock route), mapping-engine saveUserMappingRule, and the shopify orders cron 401 test. The same three files pass alone (43 of 43), so they depend on load or order. **Blocked on Josef:** accounted is a fork we test, not on the path to 2 January.

## Checklist

- [ ] Three full runs in a row are green

## Comments

- 2026-12-14 · an agent: Opened. From the news of 8 to 14 December 2026.

## References

- src/lib/bookkeeping/__tests__/mapping-engine.test.ts
- scripts/checks/__tests__/event-route-init.test.ts
- src/app/api/extensions/shopify/orders/cron/__tests__/route.test.ts
- The news triage: veyral-company 03-Documents_&_Assets/news-to-plans-2026-12-14.md

## CHANGE LOG

- **2026-12-14** — an agent, for Josef Lindbom. Written. Source: Josef, 2026-12-14: the news of 8 to 14 December into Veyral plans (veyral-company, 03-Documents_&_Assets/news-to-plans-2026-12-14.md).
