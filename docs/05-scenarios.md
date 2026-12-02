# 5 — End-to-end scenarios

**In one sentence:** one main scenario runs from a question in a chat to a fund in a depot
with a single signature of the customer; seven variations show where the same system stops,
asks a human or refuses.

All scenarios run in the prototype, in the browser and as a script; how to start them is in
the [README](../README.md). Persons, providers and figures are fictional.

## The main scenario: from a question to a fund in the depot

Anna is interested in managed funds. She has an assistant, a wallet, and no depot.

```mermaid
sequenceDiagram
    autonumber
    actor C as Anna
    participant A as Customer agent
    participant W as Wallet
    participant R as Trust register
    participant P as Blau Invest
    rect rgb(240, 246, 246)
    Note over C,P: Journey 1: find and verify, no personal data
    C->>A: Which providers have managed funds?
    A->>R: verify every listed provider
    Note over A: The look-alike is discarded,<br/>the broker has no such funds
    A->>P: portrait, products, costs, simulation
    P-->>A: signed content
    A-->>C: comparison of two fund companies, proposal with its reason
    end
    rect rgb(253, 246, 232)
    Note over C,P: Journey 2: open and buy under a mandate
    C->>W: sign mandate: open depot, buy managed funds, 500 € per order
    C->>A: Open a depot at Blau Invest
    A->>P: start depot opening, with mandate and proof
    P->>W: identity data and profile under the mandate
    W-->>C: notification
    Note over P: Screening and rules: allow
    A->>P: open depot
    P-->>A: depot number
    C->>A: Buy BlauGlobal for 200 €
    A->>P: order: BlauGlobal, 200 €
    Note over P: Inside the mandate: executed
    P-->>W: notification
    end
```

What the customer did: asked a question, signed one mandate, said where to open the depot and
what to buy for which amount. What the customer did not do: fill in a form, identify in a
separate app, type a tax ID, confirm with a TAN, wait for a letter. That the customer names
product and amount is intended: the agent executes, it does not choose (see the
[legal view](03-legal-view.md)).

Not in the prototype: in the target design the provider delivers its pre-contractual documents
to the wallet before step 11, and cost information and Basisinformationsblatt before the
order of step 14 is executed.

## Main scenario and variations

Rows 1 and 2 are the main scenario; rows 3 to 9 are the variations.

| # | Scenario | Trigger | Outcome | Who acts | Person |
| --- | --- | --- | --- | --- | --- |
| 1 | Find, verify, compare | A question about managed funds | Look-alike discarded, broker left out, two fund companies compared, one proposed | Agent | anyone |
| 2 | Open and buy inside the mandate | Mandate with a budget; order of 200 € | Depot opened, order executed at once, without a further approval | Agent | Anna |
| 3 | Order above the budget | Order of 900 € with a limit of 500 € | Approval request in the wallet; executed after the customer's signed confirmation | Customer | Anna |
| 4 | Operation or product class outside the mandate | A sale; an index fund under a mandate for managed funds | Approval request in the wallet | Customer | Anna |
| 5 | Product not appropriate | No experience with the product class | Warning the customer must acknowledge personally; a mandate never covers it | Customer | Clara |
| 6 | Screening hit | Politically exposed person | Case waits for the back office, which sees the rule and its legal basis (§ 15 GwG) | Back office | Bernd |
| 7 | Not possible in this channel | US tax residency; a minor | Rejected with a reason the agent can pass on | — | Dana, Emil |
| 8 | Manipulation | Altered, copied, revoked or expired mandate; skipped step; replayed proof; reused approval; look-alike provider | Refused; attempts with a wrong mandate, proof or step are recorded | — | any |
| 9 | The mandate changes | The customer revokes the mandate or issues a wider one | Revocation holds from the next request; the same case continues under the new mandate; a waiting order is checked again | Customer | Anna |

## The process behind the scenarios

Two small state machines. The provider accepts only the transitions shown; any other request
is refused and recorded.

```mermaid
stateDiagram-v2
    direction LR
    state "Depot opening" as case {
        [*] --> started
        started --> identified: identity data from the wallet
        started --> rejected: rules reject, for example a minor
        identified --> cleared: screening and rules allow
        identified --> in_review: rules ask for the back office
        in_review --> cleared: approved
        in_review --> rejected: declined
        cleared --> opened: depot created
    }
```

```mermaid
stateDiagram-v2
    direction LR
    state "Order" as order {
        [*] --> proposed
        proposed --> executed: inside the mandate
        proposed --> awaiting_customer: outside the mandate, or a warning
        proposed --> rejected
        awaiting_customer --> executed: signed confirmation, or a new mandate covers it
        awaiting_customer --> cancelled
        awaiting_customer --> rejected
    }
```

## What each scenario proves

| Function demanded by the task | Scenario |
| --- | --- |
| Discovery and reachability for customer agents | 1 |
| Verifiable provider identity | 1, 8 (look-alike) |
| Brand presence without a website visit | 1: portrait in the provider's own words; simulation under its name and colour with its notices |
| Depot opening with proof of identity, authorisation and contract | 2 |
| Reliable detection that a human must step in | 3, 4, 5 (customer) · 6 (back office) · 7 (not at all) |
| Robustness against manipulation | 8 |

## Scenarios of the concept that the prototype leaves out

| Scenario | Where it is covered | Why not built |
| --- | --- | --- |
| Hand-off to an advisor of the partner bank | `ADVISOR_HANDOFF` is defined as an outcome, no rule returns it yet; [deep-dives/02](deep-dives/02-advice-boundary.md) | Needs partner data of the client; no public tool takes personal circumstances |
| An existing customer connects an agent, approval in the provider's app | Step A of the roadmap | In the market today; shows nothing new |
| The agent prepares, the customer approves everything once | Step C of the roadmap; [deep-dives/06](deep-dives/06-identity-and-authorization.md), D2 | Same check as the mandate with a narrower artefact |
| Savings plan, sale and switch, depot transfer, service requests | [Target architecture](06-target-architecture.md), "beyond depot opening" | A new process and rules each, no new mechanism |
| Depot for a child | [Decision log](decision-log.md), D-09 | Two guardians; rejected in the agent channel |

Deep dive: [10 prototype scope](deep-dives/10-prototype-scope.md) with providers, products,
personas and simplifications.
