# 05 — Human intervention: who must step in, and when

Status: draft for review · Related decision: D-05

## Question

The task demands "zuverlässige Erkennung, wann ein Agent nicht autonom abschließen darf und ein
Mensch eingreifen muss". Which human is meant, who detects the need, and which cases do we
support?

## Three different humans

"Mensch" is not one role. The process can stop for three different people:

| Role | Side | Why they are needed |
| --- | --- | --- |
| **Customer** (Kunde) | Client | Personal, legally binding acts: identification, declarations, signature, order confirmation |
| **Back office** (Compliance, Geldwäschebeauftragte:r, Kundenservice) | Fondsgesellschaft | Cases the rules may not decide automatically: PEP, sanctions match, unclear data |
| **Advisor** (Berater:in at the partner bank or at the Fondsgesellschaft) | Fondsgesellschaft / partner bank | The customer needs a personal recommendation (Anlageberatung), see [02](02-advice-boundary.md) |

## Who detects it

Detection always happens **on the side of the Fondsgesellschaft, in a deterministic policy
engine**. Reasons:

- The Fondsgesellschaft is the regulated party. It cannot delegate its duties to a customer
  agent it does not control.
- Everything the agent sends is untrusted input. An agent that says "the customer agreed" proves
  nothing; only an artefact signed by the customer does.
- Rules are reproducible and auditable. An LLM judgement is neither.

The customer agent may have its own rules ("ask my user before spending more than 500 €"). That
is useful, but the provider never relies on it.

## Policy outcomes

Every step of a case is evaluated and yields exactly one outcome:

| Outcome | Meaning | Who acts next |
| --- | --- | --- |
| `ALLOW` | Agent may proceed | Agent |
| `CUSTOMER_STEP_UP` | A personal act of the customer is required | Customer (wallet / approval screen) |
| `MANUAL_REVIEW` | Case is paused for the back office | Back office |
| `ADVISOR_HANDOFF` | Case leaves the non-advised channel | Advisor |
| `REJECT` | Not possible in this channel, with a reason the agent can relay | — |

## Scenario catalogue

### Customer step-ups (client side)

| ID | Trigger | Why the agent cannot do it | Prototype |
| --- | --- | --- | --- |
| C1 | Identification | GwG identification is tied to the person | yes (mock wallet) |
| C2 | Tax self-certification (Steuer-ID, CRS/FATCA) | Declaration of facts by the customer | yes |
| C3 | Knowledge and experience (Angemessenheit) | Must reflect the customer, agent may only prefill | yes |
| C4 | Contract signature (QES) | Willenserklärung of the customer | yes (mock) |
| C5 | Order confirmation | Binding order; conservative autonomy level | yes |
| C6 | SEPA-Lastschriftmandat for the reference account | Payment mandate of the customer | folded into C4 |
| C7 | Angemessenheit warning: product not appropriate | The warning must reach the customer, not only the agent | yes |

### Back-office reviews (provider side)

| ID | Trigger | Outcome | Prototype |
| --- | --- | --- | --- |
| P1 | PEP hit in screening | `MANUAL_REVIEW` (enhanced due diligence, senior approval) | yes |
| P2 | Possible sanctions match | `MANUAL_REVIEW`, no further processing | no (same mechanics as P1) |
| P3 | US person / US tax residency | `REJECT` in the agent channel | yes (rule only) |
| P4 | Tax residency outside Germany | `MANUAL_REVIEW` | no |
| P5 | Agent-supplied data contradicts verified identity data | Verified data wins; repeated mismatch flags the agent | yes |
| P6 | Minor (Junior-Depot, two legal guardians) | `REJECT`, pointer to branch | rule only |
| P7 | Acting for a third party (wirtschaftlich Berechtigter differs) | `MANUAL_REVIEW` | no |
| P8 | Order size implausible against declared finances | `MANUAL_REVIEW` | no |
| P9 | Anomalous agent behaviour: skipped steps, replayed or forged confirmations, high velocity | `REJECT`, security event | yes |

### Advisor hand-offs

| ID | Trigger | Outcome | Prototype |
| --- | --- | --- | --- |
| A1 | Agent or customer asks for a personal recommendation | `ADVISOR_HANDOFF` with lead for the partner bank | yes (response only) |
| A2 | Product is only sold with advice | `ADVISOR_HANDOFF` | no |

## Selected for the prototype

- Customer side: C1–C5 on the happy path, C7 as visible escalation.
- Provider side: P1 as back-office escalation, P5 and P9 as manipulation cases, P3/P6 as plain rules.
- Advisor: A1 as a structured response without a real advisor workflow.

The other rows stay in the catalogue; they need no new mechanism, only more rules.

## Open points

- Which rules are mandatory by law and which are business policy of the client must be marked in
  the rule set. The prototype marks them with a `basis` field, without claiming legal completeness.
- Service levels for `MANUAL_REVIEW` (the agent has to be able to wait for hours or days) drive
  the need for a durable workflow, see [08](08-provider-architecture.md).
