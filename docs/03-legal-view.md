# 3 — Legal view: customer, agent, Fondsgesellschaft

State of facts: 2026-12-01 · A structured orientation, not legal advice. Statements marked
(own reading) are interpretation and need confirmation by compliance; statements marked
(assumed for 2030) are not current law.

**In one sentence:** the law knows the customer and the Fondsgesellschaft, and it does not
know the agent; the design therefore gives the agent no authority of its own and turns every
binding act into something the customer signed and the provider can prove.

## Three parties, three positions

```mermaid
flowchart LR
    C["Customer<br/>decides and is bound"]
    A["Agent and its operator<br/>no legal role of its own"]
    F["Fondsgesellschaft and<br/>depot-keeping entity<br/>regulated, carries the duties"]
    C -- "instructs; declarations of the agent<br/>are attributed to the customer" --> A
    A -- "acts; proves nothing by itself" --> F
    C -- "signed mandate or confirmation:<br/>the only source of authority" --> F
    F -- "information, warnings, notifications<br/>must reach the customer" --> C
```

| | Customer | Agent and its operator | Fondsgesellschaft, depot-keeping entity |
| --- | --- | --- | --- |
| Legal role | Contracting party; makes the declarations | None for the software. Its declarations are attributed to the user under general civil law. The operator's role depends on what the agent does | Regulated institution; party obliged under GwG and WpHG |
| Main law | Civil law, consumer law, DSGVO | WpHG and WpIG (licence), DSGVO | GwG, AO, WpHG, KAGB, PRIIPs, DSGVO, DORA |
| Must do | Identify, declare tax data, PEP status and experience, sign | Stay inside what the customer authorised; hold a licence where the activity needs one | Identify, screen, check appropriateness, inform about costs, record, report |
| Is protected by | 14 days right of withdrawal for the depot contract (not for single purchases); cost information and Basisinformationsblatt before the order; appropriateness warning | — | Evidence: only what it can prove protects it |
| Main risk | The agent does something the customer did not want; a recommendation of a general assistant carries no protection of regulated advice | Activity that needs a licence without having one | Risk of proof for every act; a missed duty cannot be blamed on an agent |
| Answer of the design | Mandate with limits and budget; revocation; notification after every act; payouts only to the reference account; approvals in the wallet, not in the chat | Recognised, not trusted: its key is bound into the mandate; it holds no credentials and is never paid by the provider | Deterministic rules with a legal basis each; signed artefacts and a tamper-evident audit trail; the channel stays non-advised |

## The customer

- **What binds the customer.** A mandate is the customer's signed declaration that an agent may
  conclude a depot contract of this kind and place orders inside these limits. Acts inside the
  mandate bind the customer; acts outside do not happen, because the provider refuses them or
  asks the customer (assumed for 2030 as a liability rule; today general rules on attribution
  apply and the institution carries the risk of proof).
- **What stays personal.** Issuing or widening a mandate, acknowledging an appropriateness
  warning and changing the reference account are never delegated.
- **What the customer must receive.** Pre-contractual information, cost information and the
  Basisinformationsblatt must reach the customer in good time, not only the agent. The target
  design delivers them to the wallet and records the delivery: terms and pre-contractual
  documents before the depot is opened, cost information and Basisinformationsblatt before an
  order is executed. Open: whether delivery moments before an agent proceeds is "in good
  time" (A-14). Fallback, a parameter of the rules: one acknowledgement by the customer for
  the first order in a product. The prototype sends notifications after each act only.
- **Data protection.** The provider receives identity data and declarations from the wallet
  under the mandate, for the purpose of opening the depot. In journey 1 no personal data leaves
  the agent at all.

## The agent and its operator

There is no legally recognised way to give software a power of representation. Wallet rules
and depot terms know representation between persons only. What the operator of an agent needs
depends on what the agent does (own reading; whether a person or a program acts is irrelevant
for the classification). The first and the fourth row can describe the same act: the line is
whether the customer operates a tool, or a company transmits orders as its service.

| Behaviour of the agent | Likely classification | Licence |
| --- | --- | --- |
| Executes an instruction that names the product | Tool of the customer | None |
| Compares products by criteria the customer names | Information | None |
| Selects a product from the customer's situation | Anlageberatung | Required |
| Forwards orders to the provider as a service | Anlagevermittlung | Required |
| Decides with own discretion and executes | Finanzportfolioverwaltung | Required |

No statement of BaFin or ESMA on AI agents acting for retail customers was found; ESMA has
warned investors about recommendations of general AI tools and plans a supervisory action on
AI in investment services for 2027.

Consequences for the design:

- The mechanism of the provider's side is the same whichever way this is clarified, because
  it never relies on the agent's status. Whether a provider may accept orders through an
  unlicensed operator at all depends on that clarification (assumption A-13).
