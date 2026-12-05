# 38% of this roadmap came from exec requests

9 of 24 items trace back to an exec request; 8 of them have no customer or data evidence behind them. Exec requests carry 47% of the estimated effort. 2 items have no traceable origin.

![Roadmap DNA: 38% HiPPO](https://img.shields.io/badge/Roadmap%20DNA-38%25%20HiPPO-orange)

**Roadmap DNA:** `HCHTDHCPHTDHHCUTHCPHUTHC`

Key: `H` HiPPO, `C` Customer, `D` Data, `P` Parity, `T` Tech debt, `U` Unknown

| Origin | Items | Share | Effort |
|---|---:|---:|---:|
| Exec request (HiPPO) | 9 | 38% | 47% |
| Customer evidence | 5 | 21% | 18% |
| Product data | 2 | 8% | 8% |
| Competitor parity | 2 | 8% | 9% |
| Tech debt | 4 | 17% | 13% |
| Unknown | 2 | 8% | 5% |

## Exec requests with nothing behind them

Find customer quotes, a ticket trail or a metric before committing; or call it a strategic bet and give it a success metric and a review date.

- `RM-01` AI dispatch copilot: An exec role asked for it: “The CEO wants an AI story for the Series B…”
- `RM-03` Refresh the customer portal look: Attributed to an exec role: “Per the CMO, refresh the portal before…”
- `RM-06` Accept crypto payments on invoices: The source column names an exec role (founder).
- `RM-09` Revenue dashboard for leadership: An exec role asked for it: “VP Sales asked for a revenue dashboard he…”
- `RM-12` Smart scheduling assistant: Attributed to a named person, not to customers or data: “Per [a named person], we need an assistant that…”
- `RM-13` Multi-currency invoicing: An exec role asked for it: “The board asked for multi-currency before…”
- `RM-17` Partner app marketplace: Attributed to an exec role: “Strategic bet from the leadership offsite: open an app…”
- `RM-23` Security page for the data room: An exec role asked for it: “Our investors asked for a SOC 2 page before…”

## No traceable origin

Add a source, link the research or tickets behind it, or cut it.

- `RM-15` Dark mode
- `RM-21` Online booking widget

## Every item

| ID | Item | When | Origin | Confidence | Why |
|---|---|---|---|---:|---|
| `RM-01` | AI dispatch copilot | Now | HiPPO | 97 | An exec role asked for it: “The CEO wants an AI story for the Series B…”; The source column names an exec role (CEO). |
| `RM-02` | Offline mode for the technician app | Now | Customer | 97 | 6 support tickets link to RM-02.; 23 customer requests or votes recorded. |
| `RM-03` | Refresh the customer portal look | Now | HiPPO | 97 | Attributed to an exec role: “Per the CMO, refresh the portal before…”; The source column names an exec role (leadership). |
| `RM-04` | Move the job queue off the legacy cron runner | Now | Tech debt | 97 | The source column says engineering.; Describes tech debt or platform work: “Move the job queue off the legacy cron runner” |
| `RM-05` | Route planning v2 | Now | Data | 97 | The source column says data (analytics).; Points to product data: “Funnel data shows a 31% drop-off at the route…” |
| `RM-06` | Accept crypto payments on invoices | Next | HiPPO | 95 | The source column names an exec role (founder).; Came from an exec forum: “Founder idea after a fintech conference…” |
| `RM-07` | Recurring maintenance plans | Now | Customer | 97 | 7 support tickets link to RM-07.; 17 customer requests or votes recorded. |
| `RM-08` | Gantt timeline view | Next | Parity | 92 | A named rival already has it: “Jobber has this and RFP checklists keep…”; Mentions a competitor by name: “Jobber has this and RFP checklists…” |
| `RM-09` | Revenue dashboard for leadership | Next | HiPPO | 97 | An exec role asked for it: “VP Sales asked for a revenue dashboard he…”; The source column names an exec role (VP). |
| `RM-10` | Upgrade Postgres 12 to 16 | Now | Tech debt | 97 | The source column says engineering (platform).; Describes tech debt or platform work: “Upgrade Postgres 12 to 16” |
| `RM-11` | SMS reminders before every job | Now | Data | 97 | The source column says data (growth).; Points to product data: “…a reminder and 7% with one (holdout test EXP-12).” |
| `RM-12` | Smart scheduling assistant | Next | HiPPO | 70 | Attributed to a named person, not to customers or data: “Per [a named person], we need an assistant that…”; The source column names a person with no role or evidence. |
| `RM-13` | Multi-currency invoicing | Next | HiPPO | 97 | An exec role asked for it: “The board asked for multi-currency before…”; The source column names an exec role (board). |
| `RM-14` | Technician time tracking | Now | Customer | 97 | 11 customer requests or votes recorded.; The source column says customers (research). |
| `RM-15` | Dark mode | Later | Unknown |  | No signal: no source column, tags, evidence, tickets or telling words. |
| `RM-16` | QuickBooks sync rewrite | Now | Tech debt | 85 | The source column says engineering.; Describes tech debt or platform work: “QuickBooks sync rewrite” |
| `RM-17` | Partner app marketplace | Later | HiPPO | 97 | Attributed to an exec role: “Strategic bet from the leadership offsite: open an app…”; The source column names an exec role (leadership). |
| `RM-18` | Photo annotations on jobs | Next | Customer | 97 | 6 customer requests or votes recorded.; Customers asked or struggled: “Technicians want to circle the problem on a…” |
| `RM-19` | Parts inventory tracking | Later | Parity | 97 | The source column says competitor parity (competitive).; A named rival already has it: “ServiceTitan offers it and mid-market deals…” |
| `RM-20` | Voice notes to job summary | Later | HiPPO | 84 | An exec role asked for it: “The CEO asked for this after a demo at a…”; The source column names an exec role (CEO). |
| `RM-21` | Online booking widget | Next | Unknown |  | No signal: no source column, tags, evidence, tickets or telling words. |
| `RM-22` | Faster technician app cold start | Next | Tech debt | 60 | Describes tech debt or platform work: “p95 cold start is 6.2 seconds on…” |
| `RM-23` | Security page for the data room | Later | HiPPO | 97 | An exec role asked for it: “Our investors asked for a SOC 2 page before…”; The source column names an exec role (CFO). |
| `RM-24` | Bulk job import from CSV | Next | Customer | 95 | The source column says customers.; 5 customer requests or votes recorded. |

_Generated locally by hippo-detector with deterministic rules. People are reported by role, never by name._
