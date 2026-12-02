# 02 — Advice boundary: who recommends, who decides

Status: accepted · Related decision: D-02

Legal statements are a structured orientation as of 2026-12-01, not legal advice. Items marked
(to verify) need confirmation by compliance.

## Question

The task lists a Geeignetheitsprüfung as part of today's onboarding. It is only required when
advice (Anlageberatung) or portfolio management is provided. Where does advice happen in an
agent-based process, and what does the prototype do?

## Terms

| Term | Applies when | Duty |
| --- | --- | --- |
| **Geeignetheitsprüfung** (§ 64 WpHG) | Anlageberatung or Finanzportfolioverwaltung | Collect knowledge, finances, goals, risk tolerance; hand out a Geeignetheitserklärung |
| **Angemessenheitsprüfung** (§ 63 Abs. 10 WpHG) | Non-advised business (beratungsfrei) | Check knowledge and experience for the product class; warn if not appropriate |
| **Anlageberatung** | A personal recommendation on specific financial instruments | Licence required |

The line is crossed early. According to the BaFin and Bundesbank guidance, a recommendation is
personal as soon as the customer describes their circumstances in general terms and specific
instruments are then recommended, or the recommendation is presented as suitable. Whether a human
or a machine does it is irrelevant.

## Where advice can sit

| | Placement | Who is responsible | Consequence for the Fondsgesellschaft |
| --- | --- | --- | --- |
| A | **Nowhere.** The customer names the product; the agent executes | Customer | Non-advised order, Angemessenheit only |
| B | **Customer side.** The customer agent recommends, or calls a licensed advice service (for example through MCP) | Provider of the agent or of the advice service; likely needs a licence | Order arrives as non-advised. If the upstream party is a licensed firm, reliance on its assessment may be possible (§ 71 WpHG, to verify) |
| C | **Provider side.** Advisor of the partner bank or of the Fondsgesellschaft, later possibly a digital advice service | Fondsgesellschaft or partner bank | Full Geeignetheitsprüfung and Geeignetheitserklärung before the order |

All three will exist in the target picture. They differ in who carries the liability, not in the
technical flow of the order.

## Decision

1. **The agent channel of the Fondsgesellschaft is non-advised.** The prototype implements
   placement A only.
2. **Advice on the customer side (B) is accepted but not relied upon.** Whatever led to the
   order, the Fondsgesellschaft treats it as a customer order and applies its own checks.
3. **Advice on the provider side (C) is reached by hand-off**, not by an agent tool. A request for
   a recommendation produces `ADVISOR_HANDOFF` with a lead for the customer's partner bank.
   This also addresses the channel conflict, see [09](09-business-model.md).
4. **The final decision is made by the customer.** In the conservative autonomy level the
   customer confirms every order personally. Decisions by the agent within a mandate are a
   progressive scenario, see [04](04-autonomy-levels.md).

What would overturn this: a licensed digital advice service on the provider side becomes a
business goal (then C moves into the agent channel with the full Geeignetheit duties), or
supervisors clarify that agent-originated orders need a different treatment.

## Legal exposure of the customer agent (out of scope)

This section is interpretation, not established supervisory practice. No statement of BaFin or
ESMA on AI agents acting for retail customers was found. The customer agent is not the focus of
concept and demo; the topic is named here and then left aside.

### What the agent does, and how it is likely classified

| Behaviour of the agent | Likely classification | Licence |
| --- | --- | --- |
| Executes an instruction that names the product | Tool of the customer | None |
| Compares products by criteria the customer names | Information | None |
| Selects a product based on the customer's situation | Anlageberatung | Required |
| Forwards the customer's order to the provider as a service | Anlagevermittlung | Required |
| Concludes transactions as the customer's representative | Abschlussvermittlung | Required |
| Decides with own discretion and executes | Finanzportfolioverwaltung | Required |

Whether a human or a program acts is irrelevant for the classification. The exemption for
intermediaries that only advise on and broker fund units is narrower than what an executing
agent does.

### Consequences

