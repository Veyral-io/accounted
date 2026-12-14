---
id: "<PREFIX>-D-NNN"
title: "<The decision, as a sentence>"
type: "decision"
status: "proposed"
owner: "<who decided>"
decided_on: ""
agreed_by: ""
meeting: ""
plans: ""
cards: ""
matrix: "decisions/<nn>-<decision>.toml"
created: "YYYY-MM-DD"
baseline: "YYYY-MM-DD"
updated: "YYYY-MM-DD"
---

# <PREFIX>-D-NNN — <The decision>

**Status:** proposed · **Decided:** <day, once agreed> by <names> · **Matrix:** `decisions/<nn>-<decision>.toml`

A decision record from the `project-architect` skill: at least three real options, scored against weighted
criteria written down before the scores, with evidence for every score. It stays `proposed` until the owner
chooses. A changed decision is a new record that supersedes this one.

## Context

What the brief requires that makes this a decision. Cite the brief's lines.

## Musts

The hard limits (a licence, a platform, where data may live) and the options each one removed.

## Options

| Option | Score | Out because |
| ------ | ----- | ----------- |
| <A>    |       |             |
| <B>    |       |             |
| <C>    |       |             |

The margin between the first two. Say whether it was a close call (the winner changes when one weight moves by
half), and on which criterion it hinges.

## Decision

What was chosen and, in two sentences, why.

## Consequences

What becomes easier, what becomes harder, what we now depend on.

## Revisit when

The conditions under which this is decided again.

## Evidence

Each source with the date it was read. Each spike with its question, its command and its result.

## References

- <the brief, the matrix, the plans this decision serves>

## CHANGE LOG

- **YYYY-MM-DD** — <who: a person, or an agent's seat>. Written. Source: <the request, plan or pull request>.
