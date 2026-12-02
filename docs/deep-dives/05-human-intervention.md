# 05 — Human intervention: who must step in, and when

Status: accepted · Related decision: D-05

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

### Customer acts (client side)

In the target design a mandate signed by the customer covers C1–C6 within its limits, see
[06](06-identity-and-authorization.md). A step-up happens when an act is not covered.

| ID | Act | Why the agent cannot do it alone | With a mandate | Prototype |
| --- | --- | --- | --- | --- |
| C1 | Identification | GwG identification is tied to the person | Wallet releases identity data under the mandate | yes (mock wallet) |
| C2 | Tax self-certification (Steuer-ID, CRS/FATCA) | Declaration of facts by the customer | From the customer-signed profile | yes |
| C3 | Knowledge and experience (Angemessenheit) | Must reflect the customer | From the customer-signed profile | yes |
| C4 | Contract | Willenserklärung of the customer | Covered if the mandate lists depot opening | yes |
| C5 | Order | Binding order | Covered up to the budget | yes |
| C6 | SEPA-Lastschriftmandat for the reference account | Payment mandate of the customer | Reference account from the profile | folded into C4 |
| C7 | Angemessenheit warning: product not appropriate | The warning must reach the customer, not only the agent | Never covered | yes |
| C8 | Order above the budget, operation not listed (for example a sale) | Outside what the customer authorised | Step-up | yes |
| C9 | Change of the reference account | Payout path, highest fraud risk | Never covered | rule only |

### Back-office reviews (provider side)

| ID | Trigger | Outcome | Prototype |
| --- | --- | --- | --- |
| P1 | PEP hit in screening | `MANUAL_REVIEW` (enhanced due diligence, senior approval) | yes |
| P2 | Possible sanctions match | `MANUAL_REVIEW`, no further processing | rule only (the screening mock reports no match) |
| P3 | US person / US tax residency | `REJECT` in the agent channel | yes |
| P4 | Tax residency outside Germany | `MANUAL_REVIEW` | rule only |
| P5 | Agent-supplied data contradicts verified identity data | Verified data wins; repeated mismatch flags the agent | not needed: under a mandate the agent supplies no data, see below |
| P6 | Minor (Junior-Depot, two legal guardians) | `REJECT`, pointer to branch | yes |
| P7 | Acting for a third party (wirtschaftlich Berechtigter differs) | `MANUAL_REVIEW` | rule only |
| P8 | Order size implausible against declared finances | `MANUAL_REVIEW` | no |
| P9 | Anomalous agent behaviour: skipped steps, altered mandate, replayed or forged confirmations, high velocity | `REJECT`, security event | yes |

### Advisor hand-offs

| ID | Trigger | Outcome | Prototype |
| --- | --- | --- | --- |
| A1 | Agent or customer asks for a personal recommendation | `ADVISOR_HANDOFF` with lead for the partner bank | outcome defined, nothing produces it |
| A2 | Product is only sold with advice | `ADVISOR_HANDOFF` | no |

## Selected for the prototype

- Customer side: C1–C5 covered by a mandate on the happy path; C7 and C8 as visible escalations.
- Provider side: P1 as back-office escalation, P9 as manipulation cases, P3 and P6 as rejections;
  P2, P4 and P7 exist as rules without a persona that triggers them.
- Advisor: the outcome exists in the policy engine; no rule or tool leads to it.

P5 belongs to a process in which the agent prefills data. Under a mandate the provider takes
identity data and declarations from the wallet only, so there is nothing an agent could
contradict. What remains is checked: data released by the wallet must belong to the customer
of the mandate.

The other rows stay in the catalogue; they need no new mechanism, only more rules.

## Left open on purpose

- Which rules are mandatory by law and which are business policy of the client must be marked in
  the rule set. The prototype marks them with a `basis` field, without claiming legal completeness.
- Service levels for `MANUAL_REVIEW` (the agent has to be able to wait for hours or days) drive
  the need for a durable workflow, see [08](08-provider-architecture.md).
