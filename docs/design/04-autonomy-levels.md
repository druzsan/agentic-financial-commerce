# 04 — Autonomy levels and client-side safeguards

Status: draft for review · Related decision: D-04

Facts are as of 2026-12-01. Items marked (S) come from secondary sources.

## Question

How much may the agent do on its own, from a conservative to a progressive scenario? And what
protects the customer's data while the agent works?

## Levels

| Level | Name | The agent does | The customer does |
| --- | --- | --- | --- |
| L0 | **Inform** | Finds and verifies providers, reads offers, compares | Nothing; no personal data leaves the agent |
| L1 | **Prepare** (conservative) | Prefills applications and orders, tracks the case | Performs every binding act personally |
| L2 | **Mandate** (progressive) | Executes low-risk operations inside a mandate signed by the customer | Signs the mandate once, is informed afterwards, can revoke |
| L3 | **Full delegation** | Opens the depot including identification and signature | Nothing |

### Who performs which act

| Act | L1 | L2 | L3 |
| --- | --- | --- | --- |
| Compare providers and products | Agent | Agent | Agent |
| Prefill data | Agent | Agent | Agent |
| Identification | Customer | Customer | Agent |
| Declarations (tax, PEP, experience) | Customer confirms | Customer confirms | Agent |
| Contract signature | Customer | Customer | Agent |
| First order | Customer confirms | Customer confirms | Agent |
| Change savings plan rate within a limit | Customer confirms | Agent | Agent |
| Further purchases from an approved list within a budget | Customer confirms | Agent | Agent |
| Sale, change of reference account, transfer of the depot | Customer confirms | Customer confirms | Agent |

### Assessment

| Level | Feasible | Blocking factors |
| --- | --- | --- |
| L0 | Today | None |
| L1 | Today with eID, better with the wallet from 2027 | None in principle |
| L2 | Technically today; legally for clearly bounded operations | No standard mandate format; liability; discretionary decisions of the agent touch licensable activities of its provider, see [02](02-advice-boundary.md) |
| L3 | Not in sight | Identification is tied to the person; a qualified signature requires sole control of the signatory; no recognised representation by software |

Market reference: Scalable Capital offers agents read-only, restricted and full permission levels,
with orders approved in its own app. That corresponds to L0 and L1.

## Decision

1. The prototype implements **L0 and L1**.
2. The architecture is built so that **L2 needs no new mechanism**. At L1 every action is checked
   against a confirmation for exactly this action. At L2 it is checked against a mandate. A
   mandate is a confirmation with a wider scope: operation types, limits, validity, revocation.
3. **L3 is not planned.** It is listed to show where the boundary is and why.

What would overturn this: a legally recognised mandate or representation attestation for software
agents in the EUDI ecosystem, or supervisory rules on agent autonomy in financial services. The
EU proposal on consumer-set autonomy levels for automated contracting tools excludes financial
services so far (S).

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

- Customer agent in two phases:
  1. **Research session:** public tools of all providers; no customer data in context.
  2. **Transaction session:** new context, only the verified provider's transactional tools, the
     customer profile, no other tools. Returns a short structured result.
- Identity data and confirmations go from the mock wallet to the gateway; the agent sees
  references and status only.

## Open points

- Catalogue of L2 operations and their limits needs a risk assessment with compliance.
- Notification and revocation channel for mandates.

## Sources

- Scalable Capital, Agentic Investing: https://es.scalable.capital/en/agentic-investing
- Zero-knowledge proofs in the wallet specifications: https://github.com/eu-digital-identity-wallet/eudi-doc-standards-and-technical-specifications/blob/main/docs/technical-specifications/ts13-zksnarks.md
- Lethal trifecta: https://simonwillison.net/2025/Jun/16/the-lethal-trifecta/
- MCP elicitation: https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation
- Digital Fairness Act proposal, press report: https://www.pymnts.com/news/artificial-intelligence/2026/eu-targets-ai-shopping-agents-in-digital-consumer-overhaul/
