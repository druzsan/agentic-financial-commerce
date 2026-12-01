# Agentic Commerce im Finanzvertrieb

Concept and prototype for the agent-based opening of a securities depot at a German fund company,
target picture 2030.

Personal AI agents increasingly research, compare and buy products for their users, including
regulated financial products. This repository answers the question what a fund company has to
build so that such agents can find it, trust it, open a depot and buy a fund, without breaking
regulation and without bypassing the people who have to decide.

**Status:** analysis and design are documented. Three providers and a look-alike run end to end
in Docker Compose: gateways with MCP and PostgreSQL, mocked wallet and registers, and a
scripted customer agent that finds, verifies and compares the providers, opens a depot and
buys. The user interface and the agent with a language model follow.

## Line of reasoning

| Step | Question | Result | Document |
| --- | --- | --- | --- |
| 1 | How is a depot opened today? | Eleven steps built for a human at a screen; four things are missing for agents | [Ist-Analyse](docs/ist-analyse.md) |
| 2 | Who is the client? | Fund company with own depots and a network of partner banks | [Client archetype](docs/design/01-client-archetype.md) |
| 3 | How does an agent reach the provider? | Protocol-neutral core with thin adapters, MCP first; signed machine-readable content instead of an own chatbot | [Agent interfaces](docs/design/03-agent-interfaces.md) |
| 4 | How does the agent know the provider is real? | Verification against a trust register, visible to the customer in the wallet | [Provider trust](docs/design/07-provider-trust.md) |
| 5 | How does the customer hand over authority? | A mandate with explicit limits, signed once in the EUDI Wallet | [Identity and authorisation](docs/design/06-identity-and-authorization.md) |
| 6 | How much may the agent do? | Everything inside the mandate; everything else returns to the customer | [Autonomy levels](docs/design/04-autonomy-levels.md) |
| 7 | When must a human step in, and who notices? | Deterministic rules on the provider side; three human roles | [Human intervention](docs/design/05-human-intervention.md) |
| 8 | Where does advice happen? | Not in the agent channel of the provider; hand-off to an advisor | [Advice boundary](docs/design/02-advice-boundary.md) |
| 9 | What does the system look like? | One onboarding core for all channels, integration layer, Azure | [Architecture](docs/design/08-provider-architecture.md) |
| 10 | What does it mean for the business? | Options for partner banks and for payments to agent providers | [Business questions](docs/design/09-business-model.md) |
| 11 | What is built? | Three fictional providers, a customer agent, mocked wallet and registers | [Prototype scope](docs/design/10-prototype-scope.md) |

All decisions with options, criteria and what could overturn them: [decision log](docs/decision-log.md).
What the work assumes: [assumptions](docs/assumptions.md).

## Three ideas that carry the design

1. **The agent acts, the customer authorises, rules decide.** No language model sits on the
   transaction path of the provider. Whether an action is allowed is decided by deterministic
   rules, checked against an artefact the customer signed.
2. **Everything an agent sends is untrusted.** Authority comes from a signed mandate or a signed
   confirmation, never from what the agent claims.
3. **Protocols change, the core stays.** Agent protocols are adapters around a core that knows
   none of them.

## Scenarios of the prototype

| # | Scenario | What it shows |
| --- | --- | --- |
| 1 | The customer asks the agent to compare depots for a savings plan | The agent finds three providers, verifies them, reads their offers and renders a cost comparison and a simulation from their data. No personal data is involved |
| 2 | The customer issues a mandate with a budget; the agent opens a depot and buys a fund | Identity data and declarations come from the wallet; the provider checks every action against the mandate |
| 3 | Something needs a human | An order above the budget returns to the customer; a hit in the screening goes to the back office; a warning must be acknowledged by the customer |
| 4 | Something is wrong | An altered mandate, a skipped step, contradicting data and a look-alike provider are detected and rejected |

The three providers are fictional: Blau Invest and Rot Invest are fund companies with own managed
funds and partner banks, Grau Broker offers index products only. All figures are synthetic.