For the **provider of the agent**:

- Licensable activities without a licence can be prohibited by the supervisor and are a criminal
  offence (to verify).
- Likely reactions: general-purpose assistants stay with information and explicit instructions;
  licensed firms (banks, robo-advisors) offer advising agents; or agent vendors obtain licences.

For the **Fondsgesellschaft**:

- It does not become the adviser through an agent's recommendation. An incoming order is a
  customer order in non-advised business.
- It should not pay unlicensed agent providers for orders or enter formal distribution
  partnerships with them, see [09](09-business-model.md). Involvement in unlicensed business of
  others carries a supervisory risk of its own (to verify).
- It cannot assume that agents will be allowed to decide. The conservative level, in which the
  customer confirms, must always work.

For the **customer**:

- A recommendation from a general-purpose assistant comes without the protection of regulated
  advice: no suitability assessment, no liability for bad advice. ESMA has warned investors about
  exactly this.

### In the prototype

The legal question is documented here and not solved in the demo. For a convenient demo the
agent is allowed to propose a provider on the basis of the providers' data. Three rules hold:

- It proposes only a provider whose figures it can check, and it names no product and no
  amount for an order, see [03](03-agent-interfaces.md) and [10](10-prototype-scope.md).
- The agent acts only after the customer explicitly agreed to the proposal.
- The provider side does not rely on the proposal in any way. It checks the mandate and applies
  its own rules.

In the 2030 picture this corresponds to an agent whose operator holds the necessary licence, or
to a legal framework that has clarified the role of such agents. This is recorded as an
assumption.

## Guardrails against accidental advice on the provider side

| Rule | Reason |
| --- | --- |
| Public tools accept product criteria (asset class, costs, risk indicator), never personal circumstances | A selection based on personal circumstances is a personal recommendation |
| No tool returns a "best" or "suitable" product; ordering follows the criterion the agent names | Presenting something as suitable is a recommendation |
| Simulations work on a product the agent names | Information on a named product is not a recommendation |
| A request for a recommendation is answered with a hand-off, not with a product | Keeps the channel non-advised |
| Every order is recorded as non-advised with origin "agent channel" | Evidence for the classification |
| No LLM generates customer-facing product text | No unreviewed statements that could be read as advice |

## Prototype

- The provider side implements placement A only.
- The demo agent may propose, see the section on the customer agent above (placement B, outside
  the provider's responsibility).
- The hand-off to an advisor is defined as a policy outcome (`ADVISOR_HANDOFF`). No rule and no
  tool produces it yet: the public tools take no personal circumstances, so there is nothing
  an agent could ask a recommendation with.
- Angemessenheit is checked per product class; a negative result leads to the warning step-up C7
  in [05](05-human-intervention.md).

## Sources

- § 63, § 64 WpHG: https://www.gesetze-im-internet.de/wphg/
- BaFin and Bundesbank, Merkblatt Anlageberatung: https://bundesbank.de/resource/blob/598312/f39e5ee8c04f323690cc8ca1b5fdfa26/mL/informationsblatt-zum-tatbestand-der-anlageberatung-data.pdf
- BaFin on automated advice and trading systems: https://www.bafin.de/DE/unternehmen-maerkte/erlaubnis-registrierung/fintech/beratungs-handelssysteme/beratungs-handelssysteme_node
- ESMA statement on AI in investment services (2024): https://www.esma.europa.eu/sites/default/files/2024-05/ESMA35-335435667-5924__Public_Statement_on_AI_and_investment_services.pdf
- ESMA warning to investors on the use of AI (2025): https://www.esma.europa.eu/sites/default/files/2025-03/ESMA_Warning_on_the_use_of_AI_-_EN.pdf
- BaFin Merkblatt Anlagevermittlung: https://www.bafin.de/SharedDocs/Veroeffentlichungen/DE/Merkblatt/mb_091204_tatbestand_anlagevermittlung.html
- § 3 WpIG (exemptions): https://www.gesetze-im-internet.de/wpig/__3.html
