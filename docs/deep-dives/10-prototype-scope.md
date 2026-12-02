# 10 — Prototype scope

Status: accepted · Related decisions: D-08, D-09, D-10, D-11, D-12

## Goal

Show one end-to-end scenario of the 2030 picture: a customer authorises an agent once, the agent
finds and verifies providers, compares them, opens a depot and buys a fund, and the system
reliably stops whenever a human is required or the agent misbehaves. The weight is on the
provider side.

## What is real and what is mocked

| Part | In the prototype | Note |
| --- | --- | --- |
| Agent gateway core (cases, orders, policy, mandates, audit) | Real | The actual subject of the prototype |
| MCP adapter | Real | One adapter proves the adapter idea |
| PostgreSQL | Real | See [08](08-provider-architecture.md) |
| Customer agent | Real, small | PydanticAI with an OpenAI model; without a key, keywords instead of a model |
| EUDI Wallet: identity data, customer profile, mandate, approvals | Mock | Scripted personas; behaves as assumed for 2030, see [06](06-identity-and-authorization.md) |
| Trust register | Mock | Lets the agent verify the provider, see [07](07-provider-trust.md) |
| Directory | Mock | Where the agent finds providers; untrusted, contains the look-alike |
| PEP and sanctions screening | Mock | Scripted hits per persona |
| Depot / core banking system | Mock | Returns depot number, executes orders |
| User interface | Minimal | Five views, see below |

No LLM runs on the provider side.

## Three fictional providers

The same gateway image runs three times with different seed data. This also shows that the
gateway is configuration, not one-off code. A fourth endpoint is a look-alike that fails
verification.

| | Blau Invest | Rot Invest | Grau Broker |
| --- | --- | --- | --- |
| Modelled on | Union Investment | Deka | Neo-broker |
| Colour in the UI | Blue | Red | Grey |
| Own managed funds | Yes | Yes | No |
| Portfolio simulation | Yes | No | Yes |
| Index products (MSCI World, MSCI Emerging Markets) | Yes | Yes | Yes |
| Partner banks | Yes | Yes | No |
| Cost level | Higher | Higher | Low |

Consequence for the agent: for index products it compares all three; for managed funds only
Blau Invest and Rot Invest remain. Rot Invest appears in tables but in no chart, and between
the two fund companies the agent proposes the one whose figures it can check. A question can
also narrow the comparison to one provider or to named products; the combinations and the
rule for a proposal are described in [03](03-agent-interfaces.md).

### Comparison dimensions

| Dimension | Data needed |
| --- | --- |
| Cost of opening and keeping the depot | Opening fee, yearly depot fee |
| Cost of buying and selling | Front load, order fee per product class, savings plan fee |
| Ongoing cost of comparable positions | TER per product, matched through the index a product tracks |
| Unique positions | Products offered by one provider only |
| What a product is | Description of what it invests in, risk indicator of the Basisinformationsblatt (1 to 7) |
| Outcome over time | Portfolio simulation, see [03](03-agent-interfaces.md) |

### Product catalogue (seed data)

Index products track real indices and come from fictional issuers. The managed funds are
fictional analogues of well-known fund types of the two reference companies.

| Product | Kind | Blau Invest | Rot Invest | Grau Broker |
| --- | --- | --- | --- | --- |
| BlauGlobal | Managed global equity fund | yes | — | — |
| BlauBalance | Managed mixed fund | yes | — | — |
| BlauImmo Deutschland | Open-ended real estate fund | yes | — | — |
| Rot-Weltchampions | Managed global equity fund | — | yes | — |
| RotFonds Deutschland | Managed German equity fund | — | yes | — |
| Rot-Immobilien Europa | Open-ended real estate fund | — | yes | — |
| Rot MSCI World UCITS ETF | Own index product | — | yes | — |
| Indexa MSCI World UCITS ETF | Index product | yes | yes | yes |
| Trackwell MSCI World UCITS ETF | Index product | yes | — | yes |
| Indexa MSCI Emerging Markets UCITS ETF | Index product | yes | yes | yes |
| Trackwell MSCI Emerging Markets UCITS ETF | Index product | — | yes | yes |

The catalogues overlap on purpose in two ways: the same index from different issuers (compare
TER), and the same product at several providers (compare order and depot costs). Third-party
products carry no extra depot fee.

Fees are invented. Price series are derived from public chart data of real index products with
added noise and are not the data of any real product, see `seed/prices/README.md`. Every
simulation result is labelled as demo data.

## Scenarios

| # | Scenario | Shows |
| --- | --- | --- |
| 1 | "Welche Anbieter haben gemanagte Fonds?" | Discovery, provider verification, machine-readable offers; the broker is left out, the simulation is rendered by the agent, and the provider whose figures can be checked is proposed; no personal data |
| 2 | Mandate, then "Eröffne das Depot und kaufe Fonds X" | Customer sets limits once in the wallet; the agent opens the depot and buys without further interaction |
| 3 | Escalation | Order above the budget and a sale outside the mandate go back to the customer; PEP hit goes to the back office; Angemessenheit warning goes to the customer |
| 4 | Manipulation | Altered or revoked mandate, skipped step, approval reused for a changed order, look-alike provider |

