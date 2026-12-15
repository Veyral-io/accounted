---
id: "BOOKS-003"
title: "Do not count a payment reminder whose e-mail failed as sent"
type: "ticket"
parent: "BOOKS"
status: "Blocked"
owner: "Josef Lindbom"
assignee: ""
reviewer: ""
start: ""
due: "2027-01-31"
priority: "medium"
labels: "reminders, invoices"
created: "2026-12-15"
updated: "2026-12-15"
---

# BOOKS-003: Do not count a payment reminder whose e-mail failed as sent

**Plan:** none (found bug) · **Owner:** Josef Lindbom

## Description

`src/lib/invoices/reminder-processor.ts` writes the `invoice_reminders` row before it sends the e-mail (the row holds
the action token the e-mail links to). When the send fails, the row stays. The next run sees that level as done and
never retries it, the v1 API shows the invoice as reminded (`reminder_level`, `last_reminder_at`), and the customer got
nothing. A reminder fee may already be booked for it.

Blocked: the fix changes the table (a delivery state) and how a booked fee is treated on a retry, in a fork of an
upstream project. Josef decides whether it goes upstream.

## Checklist

- [ ] A failed send is retried on the next run, without booking the fee twice
- [ ] The v1 API does not show a reminder that was never delivered as sent

## Comments

- 2026-12-15 · an agent: Opened while adding the reminder fields to `/api/v1` (VA-230 in Veera's repository).

## References

- `src/lib/invoices/reminder-processor.ts`

## CHANGE LOG

- **2026-12-15**: an agent, for Josef Lindbom. Written, Blocked. Source: the work on showing reminders in `/api/v1`.
