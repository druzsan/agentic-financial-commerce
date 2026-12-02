# Agentic Commerce im Finanzvertrieb

Concept and prototype for the agent-based opening of a securities depot at a German fund company,
target picture 2030.

Personal AI agents increasingly research, compare and buy products for their users, including
regulated financial products. This repository answers the question what a fund company has to
build so that such agents can find it, trust it, open a depot and buy a fund, without breaking
regulation and without bypassing the people who have to decide.

**Status:** analysis and concept are documented in [docs/](docs/README.md). Three providers and a look-alike run end to end
in Docker Compose: gateways with MCP and PostgreSQL, mocked wallet and registers, a customer
agent that finds, verifies and compares the providers, opens a depot and buys, and a user
interface with five views. With an API key the agent understands free language through a
language model; without one it maps requests to its actions by keywords.

## Line of reasoning

| Step | Question | Result | Document |
| --- | --- | --- | --- |
| 1 | How is a depot opened today? | Eleven steps built for a human at a screen; four things are missing for agents | [Ist-Analyse](docs/01-ist-analyse.md) |
| 2 | Who is the client? | Fund company with own depots and a network of partner banks | [Client archetype](docs/deep-dives/01-client-archetype.md) |
| 3 | How does an agent reach the provider? | Protocol-neutral core with thin adapters, MCP first; signed machine-readable content instead of an own chatbot | [Target concept](docs/02-target-concept.md), [agent interfaces](docs/deep-dives/03-agent-interfaces.md) |
| 4 | How does the agent know the provider is real? | Verification against a trust register, visible to the customer in the wallet | [Identity and security](docs/04-identity-and-security.md), [provider trust](docs/deep-dives/07-provider-trust.md) |
| 5 | How does the customer hand over authority? | A mandate with explicit limits, signed once in the EUDI Wallet | [Identity and security](docs/04-identity-and-security.md), [legal view](docs/03-legal-view.md) |
| 6 | How much may the agent do? | Everything inside the mandate; everything else returns to the customer | [Target concept](docs/02-target-concept.md), [autonomy levels](docs/deep-dives/04-autonomy-levels.md) |
| 7 | When must a human step in, and who notices? | Deterministic rules on the provider side; three human roles | [Scenarios](docs/05-scenarios.md), [human intervention](docs/deep-dives/05-human-intervention.md) |
| 8 | Where does advice happen? | Not in the agent channel of the provider; hand-off to an advisor | [Legal view](docs/03-legal-view.md), [advice boundary](docs/deep-dives/02-advice-boundary.md) |
| 9 | What does the system look like? | A public plane to be found and verified, a transaction plane to open and buy; decisions shared with all channels by 2030 | [Target architecture](docs/06-target-architecture.md) |
| 10 | What does it mean for the business? | Options for partner banks and for payments to agent providers | [Business questions](docs/deep-dives/09-business-model.md) |
| 11 | What is built? | Three fictional providers, a customer agent, mocked wallet and registers | [Scenarios](docs/05-scenarios.md), [prototype scope](docs/deep-dives/10-prototype-scope.md) |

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
| 1 | The customer is interested in managed funds and asks which providers have them | The agent finds the providers, verifies them and discards a look-alike, leaves out the broker that has no such funds, and compares the two fund companies from their own data. It proposes the one whose figures it can check. No personal data is involved |
| 2 | The customer issues a mandate with a budget; the agent opens a depot and buys a fund | Identity data and declarations come from the wallet; the provider checks every action against the mandate |
| 3 | Something needs a human | An order above the budget returns to the customer; a hit in the screening goes to the back office; a warning must be acknowledged by the customer |
| 4 | Something is wrong | An altered or revoked mandate, a skipped step, a reused approval and a look-alike provider are detected and rejected |

The three providers are fictional: Blau Invest and Rot Invest are fund companies with own managed
funds and partner banks, Grau Broker offers index products only. Blau Invest and Grau Broker
offer a portfolio simulation; Rot Invest publishes its conditions only. All figures are synthetic.

## Repository

| Path | Content |
| --- | --- |
| `docs/` | Six core documents, decision log, assumptions and deep dives; start at [docs/README.md](docs/README.md) |
| `src/artefacts/` | Signed artefacts shared by wallet, agent and provider: mandate, agent proof, confirmation |
| `src/gateway/domain/` | Processes as state machines, policy engine with the rule set, audit trail |
| `src/gateway/application/` | Use cases: authorisation, depot opening, orders |
| `src/gateway/ports.py` | Interfaces to storage, wallet, screening and depot system |
| `src/gateway/adapters/` | MCP tools for agents, REST for wallet and back office, PostgreSQL, HTTP clients |
| `src/gateway/app.py` | Where everything is wired together |
| `src/mocks/` | Stand-ins: wallet, trust register, screening, depot system; scripted personas |
| `src/customer_agent/` | The customer's side: provider verification, MCP client, the agent's actions, the language model on top of them, web service and scripted run |
| `ui/` | The five views in German: Kundenagent, Wallet, Personen, Backoffice, Audit-Protokoll |
| `seed/` | What makes a gateway instance a specific provider: profile, depot model, products, prices |
| `migrations/` | Database schema as Alembic migrations, one table per migration |
| `tools/` | How the price files were prepared |
| `Makefile` | The common commands; `make help` lists them |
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
9. `src/customer_agent/language.py`: what the language model may do, and what it never sees.

