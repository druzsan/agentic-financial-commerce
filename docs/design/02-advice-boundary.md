# 02 — Advice boundary: who recommends, who decides

Status: draft for review · Related decision: D-02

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

## A caveat on "the agent decides"

An agent that selects a product from the user's context is probably giving advice. An agent that
decides with discretion and executes is close to portfolio management. Both are licensable
activities of the **agent's provider**, not of the Fondsgesellschaft. For our design this means:

- We cannot assume that general-purpose assistants will be allowed to decide. The conservative
  level (customer confirms) must always work.
- We must not make the Fondsgesellschaft the adviser by accident.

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

- Placement A only.
- Tool `request_advice` returns a structured hand-off (partner bank, contact options, reference).
- Angemessenheit is checked per product class; a negative result leads to the warning step-up C7
  in [05](05-human-intervention.md).

## Sources

- § 63, § 64 WpHG: https://www.gesetze-im-internet.de/wphg/
- BaFin and Bundesbank, Merkblatt Anlageberatung: https://bundesbank.de/resource/blob/598312/f39e5ee8c04f323690cc8ca1b5fdfa26/mL/informationsblatt-zum-tatbestand-der-anlageberatung-data.pdf
- BaFin on automated advice and trading systems: https://www.bafin.de/DE/unternehmen-maerkte/erlaubnis-registrierung/fintech/beratungs-handelssysteme/beratungs-handelssysteme_node
- ESMA statement on AI in investment services (2024): https://www.esma.europa.eu/sites/default/files/2024-05/ESMA35-335435667-5924__Public_Statement_on_AI_and_investment_services.pdf
