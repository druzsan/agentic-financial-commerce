# 04 — Autonomy levels and client-side safeguards

Status: accepted · Related decision: D-04

Facts are as of 2026-12-01. Items marked (S) come from secondary sources.

## Question

How much may the agent do on its own, from a conservative to a progressive scenario? And what
protects the customer's data while the agent works?

## Levels

| Level | Name | The agent does | The customer does |
| --- | --- | --- | --- |
| L0 | **Inform** | Finds and verifies providers, reads offers, compares | Nothing; no personal data leaves the agent |
| L1 | **Prepare** (conservative) | Prefills applications and orders, tracks the case | Performs every binding act personally |
| L2 | **Mandate** (progressive, target for 2030) | Acts inside a mandate with explicit limits signed by the customer: opens the depot, buys, sells if listed | Signs the mandate once, is informed afterwards, can revoke; steps in outside the limits |
| L3 | **Unlimited delegation** | Everything, without limits | Nothing |

### Who performs which act

| Act | L1 | L2 | L3 |
| --- | --- | --- | --- |
| Compare providers and products | Agent | Agent | Agent |
| Identification | Customer | Wallet releases identity data under the mandate | Agent |
| Declarations (tax, PEP, experience) | Customer confirms | From the customer-signed profile in the wallet | Agent |
| Contract | Customer signs | Concluded on the basis of the signed mandate | Agent |
| Orders within the budget | Customer confirms | Agent | Agent |
| Orders above the budget, operations not listed | Customer confirms | Customer confirms | Agent |
| Acknowledging a warning, changing the reference account, changing the mandate | Customer | Customer | Agent |

The mandate and its legal preconditions are described in
[06](06-identity-and-authorization.md).

### Assessment

| Level | Feasible | Blocking factors |
| --- | --- | --- |
| L0 | Today | None |
| L1 | Today with eID, better with the wallet from 2027 | None in principle |
| L2 | Technically today; legally by 2030 under the assumptions in [06](06-identity-and-authorization.md) | Mandates for software agents in the wallet; acceptance by supervisors; liability rule; standard format |
| L3 | Not in sight, not desirable | No limit on damage; no artefact that proves what the customer wanted |

Market reference: Scalable Capital offers agents read-only, restricted and full permission levels,
with orders approved in its own app. That corresponds to L0 and L1.

## Decision

1. The prototype implements **L0 and L2**, with L1 as the step-up path for everything outside the
   mandate.
2. **L1 and L2 use one mechanism.** Every action is checked against a signed artefact: at L1 a
   confirmation for exactly this action, at L2 a mandate. A mandate is a confirmation with a
   wider scope: operations, limits, validity, revocation.
3. **L3 is not planned.** It is listed to show where the boundary is and why.

What would overturn this: supervisory rules on agent autonomy in financial services that are
narrower than the mandate, or no legal recognition of mandates for software agents by 2030 (then
L1 with bundled confirmation is the target). The EU proposal on consumer-set autonomy levels for
automated contracting tools excludes financial services so far (S).

## Privacy-preserving techniques

| Technique | State | Use here |
| --- | --- | --- |
| **Selective disclosure** | Mandatory part of the wallet | Provider requests only the attributes it needs |
| **Zero-knowledge proofs** | Explored in the wallet specifications, none selected yet | Pre-checks without identification at L0: of age, resident in Germany, already identified elsewhere |
| **Pseudonyms** | Announced for the German wallet for later | Personalised offers before the customer is identified |

Zero-knowledge proofs do not replace identification for the depot. The provider must obtain and
record the full identity data. They are a tool for the phase before the contract, not for the
contract.

## Client-side safeguards

These rules live in the customer's agent. The Fondsgesellschaft cannot enforce them, but its
interface can make them easy, and our reference agent demonstrates them.

| # | Safeguard | What it prevents |
| --- | --- | --- |
| S1 | **Trust before disclosure.** No personal data before the provider is verified, see [07](07-provider-trust.md) | Data sent to a look-alike |
| S2 | **Least privilege.** While personal data is handled, only the tools of the verified provider are active. No web access, no other servers, no memory writes | Leakage through other tools; instructions injected by foreign content |
| S3 | **Ephemeral session.** The confidential phase runs in a fresh context that is discarded; only a minimal structured result returns to the main session | Personal data lingering in history or memory |
| S4 | **Personal data bypasses the model.** Identity data and signatures flow from the wallet to the provider; the agent only passes references | Exposure of sensitive data to the model and its provider |
| S5 | **Trusted confirmation screen.** The customer confirms in the wallet or on the provider page, not in the chat | An agent misrepresenting what is being signed |

Background for S2: an agent becomes dangerous when it combines private data, untrusted content
and a way to send data out. Removing one of the three during the confidential phase removes the
risk.

What the Fondsgesellschaft contributes:

- The interface never requires identity documents or signatures as tool input (supports S4, S5).
- Public and transactional tools are separated, so an agent can mount only what a phase needs
  (supports S2).
- Tool results in the transactional phase contain no free text from third parties (supports S2).
- The protocol offers a mode to send the user to a URL for sensitive input, which the model
  cannot inspect (supports S4).

## Prototype

- S1: the agent verifies every listed endpoint against the trust register before it uses
  anything from it.
- S2: public and transactional tools are separate connections. The transactional one is opened
  only to the provider the customer chose, and only for the duration of one action.
- S4: identity data, customer profile and confirmations go from the mock wallet to the gateway;
  the agent sees references and status only. Mandate and agent key are attached to requests
  below the language model, which never sees them.
- S5: mandates and approvals are given in the wallet view, not in the chat.
- S3 is not built. One conversation covers research and transactions; because of S4 it contains
  no personal data that a fresh context would have to protect.

## Left open on purpose

- Which operations a mandate may cover and with which limits needs a risk assessment with
  compliance.

## Sources

- Scalable Capital, Agentic Investing: https://es.scalable.capital/en/agentic-investing
- Zero-knowledge proofs in the wallet specifications: https://github.com/eu-digital-identity-wallet/eudi-doc-standards-and-technical-specifications/blob/main/docs/technical-specifications/ts13-zksnarks.md
- Lethal trifecta: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
- MCP elicitation: https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
- Digital Fairness Act proposal, press report: https://www.pymnts.com/news/artificial-intelligence/2026/eu-targets-ai-shopping-agents-in-digital-consumer-overhaul/
