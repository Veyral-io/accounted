# The source-file header

**Status:** agreed kit format · written 2026-12-13 · kind: reference.

Every source file opens with the same header, so anyone can open any file and know what it is, how far it is
built, which plan made it and where it sits in the module map. The body is cut into marked sections, each saying
what code goes there. `veyral-kit/scripts/structure.py --only headers` checks it. The method comes from VeyralSDK
(`project-blueprint` skill, `references/scaffold-format.md`).

## The rules

| Part | Rule |
| ---- | ---- |
| Line 1 | `<comment> <path from the repository root> — <purpose in one line>`. After a `#!` line, line 2 |
| `Status:` | `design` (comment only), `partly built` or `built`, the date, and the plan or ticket that made the file (`VA-074 step 3`, `VV-T-012`) |
| `Map:` | the module map plan, and the section if it helps: `plans/VA-005-module-map.md §3` |
| Sections | a file over 80 lines has `<comment> SECTION n — title` blocks: what the section does, and the code that goes there |
| Tests | line 1 only, and sections once the file is over 80 lines |

The comment mark: `//` for Rust (`//!` also), TypeScript, JavaScript and Kotlin; `#` for Elixir, Python and shell.
Python may open with a docstring instead: `"""<path> — <purpose>`.

## Elixir

```elixir
# lib/my_app/books/ledger.ex — the ledger: every posting, balanced, in the company's own vault.
#
# Status: built 2026-12-13 (VA-074 step 3). Map: plans/VA-005-module-map.md §3.
#
# This file has 2 section(s), each marked below.
defmodule MyApp.Books.Ledger do
  @moduledoc "The ledger: every posting, balanced."

  # ============================================================================
  # SECTION 1 — Posting
  # ----------------------------------------------------------------------------
  # What this section does: checks a posting balances, then writes it.
  # Code that goes here: post/2, balanced?/1
  # ============================================================================
end
```

The header sits above `defmodule`; `@moduledoc` stays as Elixir wants it.

## TypeScript and JavaScript

```ts
// src/features/books/LedgerView.tsx — the ledger screen: postings by day, with the balance.
//
// Status: design, no code yet (VA-074 step 3). Map: plans/VA-005-module-map.md §3.
//
// This file has 1 section(s), each marked below.

// ============================================================================
// SECTION 1 — The list
// ----------------------------------------------------------------------------
// What this section does: draws the postings, newest first.
// Code that goes here: LedgerView, PostingRow
// ============================================================================
```

## Rust

```rust
//! crates/core/src/turn/loop.rs — the agent loop.
//!
//! Status: design, no code yet. Created by: PROJ-003-T06.
//! Map: plans/PROJ-034-module-map.md
```

## Python and shell

```python
#!/usr/bin/env python3
"""tools/report.py — the weekly report: reads the board, writes one page.

Status: built 2026-12-13 (VEY-061 step 2). Map: plans/VEY-062-module-map.md
"""
```

```sh
#!/usr/bin/env bash
# scripts/release.sh — build, sign and publish one release.
#
# Status: built 2026-12-13 (VA-074 step 9). Map: plans/VA-005-module-map.md §6.
```

## CHANGE LOG

- **2026-12-13** — a VA-074 worker, for Josef Lindbom. Written, from VeyralSDK's scaffold format and
  `scripts/lib/structure-rules.sh`, made generic for Elixir, TypeScript, Python and shell. Source: Josef,
  2026-12-13, "one planning and code layout method for every repository".
