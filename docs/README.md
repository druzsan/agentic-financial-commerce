# Documentation

Task: concept and prototype for the agent-based opening of a securities depot at a German
fund company, target picture 2030.

**The answer in four sentences.** Opening a depot today is eleven steps built for a person at
a screen; for agents four things are missing: readable offers, a way to verify the provider,
a way to delegate with proof, and a process that says when a human is needed. In the target
picture the customer signs a mandate with explicit limits once in the EUDI Wallet; the agent
finds, verifies and compares providers, opens the depot and buys inside those limits.
Deterministic rules at the provider decide every step, and no language model sits on its
transaction path. The provider builds a public plane to be found and verified and a
transaction plane to open and buy; by 2030 their rules, mandates and evidence serve every
channel.

## Core: read these

Documents 1 to 6 each start with its message in one sentence.
Decision log and assumptions are for reference.

| # | Document | Question it answers | Part of the task |
| --- | --- | --- | --- |
| 1 | [Ist-Analyse](01-ist-analyse.md) | How is a depot opened today, and what is missing for agents? | 1 Ist-Analyse |
| 2 | [Target concept 2030](02-target-concept.md) | What does the agent-based opening look like, and how does it grow? | 2 Technical concept |
| 3 | [Legal view](03-legal-view.md) | What is the legal position of customer, agent and Fondsgesellschaft? | 2 |
| 4 | [Identity and security](04-identity-and-security.md) | Who proves what to whom, and what can an agent not do? | 2 |
| 5 | [End-to-end scenarios](05-scenarios.md) | What happens in the main scenario, and where does the system stop? | 2 Prototype |
| 6 | [Target architecture and technology](06-target-architecture.md) | What is built, bought and reused, on which stack? | 3 Handlungsdimensionen |
| | [Decision log](decision-log.md) | Every central decision: options, criteria, choice, what could overturn it | Entscheidungslog |
| | [Assumptions](assumptions.md) | What the work assumes, and what follows if an assumption is wrong | Assumptions |

## Deep dives: only when a question goes deeper

Nothing in the core depends on having read them. They hold the full reasoning, the options
that were rejected, and the sources.

| Document | Content |
| --- | --- |
| [00 Ist-Analyse, full](deep-dives/00-ist-analyse.md) | Walk-through of one provider from its own documents, comparison of five providers, sources |
| [01 Client archetype](deep-dives/01-client-archetype.md) | Union Investment and Deka as references; the fictional client |
| [02 Advice boundary](deep-dives/02-advice-boundary.md) | Where advice happens, who is liable, guardrails against accidental advice |
| [03 Agent interfaces](deep-dives/03-agent-interfaces.md) | Protocol comparison, brand presence as data, portfolio simulation, load |
| [04 Autonomy levels](deep-dives/04-autonomy-levels.md) | Levels L0 to L3, privacy techniques, safeguards on the customer's side |
| [05 Human intervention](deep-dives/05-human-intervention.md) | The full catalogue of cases for customer, back office and advisor |
| [06 Identity and authorisation](deep-dives/06-identity-and-authorization.md) | Identification law from 2027, six ways to delegate, the wallet mandate in detail |
| [07 Provider trust](deep-dives/07-provider-trust.md) | What proves a provider today, and the trust register assumed for 2030 |
| [08 Provider architecture](deep-dives/08-provider-architecture.md) | Components, persistence, workflow engine, security measures, deployment |
| [09 Business questions](deep-dives/09-business-model.md) | Partner banks and the channel conflict; payments to agent providers |
| [10 Prototype scope](deep-dives/10-prototype-scope.md) | Providers, products, personas, what is mocked, simplifications |

Facts with a date reflect the state of 2026-12-01; legal statements are orientation, not legal
advice.
