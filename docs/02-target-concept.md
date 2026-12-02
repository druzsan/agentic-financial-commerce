# 2 — Target concept 2030: an agent opens the depot

State of facts: 2026-12-01 · The concept describes a target picture. What must become true
for it is listed in the [assumptions](assumptions.md).

**In one sentence:** the customer authorises an agent once, with explicit limits; the agent
finds, verifies and compares providers, opens a depot and buys; deterministic rules at the
provider decide every step and bring a human in whenever the limits or the law require it.

## Three ideas that carry the design

1. **The agent acts, the customer authorises, rules decide.** No language model sits on the
   provider's transaction path.
2. **Everything an agent sends is untrusted.** Authority comes from an artefact the customer
   signed, never from what the agent claims.
3. **Protocols change, the core stays.** Agent protocols are thin adapters around a core that
   knows none of them.

## Four gaps, four answers

| Gap today | Answer in the target picture | Task function | Deep dive |
| --- | --- | --- | --- |
| Offers are written for people | Curated, signed, machine-readable content and a portfolio simulation as data. No chatbot of the provider | Discovery, brand presence without a website visit | [03](deep-dives/03-agent-interfaces.md) |
| Nothing proves who the provider is | The agent checks the signed provider profile against a trust register: company, licence, key, domain. The customer sees the same provider in the wallet. Until that register exists, a qualified seal and the supervisors' registers do the same in more steps | Verifiable provider identity | [07](deep-dives/07-provider-trust.md) |
| The customer cannot delegate with proof | A mandate signed in the EUDI Wallet: operations, product classes, budget, validity, bound to the agent's key. Identity data and declarations come from the wallet, not from the agent | Identity, authorisation, contract | [06](deep-dives/06-identity-and-authorization.md) |
| The process cannot say what comes next | Every answer lists the allowed next actions. A rule set returns one of five outcomes per step | Reliable detection of human intervention | [05](deep-dives/05-human-intervention.md) |

## The landscape and the two journeys

Three areas with different owners. They share nothing but published interfaces and the
formats of the signed artefacts.

```mermaid
flowchart LR
    subgraph customer ["Customer side"]
        person([Customer])
        agent[Customer agent]
        wallet[EUDI Wallet<br/>identity, profile, mandate]
        person --- agent
        person -- "2 mandate, approvals" --> wallet
    end
    subgraph ecosystem ["Ecosystem: owned by neither side"]
        directory[Directories<br/>untrusted]
        register[Trust register<br/>company, licence, key]
    end
    subgraph provider ["Provider side: Fondsgesellschaft"]
        public[Public plane<br/>who we are, what we offer]
        transaction[Transaction plane<br/>depot opening, orders]
    end
    agent -- "1 find" --> directory
    agent -- "1 verify" --> register
    agent -- "1 read offers" --> public
    agent -- "2 open and buy" --> transaction
    wallet <-->|"2 identity data, approvals"| transaction
```

| | Journey 1: find and verify | Journey 2: open and buy |
| --- | --- | --- |
| What happens | The agent finds the provider, verifies it, reads and compares its offers | The agent opens a depot under the customer's mandate and buys a fund |
| Customer data | None | Identity data, declarations, orders |
| Authority needed | None | A mandate or a confirmation signed by the customer |
| Traffic | High and bursty | Low, bounded by real customers |
| Legal weight | Marketing communication | Identification, appropriateness, contract, record keeping |
| Rests on assumptions about 2030 | Little | Much: wallet mandate, acceptance by supervisors |

The split runs through everything that follows: architecture (two planes), roadmap (journey 1
first) and delivery (two streams).

## How much the agent may do

| Level | The agent | The customer | Status |
| --- | --- | --- | --- |
| L0 Inform | Finds, verifies, compares | Nothing; no personal data leaves the agent | Possible today |
| L1 Prepare | Prefills applications and orders | Performs every binding act personally | Possible today; easier with the wallet from 2027 |
| **L2 Mandate** | Acts inside limits the customer signed: opens the depot, buys | Signs once, is informed after every act, can revoke; steps in outside the limits | **Target for 2030** |
| L3 Unlimited delegation | Everything | Nothing | Not planned: no cap on damage, no proof of what the customer wanted |

