# 03 — Agent interfaces, machine-readable presence and load

Status: accepted · Related decisions: D-03, D-07

Facts on protocols are as of 2026-12-01. Items marked (S) come from secondary sources and must be
re-checked before they are quoted in the presentation.

## Question

Through which interface do customer agents reach the Fondsgesellschaft, how do we stay robust
when protocols change, and how is brand presence achieved without a website visit?

## Options

| Option | What it is | State in late 2026 | Fit for regulated onboarding | Deprecation risk |
| --- | --- | --- | --- | --- |
| **MCP** | Tools and resources for AI assistants over HTTP | Under the Linux Foundation (Agentic AI Foundation); spec `2026-07-28` is stateless and defines a 12-month deprecation window | Only protocol with real use in regulated finance | Low for the protocol, medium for single features |
| **A2A** | Agent-to-agent tasks, signed Agent Cards | v1.0 since March 2026, same foundation | Useful if the provider runs an own agent | Low to medium |
| **ACP** (OpenAI, Stripe) | Merchant checkout from an assistant | Beta; Instant Checkout deprioritised in 2026 (S) | Retail checkout semantics, no onboarding | High |
| **AP2** | Customer mandates as signed credentials | Pre-release, moved to FIDO Alliance, terminology still changing | Mandate idea is relevant, format not stable | Medium |
| **UCP** | Commerce profile and checkout with several bindings | Dated releases, broad vendor council (S) | Retail checkout semantics | Medium |
| **Card scheme protocols** (Visa, Mastercard) | Agent recognition at card checkout | Live in pilots (S) | Card payments only | Not relevant |
| **Web Bot Auth** | Signed HTTP requests of bots | IETF draft, not yet an RFC | Building block to recognise agents | Low to medium |
| **NLWeb, llms.txt** | Hints and query endpoints for content | Low or unproven consumption (S) | Content only | Harmless, low value |
| **Browser agents** | Agent operates the website | Vendors warn against use on financial sites | Unreliable, unsafe | — |
| **REST / OpenAPI with OAuth** | Own contract | Ubiquitous | Everything else maps onto it | Lowest |

Reference point: Scalable Capital opened its platform to agents via MCP in August 2026, with
permission levels and order approval in its own app, but without onboarding. Agent-driven depot
opening including KYC is still open ground.

## Decision

1. **A protocol-neutral core** exposes capabilities as plain typed commands and queries.
2. **Thin adapters** translate protocols. The prototype implements MCP. REST comes for free with
   FastAPI. A2A, UCP or a mandate format can be added without touching the core.
3. **MCP first**, because it is the only protocol with adoption in regulated finance and is now
   stateless, which makes it cheap to operate.

What would overturn this: assistants of the large vendors stop consuming third-party MCP servers,
or a regulator or the EUDI ecosystem prescribes a specific interface for agent transactions.

## Capabilities of the core

| Group | Capability | Personal data |
| --- | --- | --- |
| Discover | Provider profile with proofs of identity | no |
| Discover | Provider portrait: a summary to quote, key figures | no |
| Discover | Depot models, fees, conditions | no |
| Discover | Products with description and risk indicator, documents (Basisinformationsblatt, Verkaufsprospekt), cost data | no |
| Discover | Performance time series, portfolio simulation | no |
| Onboard | Start case, report status, list next required steps | yes |
| Onboard | Submit prefilled data | yes |
| Onboard | Request customer step-up (identification, declarations, signature) | handle only |
| Order | Prepare order, get cost disclosure, request confirmation, get status | yes |
| Service | Request advisor hand-off | minimal |

Every transactional answer contains the list of allowed next actions. An agent does not have to
guess the process, and a call outside that list is rejected.

## Brand presence without a website visit

The agent, not the customer, reads our content. Presence therefore means: correct, complete and
attributable data in the agent's answer.

- **Curated, machine-readable content** instead of an own LLM on the provider side. No
  hallucinated product claims, no accidental advice, no prompt-injection surface.
- **Signed and versioned.** Each content item carries source, validity date and the mandatory
  risk notices as structured fields, so an agent can quote them and a customer can verify them.
- **Useful tools, not only text:** performance over time and a portfolio simulation make the
  provider the preferred data source of the agent.
