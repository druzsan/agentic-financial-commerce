# 6 — Target architecture and technology

State of facts: 2026-12-01 · Related decisions: D-03, D-10, D-15, D-18, D-19, D-20.

**In one sentence:** an own agent stack with a public plane and a transaction plane goes
first; by 2030 its rules, mandates, evidence and identification serve every channel; the
provider builds only what encodes its own process and buys or reuses the rest.

## The decision

| | Stage 1, from 2027 | Target 2030 |
| --- | --- | --- |
| Shape | Two planes: a public plane for journey 1, a transaction plane for journey 2 | The same planes |
| Rules, mandates and consent, evidence, identification | Modules inside the agent core, each behind an interface | Decision services used by all channels |
| Other channels: website, app, partner bank desk | Unchanged | Adopt the decision services one by one |

Stage 1 is the target with the decision services still inside the core. Moving them out is a
change of deployment, not a redesign, and it happens when a second channel needs the same
decision.

```mermaid
flowchart LR
    agent([Customer agent])
    wallet([Wallet])
    staff([Back office])
    subgraph provider ["Provider side"]
        subgraph pub ["Public plane: no personal data"]
            offers[Offer service<br/>profile, portrait, products,<br/>simulation, all signed]
        end
        subgraph tx ["Transaction plane: personal data"]
            channel[Agent channel<br/>protocol adapters,<br/>no data, no key]
            processes[Processes<br/>depot opening, orders, more]
            channel --> processes
        end
        subgraph shared ["Decision services: one set for all channels"]
            rules[Rules]
            consent[Mandates and consent]
            evidence[Evidence]
            ident[Identification]
        end
        others[Website, app,<br/>partner bank desk]:::existing
        product[Product data]:::existing
        records[Depot system, screening, CRM]:::existing
    end
    agent -- "1 find and verify" --> offers
    agent -- "2 open and buy" --> channel
    offers --> product
    processes --> shared
    others -.-> shared
    processes --> records
    shared <--> wallet
    staff --> processes
    classDef existing stroke-dasharray: 5 5
```

Dashed: systems the provider has today. They stay the systems of record, behind an
integration layer.

Why two planes: the public plane has no path to personal data, so a fault or an attack there
cannot expose a customer, and it can go live alone. On the transaction plane the part that
faces the internet only translates protocols and holds neither data nor keys.

## Options that were considered

| Option | Verdict |
| --- | --- |
| A Agent facade on the existing onboarding | Rejected: puts mandates and agent traffic into a process built for a person in a browser, and presumes an own onboarding that may not exist |
| **B Own agent stack with two planes** | **Stage 1.** Built for agents, independent of the pace of other channels. Weakness: a second rule set next to the other channels |
| **C Two planes on shared decision services** | **Target 2030.** One rule set and one body of evidence, without moving the other channels to a new platform |
| D One onboarding core for all channels | Rejected as a plan: the agent channel would wait for the replacement of what exists |

Overturned if the client already runs a channel-neutral onboarding platform, or if no second
channel ever needs the shared decisions; then stage 1 is the end state.

## Beyond depot opening

A further use case is a new process and new rules, not a new architecture.

| Use case | What is new | What is reused |
| --- | --- | --- |
| Savings plan | A standing order and a mandate scope for it | Mandate check, rules, evidence |
| Sale and switch | Rules for the payout to the reference account | Order process, approval in the wallet |
| Depot transfer from another institution | A process with a third party | Mandate, evidence, long-running process |
| Service: tax exemption order, change of data | Processes; rules on what a mandate never covers | Approval in the wallet |
| Read access for existing customers | Delegation at the provider with scopes | Agent channel, evidence |
| Hand-off to an advisor | A lead interface to the partner bank | The outcome exists in the rules |
| Offers of the partner banks | A profile per bank under the same trust anchor | Offer service |
| Further channels and protocols | An adapter each | Everything behind it |

## Build, buy, reuse

Three rules decide. **Buy** what the law wants certified and what every company needs alike.
**Reuse** what the client already runs. **Build** what encodes the provider's own process and
what no market offers.

| Build | Buy | Reuse from the client |
| --- | --- | --- |
| Offer service: the brand presence towards agents | Edge: firewall, cache, API gateway | Product and price data, product documents |
| Agent channel, on the official MCP SDK | Wallet verifier (relying-party product) | Depot system, customer and partner data |
| Processes: depot opening, orders | Qualified seals, signatures and time stamps | Screening (anti-money-laundering system) |
| Rule set | Hardware security module, managed database, monitoring | Identification provider for the other means |
| Mandates and consent | Immutable storage for evidence | Case management for the back office |
| Evidence; integration layer | | Staff identity |

Not the provider's to build: wallet, trust register, directories. No onboarding suite is
bought, because none models mandates of agents. What is built is small on purpose: the whole
gateway of the prototype is about 2,700 lines.

## Technology

| Concern | Decision | Replaced when |
| --- | --- | --- |
| Language | Typed Python on both planes. Nothing needs an answer in milliseconds: funds are priced once a day, and the time goes into calls to wallet, screening and depot system | The client's platform standard allows only the JVM in regulated production. This is settled before building starts (milestone M0); the core of about 2,700 lines ports in weeks, with its tests |
| Interface to agents | MCP first, as a thin stateless adapter; REST alongside | Large assistants stop using third-party MCP servers, or a regulator prescribes an interface |
| Persistence | PostgreSQL: state table plus an append-only, hash-chained audit table; evidence also in immutable storage | — |
| Processes | An explicit state machine with its state in the database. Waiting for a person costs nothing there | Temporal, with the first process that needs timers, retries or calls to third parties over days: savings plan, depot transfer |
| Rules | Code, each rule with outcome and legal basis | Open Policy Agent, when another channel uses the rules or compliance releases them without a software release |
| Signed artefacts | Keys in a security module; public content under a qualified seal; identity data in the wallet's formats inside the bought verifier; mandate and confirmation in an own format behind an interface | A mandate format becomes a standard |
| Platform | The client's platform for regulated workloads decides; otherwise Azure in a German region, keys under the client's control | Supervisor or policy excludes providers from the United States; only the transaction plane holds personal data, and everything above the platform is portable |
| Language model | None on the provider side | — |

Before going live the prototype needs, among others: real keys in a security module, a
qualified seal, the wallet verifier, a signature over each request, the split into channel
and core, a login for the back office, state change and audit record in one transaction. The
full list is in the deep dive.

## Robust against deprecation

| What may change | How the system is shielded |
| --- | --- |
| Agent protocols: MCP revisions, A2A, commerce protocols | A thin adapter per protocol; the core knows none |
| Wallet formats: SD-JWT VC, mdoc, OpenID4VP | Inside the bought verifier, behind the identification interface |
| A mandate standard | Own format behind the interface of mandates and consent |
| Workflow and rule engine, cloud | Behind interfaces; adopted on a condition, replaceable |
| Law on delegation | The mechanism stays; the scope of the signed artefact follows the law |

Deep dives: [08 provider architecture](deep-dives/08-provider-architecture.md) with persistence, workflow
engine and security · [03 agent interfaces](deep-dives/03-agent-interfaces.md) with the
protocol comparison and the load assessment.
