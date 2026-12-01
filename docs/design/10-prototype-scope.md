# 10 — Prototype scope

Status: draft for review · Related decisions: D-08, D-09, D-10, D-11

## Goal

Show one end-to-end scenario that makes the concept tangible: an agent can find and verify the
Fondsgesellschaft, open a depot and buy a fund, and the system reliably stops whenever a human is
required or the agent misbehaves. The weight is on the provider side.

## What is real and what is mocked

| Part | In the prototype | Note |
| --- | --- | --- |
| Agent gateway core (cases, orders, policy, mandates, audit) | Real | The actual subject of the prototype |
| MCP adapter | Real | One adapter proves the adapter idea |
| PostgreSQL | Real | See [08](08-provider-architecture.md) |
| Customer agent | Real, small | PydanticAI; OpenAI model or scripted model |
| Wallet, identification, QES | Mock | Scripted personas |
| PEP and sanctions screening | Mock | Scripted hits per persona |
| Depot / core banking system | Mock | Returns depot number, executes orders |
| Trust registry (supervisory register) | Mock | Lets the agent verify the provider |
| User interface | Minimal | Approval screen, back-office queue, audit timeline |

No LLM runs on the provider side.

## Scenarios

| # | Scenario | Shows |
| --- | --- | --- |
| 1 | "Compare two depots" | Discovery, provider verification, machine-readable offers; no personal data |
| 2 | "Open the depot and buy fund X" (happy path) | Full onboarding and order with customer step-ups |
| 3 | Escalation | PEP hit goes to the back office; Angemessenheit warning goes to the customer; request for advice becomes a hand-off |
| 4 | Manipulation | Skipped step, forged confirmation, data contradicting the verified identity, look-alike provider |

Customer step-ups are bundled into one approval screen where possible (delegation scenario D2 in
[06](06-identity-and-authorization.md)). A standing mandate for later purchases (D3) is an
optional extension.

## Two fictional providers

Scenario 1 compares the depots of two different Fondsgesellschaften. The same gateway image runs
twice with different seed data, which also shows that the gateway is configuration, not one-off
code. A third endpoint is a look-alike that fails verification.

| | Blau Invest | Rot Invest |
| --- | --- | --- |
| Modelled on | Union Investment | Deka |
| Colour in the UI | Blue | Red |

Working names; both are fictional.

### Comparison dimensions

| Dimension | Data needed |
| --- | --- |
| Cost of opening and keeping the depot | Opening fee, yearly depot fee |
| Cost of buying and selling | Front load, order fee per product class, savings plan fee |
| Ongoing cost of comparable positions | TER per product, matched through the index a product tracks |
| Unique positions | Products offered by one provider only |
| Outcome over time | Portfolio simulation, see [03](03-agent-interfaces.md) |

### Product catalogue (seed data)

Each provider offers:

- Own actively managed funds, available only there (unique positions).
- Index products on MSCI World and MSCI Emerging Markets from different issuers, without extra
  depot fee.

The catalogues overlap on purpose in two ways: the same index from different issuers (compare
TER), and the same product at both providers (compare order and depot costs).

All prices, fees and time series are synthetic demo data and are labelled as such in every
response.

## Personas (scripted in the mocks)

| Persona | Behaviour |
| --- | --- |
| Anna | Clean case, experienced with funds: happy path |
| Bernd | Flagged as PEP by the screening mock: back-office review |
| Clara | No experience with the chosen product class: Angemessenheit warning |
| Dana | US tax residency: rejected in the agent channel |

## Stack

| Concern | Choice |
| --- | --- |
| Language | Python 3.12, fully typed, strict type checking |
| Provider API | FastAPI |
| Agent protocol | MCP over Streamable HTTP, official Python SDK |
| Customer agent | PydanticAI; OpenAI model for the live demo, scripted model for a deterministic run |
| Persistence | PostgreSQL, SQLAlchemy 2 (async) |
| UI | TypeScript, Vite, React |
| Tooling | uv and pnpm via asdf, ruff, pytest |
| Runtime | Docker Compose |

## Services in Docker Compose

| Service | Content |
| --- | --- |
| `gateway-blau`, `gateway-rot` | Agent gateway of the two fictional providers |
| `lookalike` | Endpoint with an unverifiable identity |
| `postgres` | Database |
| `mocks` | Wallet, screening, depot system, trust registry |
| `ui` | Approval screen, back-office queue, audit timeline |
| `agent` | Customer agent, started on demand |

## Out of scope

- Real identification, real signatures, real orders.
- Advice (Anlageberatung), see [02](02-advice-boundary.md).
- Authentication of back-office users.
- Production hardening, high availability.

## Build order

Each step leaves a runnable state, so the work can stop after any of them.

1. Gateway core with policy, audit and MCP adapter; mocks; scripted agent; happy path.
2. Escalation and manipulation cases.
3. Second provider, comparison and portfolio simulation; look-alike.
4. Minimal UI.
5. Customer agent with a live LLM.
6. Standing mandate for later purchases.

## Open points

- Index products with real, recognisable product names or fictional issuers. Proposal: fictional
  issuers on real indices, so no real product is shown with invented figures.
- Whether the UI is worth its cost. Proposal: yes, minimal. Without it the step-ups and the audit
  trail are invisible in a demo.
- Live LLM versus scripted run in the demo is decided after the first complete run.
