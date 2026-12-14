# 18 — An area is held, waived or never (an area is never silently nobody's)

**The law.** A project's work is divided into areas (the eighteen in `areas/canon.yaml`). Every area
is answered in exactly one of four ways, in its own file under `areas/`:

- **held** — a named keeper, and at least one piece of evidence that closes it
- **waived** — a named person waived it, with a reason and an end date
- **na** — it does not apply to this project, with a reason
- **unheld** — nobody has taken it. Honest, legal in the file, and refused the moment a change
  touches the area's `may_write`.

**Why.** An area nobody held looks exactly like an area that was finished. This is the cheapest lie
in software: nobody owns multi-tenancy, so nobody says it was never asked. The declaration makes the
silence visible, and the gate makes it cost something.

**What it refuses.** A push that changes a path claimed by an area that is `unheld`, or whose
declaration cannot be read. It names the area and the file — never the author — and it prints the one
command that fixes it.

**What it does not do.** It does not judge the quality of the evidence, decide what a project's areas
are beyond the canon, or require every area to be held. A repository that has not adopted the shelf
prints a clean skip; a skip is a pass, and a silent green is a lie.

**A waiver is a decision, not a silence.** `waived_by`, `why` and `until` are all required. A waiver
with no name is a disappearance.

**Correction, never erasure.** An area that stops being held is set back to `unheld`, or waived with
its end date. The file says the area's state now; each change is one line in its change log at the
end — the date, who, the old state, the new one and why (`V-26`) — so what the project answered, and
when, is never lost.

## At a glance

```mermaid
flowchart LR
  a["an area of the project"] --> h["held — by a named keeper, with evidence"]
  a --> w["waived — with a reason"]
  a --> n["not applicable"]
  a --> u["unheld — changes are refused"]
```

| What   | Means                                          |
| ------ | ---------------------------------------------- |
| held   | a keeper is named and the evidence is recent   |
| waived | nobody holds it, and the reason is written     |
| na     | the area does not apply to this project        |
| unheld | a change to its folders is refused at the push |

## CHANGE LOG

- **2026-11-08** — Written as rules/K-18 of the collaboration kit, with the areas shelf it governs.
- **2026-12-06** — Josef (via his agent). "Correction, never erasure" now edits the state in place and logs the
  change at the end, per V-26. Source: Josef's request of 2026-12-06.