## Running the prototype

Requires Docker with Compose and make.

```sh
make up      # build and start everything
make demo    # the scripted agent on the command line
make down
```

The language model is optional. To use it, copy `.env.example` to `.env` and enter an OpenAI
API key. Without a key everything works; the chat then understands the suggested sentences.

### In the browser

http://localhost:8080 shows both sides of the process.

| View | Side | What it shows |
| --- | --- | --- |
| Kundenagent | Customer | Chats with the agent, new and earlier ones: verified and discarded providers, each provider in its own words, the comparison limited to the providers and products that were asked about, simulations as charts, cases and orders |
| Wallet | Customer | Identity data and customer profile, the mandate for the agent, approval requests of providers, notifications |
| Personen | Customer | The prepared persons and a form to add a person of one's own |
| Backoffice | Provider | Cases the rules could not decide alone, with the rule and its legal basis |
| Audit-Protokoll | Provider | Every event of a case and whether the hash chain is intact |

A walk through all four scenarios, and a few things to try:

1. **Kundenagent:** "Welche Anbieter haben gemanagte Fonds?", or with a language model any
   sentence of your own. The look-alike is discarded, and the broker is left out because it
   has no such funds. The two fund companies are compared. Only Blau Invest gets a chart:
   Rot Invest offers no simulation, and for that reason the agent proposes Blau Invest.
   Narrower questions show only what they ask about: "Vergleiche alle gemanagten Fonds von
   Blau Invest" (several products in one depot), "Vergleiche die ETFs auf den MSCI World bei
   Blau Invest" (one index from several issuers).
2. "Eröffne ein Depot bei Blau Invest". The agent asks for a mandate.
3. **Wallet:** sign the mandate; it is preset to managed equity funds. Back in the chat,
   repeat the request: the depot is opened without further questions.
4. Buy for 200 € (inside the mandate, executed at once), then for 900 € (above it). The agent
   offers a sentence to complete, "Kaufe für … € das Produkt … bei Blau Invest": amount and
   product are yours to fill in, for example BlauGlobal. An index fund is outside this mandate
   and needs your approval as well.
5. **Wallet:** the provider's approval request appears; approve it. In the chat, ask for the
   status.
6. Choose the customer Bernd at the top right, give a mandate and open a depot at Blau Invest:
   the case goes into review.
7. **Backoffice:** decide the case. **Audit-Protokoll:** read what happened.
8. **Wallet:** revoke the mandate. The next request of the agent is refused by the provider.
9. **Kundenagent:** start a new chat and ask "Vergleiche alle gemanagten Fonds von Rot Invest".
   The funds appear in a table with their descriptions, risk indicators and costs, without a
   chart, and the agent says why. The earlier chat stays in the list on the left and can be
   continued.
10. **Personen:** add a person of your own. What you enter decides the path: a minor or a US
    tax resident is rejected, a politically exposed person goes to the back office, missing
    experience leads to a warning.

### On the command line

`make demo` runs the same chain as a script for the customer Anna, including the manipulation
attempts (a skipped step, a revoked mandate). Other customers take other paths:

```sh
make demo customer=anna provider=rot   # at Rot Invest instead of the agent's proposal
make demo customer=bernd               # review by the back office
make demo customer=clara               # appropriateness warning
make demo customer=dana                # rejected
```

### Addresses

| Address | Content |
| --- | --- |
| http://localhost:8080 | User interface |
| http://localhost:8001/docs | REST interface of the gateway of Blau Invest: wallet callbacks, back office, audit (Rot Invest: 8002, Grau Broker: 8003) |
| http://localhost:8100/docs | The mocks: wallet, trust register, directory, screening, depot system |
| http://localhost:8200/docs | The customer agent's web service |

Agents reach a gateway through two MCP endpoints: `/public/mcp` without authority, and
`/transactions/mcp`, where every request carries the mandate and a fresh agent proof in HTTP
headers.

## Running the tests

Requires the tool versions in `.tool-versions` (Python, uv, Node.js, pnpm).

```sh
make init       # install dependencies
make check      # formatting, lint rules and types, Python and user interface
make test       # tests that need no database
make test-all   # all tests, including migrations and storage against PostgreSQL
```

The language model is checked against the running prototype with a set of free questions:

```sh
make up && make agent-check
```

## Language

Documentation and code are in English. Everything a person reads inside the prototype (user
interface, agent dialogue, provider content) is in German.