- **Regulatory frame:** this content is marketing communication. Performance figures and
  simulations follow fixed presentation rules (periods, cost effect, warnings). The exact rule
  set is to be confirmed with compliance; the data model reserves fields for it.

### First for the person, then for the comparison

A provider's public content has two parts, in this order:

| Part | Content | Written for |
| --- | --- | --- |
| Portrait | Two or three sentences in the provider's own words, and key figures: founding year, customers, assets, client groups, partner banks | The customer. The agent quotes it as the provider's statement |
| Facts | Depot models and fees, products with description, risk indicator, costs and fund size, price history | The agent. It compares them across providers |

The portrait is what a visit to the website used to deliver: who is this company? It is signed
like every other content, so an agent can show it under the provider's name without having
rephrased anything. The facts stay free of marketing language, because the agent has to compare
them. That includes the description of a product: it says what the product invests in and
recommends nothing. Together with the risk indicator of the Basisinformationsblatt and the
costs it is what a customer can choose by, also where no simulation exists.

A comparison shows only what the customer asked about. A question about managed funds leaves
out providers without such funds and shows no index products; a question about index funds does
the opposite; a question about one provider shows the conditions of that provider only. The
agent decides this from the product data, the provider cannot influence it.

A comparison is a choice of providers and of products at each of them, so every combination
is possible with the same public tools:

| Question | Lines in the chart | What tells the lines apart |
| --- | --- | --- |
| One product in several depots | One per provider | The providers' colours. The product is the same, so the difference is the providers' costs |
| Several products in one depot, for example one index from several issuers | One per product | One colour per product |
| Different products in different depots, one each | One per provider | The providers' colours, each line named with its product |
| Several products in several depots | One per product and depot | One colour per product; the line style tells the depots apart, so the same product keeps its colour everywhere |

Colour always encodes what differs between the lines. A chart holds at most eight lines. A
broader question, such as a comparison of everything, lists all products in the table and
draws one line per provider: an index product that all of them offer, and one managed equity
fund each.

### What a provider gains by offering more

The public tools are an offer, not an obligation. A provider decides which of them it serves,
and its list of tools tells an agent what it can rely on. In the prototype Rot Invest
publishes portrait, depot models and products, but no simulation.

The reference agent draws a consequence from that:

| Situation | What the agent does |
| --- | --- |
| A provider offers no simulation | Shows its conditions and its products with their descriptions in the table, draws no line for it and says so |
| Exactly one of several providers offers it | Proposes that provider and gives the reason; the customer decides |
| Several or none offer it | States the facts and asks; for one product in several depots it names the cheapest among those it can check |

The rule ranks evidence, not products. The agent does not say which fund is better, and it
does not treat past performance as a forecast. It says where a provider signs figures on what
payments would have become after its costs, and where only conditions are stated.

For a fund company this is the argument for building the tool: among comparable offers an
agent proposes what it can check. The rule lives in the customer's agent; a provider can
neither enforce it nor rely on it.

## Portfolio simulation

An agent describes a simple virtual portfolio and asks each provider what it would have been
worth there. Comparing the answers shows the real difference between providers: the same
positions, different costs.

The provider returns data, not pictures. The result is a JSON object; the agent renders charts
and comparison tables in its own interface.

### Supported cases

Kept deliberately small:

| Case | Input | Typical question |
| --- | --- | --- |
| Savings plan (Sparplan) | Product, monthly rate, years | "What would 100 € per month in an MSCI World product have become at each provider?" |
| One-off investment (Einmalanlage) | Product, amount, years | "What would 5,000 € in the managed equity fund of Blau Invest have become?" |
| Simple portfolio | Several positions of the two kinds above | "The same mix at each provider: where do the costs differ?" |

### Result object

| Part | Content | Use on the agent side |
| --- | --- | --- |
| Series | Per month: contributions, value | Line chart |
| Costs | Totals split by type: depot fee, front load, order fees, product costs | Cost comparison table |
| Summary | Sum of contributions, end value, result after costs in euro and percent | Headline figures |
| Provider | Name, colour, link to the product documents | Attribution of the curve and the figures |
| Notices | Mandatory warnings and method in German | Shown with the chart |
| Signature | Signature over the result | Proof that the figures come from the provider |