In scenario 1 the agent proposes a provider on the basis of the providers' data. It names no
product for an order, and it acts only after the customer asked for it in the chat. The legal
side of such proposals is covered in [02](02-advice-boundary.md) and is not a subject of the
demo.

## Personas (scripted in the mocks)

| Persona | Behaviour |
| --- | --- |
| Anna | Clean case, experienced with funds: happy path |
| Bernd | Flagged as PEP by the screening mock: back-office review |
| Clara | No experience with the chosen product class: Angemessenheit warning |
| Dana | US tax residency: rejected in the agent channel |
| Emil | A minor: rejected in the agent channel |

## Language

| Artefact | Language |
| --- | --- |
| Everything a person reads or hears: all UI views, agent dialogue, provider content (product texts, notices, contract documents), notifications | German |
| Code, comments, identifiers, tool names and schemas, repository documentation | English |

## User interface

One small web application with five views:

| View | Side | Content |
| --- | --- | --- |
| Kundenagent | Customer | Chats, new and earlier ones; renders portraits, comparisons and simulation charts from provider data; colour shows what differs between the lines of a chart, providers or products |
| Wallet | Customer | Issue and revoke a mandate, approve step-ups, notifications |
| Personen | Customer | Choose a prepared person or add one of one's own |
| Backoffice | Provider | Queue of cases in manual review, approve or reject |
| Audit-Protokoll | Provider | Timeline of a case with every decision and its basis |

## Stack

| Concern | Choice |
| --- | --- |
| Language | Python 3.12, fully typed, strict type checking |
| Provider API | FastAPI |
| Agent protocol | MCP over Streamable HTTP, official Python SDK |
| Customer agent | PydanticAI; an OpenAI model for free language, keywords without a key, a fixed script for a deterministic run |
| Persistence | PostgreSQL, SQLAlchemy 2 (async) |
| UI | TypeScript, Vite, React |
| Tooling | uv and pnpm via asdf, ruff, pytest |
| Runtime | Docker Compose |

## Services in Docker Compose

| Service | Content |
| --- | --- |
| `gateway-blau`, `gateway-rot`, `gateway-grau` | Agent gateway of the three fictional providers |
| `lookalike` | Endpoint with an unverifiable identity |
| `postgres` | Database |
| `mocks` | Wallet, trust register, directory, screening, depot system |
| `agent` | Customer agent with a small web service for the chat view; also runs the scripted demo |
| `ui` | The five views |

## Build order

The work is time-boxed. Each step leaves a runnable state, so it can stop after any of them.

1. Gateway core with mandate check, policy, audit and MCP adapter; mocks; scripted agent; happy path.
2. Escalation and manipulation cases.
3. Three providers, comparison and portfolio simulation; look-alike.
4. UI.
5. Customer agent with a live LLM.

## Simplifications in the code

| Target design | Prototype |
| --- | --- |
| Budget per order, per month and in total | Per order and in total |
| Agent signs every request | A short-lived, single-use proof bound to mandate and provider, not to the request content |
| One-off orders and savings plans | One-off purchases and sales |
| Wallet presents signed credentials | The wallet mock returns the data over its interface |
| Durable workflow engine | Explicit state machine, state in the database |
| State change and audit event in one transaction | Separate transactions per storage call |
| The agent understands free language | With an API key through a language model; without one, requests are mapped to actions by keywords |
| Light and dark appearance | Light only |
| Chats and wallet contents are stored durably | Kept in memory; they are gone when the customer-side services restart |
| Keys in a hardware module, certificates from the register | Demo keys derived from fixed labels |
| Pre-contractual and cost information delivered to the wallet before contract and order | Notifications after each act only |
| Version of the rule set in every audit record | Rule identifiers and outcome only |

## The customer agent and its language model

The agent consists of four actions (compare, open a depot, place an order, ask for the status)
and a language model that chooses among them. Three properties keep the model from becoming a
risk:

| Property | How it is achieved |
| --- | --- |
| The model sees no mandate, no key and no personal data | Tokens are attached to requests below the model; identity data flows from the wallet to the provider |
| The model cannot widen what is possible | It can call the four actions only; their results are already verified against the trust register and the providers' signatures |
| A misled model does limited damage | The provider checks every action against the mandate and trusts nothing the agent says |

Tables and charts are produced by the actions as structured data and shown as they are. The
model adds a short text and cannot alter the figures a customer sees.

The model is told to propose but to act only on an explicit request. This instruction is a
convenience, not a control: the control is the mandate.

For an order the agent names neither product nor amount. The next steps it offers are
sentences with gaps ("Kaufe für … € das Produkt … bei Blau Invest"), and an order without
exactly one named product is answered with a question, not with a choice of the agent's own.
A ready-made "buy this product for this amount" would read as a personal recommendation; see
[02](02-advice-boundary.md).

## Out of scope

- Real identification, real signatures, real orders.
- Advice by the provider, see [02](02-advice-boundary.md).
- Authentication of back-office users.
- Production hardening, high availability.