L1 and L2 use one mechanism: every binding act needs a matching signed artefact. At L1 it is
a confirmation for exactly this act, at L2 a mandate. A mandate is a confirmation with a wider
scope. If mandates for software agents gain no legal recognition, the same system runs at L1.

## When a human steps in

The provider is the regulated party, so the provider detects it, with deterministic rules.
Every rule carries its basis: law, business policy or the customer's mandate.

| Outcome | Meaning | Who acts next | Example in the prototype |
| --- | --- | --- | --- |
| `ALLOW` | Inside mandate and rules | Agent | Order of 200 € inside the budget |
| `CUSTOMER_STEP_UP` | A personal act is required | Customer, in the wallet | Order above the budget; product class not in the mandate; appropriateness warning |
| `MANUAL_REVIEW` | The rules may not decide alone | Back office | PEP hit in the screening |
| `ADVISOR_HANDOFF` | The request needs advice | Advisor of the partner bank | Defined; not triggered in the prototype |
| `REJECT` | Not possible in this channel, with a reason | — | US tax residency, a minor |

Manipulation attempts never reach the rules: a request with a broken mandate or out of order
is refused at the door.

A mandate never covers: issuing or widening a mandate, acknowledging a warning, changing the
reference account, anything above its limits.

## Brand presence without a website visit

The agent reads the provider's content, the customer reads the agent's answer. Presence
therefore means data the agent can quote and attribute: a short portrait in the provider's own
words, product facts without marketing language, and a portfolio simulation that returns
figures with the provider's name, colour and mandatory notices. Everything is signed, so the
agent can show it unchanged and prove where it comes from. No language model of the provider
writes any of it.

## Advice and the partner banks

Advice does not happen in the provider's agent channel. The channel is non-advised: public
tools take product criteria, never personal circumstances, and no tool returns a "best"
product. Advice on the customer's side is the business of whoever operates the agent; advice on
the provider's side is reached by a hand-off to an advisor.

The task asks not to sharpen channel conflicts. Partner banks live on front load and ongoing
commission, about 1.7 bn € (Union Investment) and 1.9 bn € (Deka) in 2025, so an agent
channel that bypasses them would hit the backbone of the network.

| Option | Effect |
| --- | --- |
| A Cheaper direct agent channel | Customers bypass the banks: open conflict |
| **B Assignment to a partner bank at the same price** | Continuity with today's model; the commission needs a real service in return |
| C The agent channel as a shared platform of the network | No bypass at all; more coordination, slower start |
| D Separate brand | The conflict is hidden, not solved |

The choice is a business decision of the client. The recommended default is option B
(D-16), and concept and roadmap build on it: it continues a mechanism that exists today,
sharpens no conflict and needs only that every customer can be assigned to a bank (A-09). A case carries the partner bank, and a
request for advice becomes a lead for that bank. The provider assigns the bank, from an
existing relation or the customer's choice, never from what an agent says; the prototype has
the field and leaves it empty. Nothing in the architecture changes if the client chooses C. Details:
[deep-dives/02](deep-dives/02-advice-boundary.md), [deep-dives/09](deep-dives/09-business-model.md).

## How the concept copes with growing requirements

| What grows | How the concept absorbs it |
| --- | --- |
| Agent traffic | Only the public plane sees bursts. It holds no personal data and is served from a cache; the simulation is a bounded, cacheable pure function |
| Number of customers | The transaction plane is bounded by real customers: even 500,000 openings a year are less than one a minute |
| New agent protocols | A new adapter; the core is untouched |
| New use cases: savings plan, sale, depot transfer | A new process and new rules, not a new architecture |
| New channels: app, partner bank desk | They adopt the same decision services: one rule set, one body of evidence |
| New or changed law | The rule set is versioned data with a legal basis per rule; compliance releases changes |

Next: the [legal view](03-legal-view.md), [identity and security](04-identity-and-security.md)
and the [scenarios](05-scenarios.md) look at this concept from three sides.