This is where brand presence happens without a website visit: the agent shows the provider's
figures under the provider's name and colour, with its notices, and can prove their origin.

Alternative not chosen: the provider delivers a rendered widget that the agent embeds. That gives
the provider more control over the appearance, but depends on what each assistant supports and
adds an attack surface on the customer's side. Data is portable across all agents.

### Design

| Aspect | Design |
| --- | --- |
| Input | List of positions (product, one-off amount or monthly rate), period |
| Output | The result object above |
| Scope | Only products the provider offers; unknown positions are reported, not replaced |
| Method | Historical: actual past prices, all costs of this provider applied. No forecasts |
| State | None. The portfolio is the input of one call; nothing is stored, no personal data |

Why this shape:

| Concern | Answer |
| --- | --- |
| **Comparability.** Every provider computes for itself | Same input and output schema, method and assumptions stated in the response. An agent compares the same product at every provider that offers it; with different products, the performance of the products and the costs of the providers would be mixed up |
| **Trust.** A provider could flatter its figures | Responses are signed with the key from the trust register, so the provider is accountable for them |
| **Advice boundary.** | The agent names the positions. The tool never proposes or optimises a portfolio, see [02](02-advice-boundary.md) |
| **Regulation.** | Past performance with costs and warning is permitted marketing content; simulated future performance has stricter rules and is left out |
| **Load.** | A pure function with bounded input (number of positions, period, monthly steps) over cached price series; results cacheable by input hash |

A common schema across providers does not exist today. Either an industry body defines it, or
agents normalise the answers themselves. The prototype uses one schema for the providers that
offer the simulation and names this as an assumption.

## Agent identification

The provider authenticates the **customer** and only recognises the **agent**.

- Authority never comes from the agent's identity. It comes from customer step-ups and mandates.
- Agent identity (signed requests, OAuth client identity bound to a domain) is used for rate
  limits, abuse handling and audit.
- No standard today attests which model or software is calling. The design does not depend on it.

## Load assessment

MCP itself adds little load. Since the 2026 revision a tool call is an independent HTTP request
without session state, so the adapter scales like any stateless API behind a load balancer.

The load comes from agent behaviour:

| Effect | Consequence | Measure |
| --- | --- | --- |
| Many more calls per task than a human | Higher request volume on the public surface | Cache hints of the protocol, CDN |
| Bursts, agents comparing many providers | Peaks unrelated to real demand | Rate limits per agent identity at the gateway |
| Simulations are computed, not read | CPU per request | Bounded parameters, results cached by parameter hash, precomputed time series |
| Polling for case status | Useless requests on the transactional surface | Status with retry hints, later notifications |

A historical portfolio simulation is small arithmetic over cached price series, so it is cheap
when parameters are bounded. Stochastic forecasts would be heavier and are not planned.

The transactional surface is bounded by the number of real customers and is not a scaling
problem; there, consistency matters more than throughput.

## Prototype

- MCP adapter over Streamable HTTP on top of the core.
- Public tools: provider profile, portrait, depot models and fees, products, portfolio simulation.
  The simulation is switched off for one provider in its seed file.
- Transactional tools: case and order operations.
- No rate limiting or CDN; the split into public and transactional surface is visible in the code.

## Sources

- MCP specification 2026-07-28, changelog, authorization, elicitation: https://modelcontextprotocol.io/specification/2026-07-28/changelog
- A2A in the Agentic AI Foundation: https://aaif.io/blog/a2a-joins-aaif
- ACP: https://docs.stripe.com/agentic-commerce/protocols/acp
- AP2 at the FIDO Alliance: https://fidoalliance.org/building-the-trust-layer-for-agentic-payments-with-ap2-and-verifiable-intent/
- UCP: https://ucp.dev/specification/overview/
- Web Bot Auth: https://datatracker.ietf.org/doc/draft-ietf-webbotauth-httpsig-protocol/
- Scalable Capital, Agentic Investing: https://es.scalable.capital/en/agentic-investing
- Stateless MCP at scale: https://blog.cloudflare.com/mcp-v2/
- Agent traffic volumes: https://www.akamai.com/blog/security/how-skyfire-akamai-enabled-25-million-agentic-transactions