- The provider does not pay agent operators for orders. Payments to an unlicensed party for
  brokered business carry a supervisory risk of their own (own reading), and they would weaken
  the premise that the agent works for the customer.
- The reference agent of the prototype proposes a provider by one rule that ranks evidence:
  among comparable providers, the one whose figures it can recompute from signed data. With a
  language model it may also comment on products from the providers' data. For an order it
  never chooses product or amount; the customer names both. This is recorded as assumption
  A-13 and documented, not solved.

## The Fondsgesellschaft

| Duty | Law | How the agent channel fulfils it |
| --- | --- | --- |
| Identify the customer | §§ 10–13 GwG; from 2027 the wallet as a means of identification | Identity data from the wallet; a qualified signature on the mandate; other means behind the same interface (assumed for 2030: accepted without a live interaction per provider) |
| Screen: PEP, sanctions | GwG, sanctions law | Existing screening; a hit stops the case for the back office (§ 15 GwG) |
| Tax data | § 154 AO, CRS, FATCA | From the customer-signed profile; age of the profile is checked |
| Appropriateness | § 63 Abs. 10 WpHG | Always checked, also for simple funds; a negative result is a warning the customer must acknowledge personally |
| No advice without the duties of advice | § 64 WpHG | The channel is non-advised by construction; a request for a recommendation is a hand-off |
| Information before contract and order | WpHG, PRIIPs, consumer law | Delivered as documents and as structured data; delivery is recorded |
| Marketing communication | WpHG | Public content is curated and signed; past performance with costs and warnings, no forecasts; no language model writes product text |
| Record keeping | WpHG, GwG | Every decision with its rules in an append-only, hash-chained record; signed artefacts are kept. Target: the version of the rule set in every record |
| Inducements to partner banks | § 70 WpHG | A case can carry a partner bank; the hand-off to an advisor creates a lead. Open: which service of the bank justifies a commission in a channel without advice (own reading) |
| Outsourcing, ICT third parties | DORA, supervisory rules on outsourcing | Every bought service behind an own interface, with an exit path |
| Automated decisions | Art. 22 DSGVO | Reviews are decided by people. A rejection by the rules applies a published condition: a minor is referred to the branch; a US tax resident is not served in any channel, by business policy (own reading) |
| Who acts and who may dispose | § 154 AO; acting persons under the GwG | The acts are the customer's own under the mandate; the agent has no right of its own. If supervisors treat the operator as a person acting for the customer, it is identified as such, once per operator (own reading, to verify) |

The EU AI Act concerns the provider's side little: no AI system takes or prepares a decision
there, and decisions are reproducible rules (own reading). The customer's agent is a system
of its vendor.

## Who carries what when something goes wrong

Own reading of the target picture; the liability rule for mandates does not exist yet.

| Event | Who carries it | What limits it |
| --- | --- | --- |
| The agent orders outside the mandate | Nobody: the provider refuses or asks the customer. If the provider executes anyway, it is the provider's risk | The check of every act against the mandate |
| The agent orders inside the mandate, but not what the customer meant | The customer is bound; a claim against the operator of the agent is a matter between those two | Budget per order and in total; product classes; notification; revocation |
| A compromised agent tries to move money out | — | Payouts go to the reference account only; changing it is never covered by a mandate |
| Personal data reaches a look-alike provider | The customer's side | The agent verifies before it discloses; the wallet names the registered party that asks |
| The provider misses a duty: no warning, no record | The provider | Rules and evidence by construction |
| A customer denies having authorised an act | The provider must prove it | The signed mandate or confirmation, bound to the content of the act |

## What is law, and what must become true

| | Today | Expected | Open |
| --- | --- | --- | --- |
| Identification | eID, video, branch; qualified signature | EUDI Wallet from 02.01.2027; EU regulation from 10.07.2027 makes electronic identification the standard; large private parties must accept the wallet from about 24.12.2027 | Whether onboarding falls under the acceptance duty (contested) |
| Signature in the wallet | — | Announced | Date |
| Information before contract and order | Handed out or put into a mailbox, for a person to read | — | Whether delivery to the wallet shortly before an agent acts is in good time |
| Delegation to an agent | Confirmation per act; scoped access for existing customers at single providers | — | A mandate format; acceptance by supervisors; a liability rule |
| Role of the agent | Unregulated tool or licensed service, case by case | ESMA supervisory action 2027 | Whether proposing agents need a licence |

The two points that block a step are gates in the roadmap: the
signature in the wallet (G2) and the acceptance of mandates (G3), which includes how
information reaches the customer (A-14) and the role of the operator (A-13). Journey 2 takes
a step only when its legal basis exists, and the step before it remains a working product.

Deep dives: [02 advice boundary](deep-dives/02-advice-boundary.md) ·
[06 identity and authorisation](deep-dives/06-identity-and-authorization.md) ·
[09 partner banks and payments](deep-dives/09-business-model.md).