## Repository

| Path | Content |
| --- | --- |
| `docs/` | Analysis, design documents, decision log, assumptions |
| `src/artefacts/` | Signed artefacts shared by wallet, agent and provider: mandate, agent proof, confirmation |
| `src/gateway/domain/` | Processes as state machines, policy engine with the rule set, audit trail |
| `src/gateway/application/` | Use cases: authorisation, depot opening, orders |
| `src/gateway/ports.py` | Interfaces to storage, wallet, screening and depot system |
| `src/gateway/adapters/` | MCP tools for agents, REST for wallet and back office, PostgreSQL, HTTP clients |
| `src/gateway/app.py` | Where everything is wired together |
| `src/mocks/` | Stand-ins: wallet, trust register, screening, depot system; scripted personas |
| `src/customer_agent/` | The customer's side: provider verification, MCP client, scripted run |
| `seed/` | What makes a gateway instance a specific provider: profile, depot model, products, prices |
| `migrations/` | Database schema as Alembic migrations, one table per migration |
| `tools/` | How the price files were prepared |
| `tests/` | Rules, processes and end-to-end scenarios against the core |

## Reading the code

A good order to read the core:

1. `src/artefacts/mandate.py`: what a customer authorises.
2. `src/gateway/domain/cases.py` and `orders.py`: the two processes as transition tables.
3. `src/gateway/domain/rules.py`: every rule with its consequence and basis.
4. `src/gateway/application/onboarding.py` and `orders.py`: how a request is checked, decided and recorded.
5. `tests/gateway/test_scenarios.py`: the scenarios, including the manipulation attempts.
6. `src/gateway/adapters/mcp_tools.py`: the same use cases as tools for agents.
7. `src/gateway/domain/simulation.py`: the portfolio simulation as one pure function.
8. `src/customer_agent/scripted.py`: the whole chain from the agent's point of view.

## Running the prototype

Requires Docker with Compose.

```sh
docker compose up -d --build
docker compose run --rm agent
```

The second command runs the scripted agent for the customer Anna:

1. It finds four listed providers, verifies them against the trust register and discards the
   look-alike.
2. It compares depot costs, comparable index products and the products only one provider has.
3. It asks each provider to simulate the same savings plan and checks the signatures.
4. With a mandate from the customer it opens a depot, buys inside the mandate, and places one
   order above it that the customer approves in the wallet.

A second argument chooses the provider; without it the agent's proposal is taken. Other
customers take other paths:

```sh
docker compose run --rm agent python -m customer_agent.scripted anna blau    # at Blau Invest
docker compose run --rm agent python -m customer_agent.scripted bernd blau   # review by the back office
docker compose run --rm agent python -m customer_agent.scripted clara        # appropriateness warning
docker compose run --rm agent python -m customer_agent.scripted dana         # rejected
```

What the provider side looks like while this runs:

| Address | Content |
| --- | --- |
| http://localhost:8001/docs | REST interface of the gateway of Blau Invest: wallet callbacks, back office, audit (Rot Invest: 8002, Grau Broker: 8003) |
| http://localhost:8001/backoffice/cases?status=in_review | Cases waiting for the back office |
| http://localhost:8001/audit/{case_id} | Audit trail of a case with the result of the chain check |
| http://localhost:8100/docs | The mocks: wallet, trust register, directory, screening, depot system |

Agents reach the gateway through two MCP endpoints: `/public/mcp` without authority, and
`/transactions/mcp`, where every request carries the mandate and a fresh agent proof in HTTP
headers.

## Running the tests

Requires the tool versions in `.tool-versions` (Python and uv).

```sh
uv sync
uv run pytest
uv run ruff check . && uv run mypy
```

The storage adapters and the migrations are tested against the PostgreSQL of Docker Compose:

```sh
docker compose up -d postgres
TEST_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5433/postgres uv run pytest
```

## Language

Documentation and code are in English. Everything a person reads inside the prototype (user
interface, agent dialogue, provider content) is in German.
