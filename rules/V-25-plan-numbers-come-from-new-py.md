# 25 — Every plan and ticket number comes from `new.py`

**Added 2026-12-05 (kit 2026.12.05.1)** — after parallel workers took the same number three times in one night
(VA-022 twice, VA-057 twice) and a person renumbered by hand.

A number is **reserved, never guessed.** Nobody types a plan or ticket number, copies the "next" one from a list, or
adds one to the highest they can see: two workers who look at the same list pick the same number.

| Rule                                                                                                                                                          | Why                                                                  |
| ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| **a plan or ticket is started with `python3 06-SupportApps/OrganizingKit/scripts/new.py plan\|ticket "Title"`**, and the number it prints is never changed by hand | the script reserves the number on GitHub before it writes the file   |
| **the number is counted over `main`, every open pull request, every remote branch and every earlier reservation**                                             | a number in a branch nobody has opened yet is still taken            |
| **the reservation is the branch `reserve/<ID>`, made atomically; it is never deleted**                                                                        | of two workers who ask at once, only one can create it               |
| **when GitHub cannot be reached, nothing is written** — `--offline` is for a person who accepts the risk; `check.py` catches a clash later                     | a number that was not reserved is not safe                           |
| **`check.py` fails a branch whose plan number is on `main` under another file or in another open pull request**                                               | the second line of defence; renumber with a fresh `new.py` and move |

## References

- `06-SupportApps/OrganizingKit/scripts/plannum.py`, `new.py`, `check.py`
- `04-VeyralPlans/company/VEY-040-plan-numbers-are-reserved-never-guessed.md`

## CHANGE LOG

- **2026-12-05** — Added.
