---
id: "BOOKS-004"
title: "Add the 2027 half price base amount before the year turns"
type: "ticket"
parent: "BOOKS"
status: "Blocked"
owner: "Josef Lindbom"
assignee: ""
reviewer: ""
start: ""
due: "2026-12-31"
priority: "medium"
labels: "salary, yearly-figures"
created: "2026-12-15"
updated: "2026-12-15"
---

# BOOKS-004: Add the 2027 half price base amount before the year turns

**Plan:** none (found bug) · **Owner:** Josef Lindbom

## Description

`src/lib/salary/__tests__/rates-calendar.test.ts` fails on 15 December: `PRISBASBELOPP_HALVES` in
`lib/bookkeeping/mapping-engine.ts` has no 2027. The test starts asking for next year's figure in December. From
1 January the capitalization threshold has no value for the year.

Blocked: the figure must come from Skatteverket (never from memory, CLAUDE.md), in a fork of an upstream project that
is not on the path to 2 January. Josef decides whether it waits for upstream (decision DN-228).

## Checklist

- [ ] 2027 is in `PRISBASBELOPP_HALVES` with its source, and the test passes

## Comments

- 2026-12-15 · an agent: Seen in a full unit run while building VA-230. The same run also failed once in
  `migration-registration-links.test.ts`, which passes alone (see BOOKS-002's kind).

## References

- `src/lib/salary/__tests__/rates-calendar.test.ts`

## CHANGE LOG

- **2026-12-15**: an agent, for Josef Lindbom. Written, Blocked. Source: the unit run for VA-230.
