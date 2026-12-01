# Decision log

Short form. Each entry links to the document with the full reasoning.

Status: **decided** = confirmed · **proposed** = recommendation, awaiting confirmation · **open** = not yet settled

## D-01 Client archetype — decided

- **Question:** Which real company type does the fictional client represent?
- **Options:** Union Investment / Deka style fund company with bank network · asset manager without own depots · neo-broker
- **Criteria:** fit to the task text, public documentation, relevance of the channel conflict
- **Chosen:** Union Investment and Deka as references; two fictional fund companies (Blau Invest, Rot Invest) with own depot-keeping entity, own funds plus index products of several issuers, partner banks; Grau Broker as third provider with index products only
- **Rejected / can overturn:** neo-broker (no channel conflict, no bank network). Overturned if the client has no own direct channel (A-01)
- **Details:** [01](design/01-client-archetype.md)

## D-02 Advice boundary — decided

- **Question:** Where does investment advice happen, and who decides?
- **Options:** no advice · advice on the customer side · advice on the provider side
- **Criteria:** regulation (licence, suitability duties), liability, channel conflict
- **Chosen:** agent channel is non-advised; advice on the customer side is accepted but not relied upon; advice on the provider side by hand-off to an advisor; the customer decides. The demo agent may propose on the basis of provider data and acts only after explicit agreement; the legal exposure of such an agent is documented, not solved
- **Rejected / can overturn:** advice tool in the agent channel (full suitability duties, liability). Overturned if digital advice becomes a business goal
- **Details:** [02](design/02-advice-boundary.md)

## D-03 Agent interface — decided

- **Question:** Through which protocol do agents reach the provider?
- **Options:** MCP · A2A · ACP · AP2 · UCP · browser agents · REST only
- **Criteria:** deprecation risk, adoption in regulated finance, operating cost
- **Chosen:** protocol-neutral core with thin adapters; MCP as first adapter
- **Rejected / can overturn:** commitment to a single commerce protocol (retail checkout semantics, unstable). Overturned if large assistants stop consuming third-party MCP servers
- **Details:** [03](design/03-agent-interfaces.md)

## D-04 Autonomy level — decided

- **Question:** How much may the agent do without the customer?
- **Options:** L0 inform · L1 prepare · L2 mandate · L3 full delegation
- **Criteria:** regulation, proof of the customer's will, liability, customer benefit
- **Chosen:** target for 2030 is L2: a mandate with explicit limits, including depot opening. Prototype implements L0 and L2, with L1 as step-up path outside the mandate; one mechanism for both (mandate = confirmation with wider scope)
- **Rejected / can overturn:** L3, unlimited delegation (no cap on damage, no proof of what the customer wanted). Overturned if mandates for software agents gain no legal recognition by 2030; then L1 with bundled confirmation is the target
- **Details:** [04](design/04-autonomy-levels.md)

## D-05 Detection of human intervention — decided

- **Question:** Who decides that a human must step in, and which human?
- **Options:** judgement of an LLM · deterministic rules · hybrid
- **Criteria:** reproducibility, auditability, resistance to manipulation
- **Chosen:** deterministic policy engine on the provider side with five outcomes; three human roles (customer, back office, advisor)
- **Rejected / can overturn:** LLM judgement (not reproducible, manipulable). Hybrid only for hints to the back office, never for decisions
- **Details:** [05](design/05-human-intervention.md)

## D-06 Identity and authorisation — decided

- **Question:** How are identification and the customer's will established with an agent in between?
- **Options (identity):** EUDI Wallet · eID · VideoIdent · agent-held credentials
- **Options (delegation, towards 2030):** D1 confirmation per act · D2 bundled confirmation · D3 mandate · D4 delegation at the provider · D5 licensed operator as representative · D6 reusable identification
- **Criteria:** legal acceptance from 2027, proof of the customer's will, fraud resistance, customer effort, availability
- **Chosen:** EUDI Wallet as base (mock in the prototype) for identity data, customer-signed profile and mandate; every binding act needs a signed artefact (mandate or confirmation); demo uses D3 with a budget as base and confirmation per act as step-up; appropriateness check always runs
- **Rejected / can overturn:** agent-held credentials (no proof of will); D5 and D6 depend on third parties. Overturned if the wallet roll-out fails or supervisors reject identification without a live interaction
- **Details:** [06](design/06-identity-and-authorization.md)

## D-07 Brand presence and LLM on the provider side — decided

- **Question:** How is the provider present without a website visit, and does it need an own LLM?
- **Options:** curated machine-readable content and tools · own LLM-based brand agent
- **Criteria:** risk of wrong statements and accidental advice, attack surface, cost
- **Chosen:** curated, signed content and data tools; a stateless portfolio simulation for three simple cases returns JSON with provider name, colour and notices, and the agent renders it; no LLM on the provider side
- **Rejected / can overturn:** brand agent (hallucination and injection risk); provider-rendered widgets (depend on each assistant, attack surface). Overturned if agents prefer conversational partners over data sources
- **Details:** [03](design/03-agent-interfaces.md)

## D-08 Prototype scope — decided

- **Question:** What is built, what is mocked?
- **Options:** provider gateway only · gateway plus own customer agent and mocks · scripted simulation
- **Criteria:** shows both sides, explainable, effort
- **Chosen:** gateway (real) plus small customer agent plus scripted mocks; weight on the provider side
- **Rejected / can overturn:** gateway only (the client-side safeguards stay invisible)
- **Details:** [10](design/10-prototype-scope.md)

## D-09 Scenario — decided

- **Question:** Which end-to-end scenario is implemented?
- **Options:** savings plan only · compare and open and buy · depot for a child · depot transfer
- **Criteria:** covers discovery, onboarding, order, escalation, manipulation
- **Chosen:** a customer interested in managed funds: the agent finds and verifies the providers, leaves out the broker, compares the two fund companies (costs of opening and keeping, buying and selling, ongoing costs, outcome over time where a simulation is offered) and proposes one of them; the customer issues a mandate, the agent opens the depot and buys a fund the customer names; escalation; manipulation
- **Rejected / can overturn:** depot for a child (two guardians, too complex for the time)
- **Details:** [10](design/10-prototype-scope.md)

## D-10 Stack and persistence — decided

- **Question:** Which stack, and which persistence on the provider side?
- **Options (persistence):** PostgreSQL · event sourcing · document database
- **Options (workflow):** state machine in own code · Temporal · Camunda 8 · Azure Durable Functions
- **Criteria:** scalability in a real system, auditability, effort in the prototype
- **Chosen:** Python, FastAPI, PydanticAI, React, Docker Compose; PostgreSQL with state table and append-only audit table, schema versioned with Alembic (one table per migration). Workflow: Temporal in the target architecture (code-first, open source, fits the Python stack); the prototype keeps an explicit state machine behind the same interface
- **Rejected / can overturn:** SQLite (not a production path), document database (scale not needed), Camunda 8 (commercial licence, second modelling language), Durable Functions (Azure only). Overturned if the client already runs a workflow engine or if compliance requires processes modelled in BPMN
- **Details:** [08](design/08-provider-architecture.md), [10](design/10-prototype-scope.md)

## D-11 Demo mode — decided

- **Question:** Live LLM or scripted run in the demo?
- **Options:** live · scripted · recording
- **Criteria:** reliability, credibility
- **Chosen:** all three exist and show the same process: the user interface with a language model, the same interface without one (requests by suggested sentences), and a scripted run on the command line. The provider side is identical in all of them
- **Details:** [10](design/10-prototype-scope.md)

## D-12 Languages — decided

- **Question:** Which language for which artefact?
- **Chosen:** repository, code and tool schemas in English; everything a person reads in the system in German (UI, agent dialogue, provider content); slides in German; main decisions translated into the slide appendix

## D-13 References for the Ist-Analyse — decided

- **Question:** Which providers describe today's process?
- **Chosen:** Union Investment and Deka as targets; direct banks and neo-brokers with well documented processes as friction benchmark

## D-14 Provider trust — decided

- **Question:** How do agent and customer verify the provider?
- **Options:** domain only · signed profile · register lookup · qualified certificate or seal · wallet relying-party registration
- **Criteria:** closes the chain endpoint → domain → legal entity → licence, usable today, visible to the customer
- **Chosen:** today layered verification; for 2030 the assumption that the relying-party register of the wallet ecosystem also anchors agent endpoints; the prototype implements this assumed state
- **Rejected / can overturn:** single mechanism today (none closes the chain). Overturned if verifiable LEI, a supervisory registry or vendor directories become the standard first
- **Details:** [07](design/07-provider-trust.md)

## D-15 Architecture and deployment — decided

- **Question:** How is the provider side structured and where does it run?
- **Options:** separate agent system · agent channel on a shared onboarding core
- **Criteria:** consistency across channels, integration effort, operability
- **Chosen:** one onboarding core for all channels, anti-corruption layer to existing systems, two traffic classes, Azure as deployment target
- **Rejected / can overturn:** separate agent system (parallel process, double compliance effort)
- **Details:** [08](design/08-provider-architecture.md)

## D-16 Partner banks and agent fees — analysis only

- **Question:** How are partner banks treated, and is the agent provider paid?
- **Options (banks):** cheaper direct channel · assignment with the same price · shared platform · separate brand
- **Options (agent):** no payment · fee per lead · commission · customer pays
- **Criteria:** channel conflict, inducement rules, trust in the agent, dependency on gatekeepers
- **Chosen:** none. These are strategic decisions of the client; this work analyses options and consequences. The technical design stays neutral: a case carries a partner bank reference, there is no payment flow to agent providers
- **Details:** [09](design/09-business-model.md)

## D-17 Proposal of the demo agent — proposed

- **Question:** Between comparable providers, which one does the customer's agent propose?
- **Options:** none, the customer chooses unaided · highest past result · lowest costs · the provider whose figures can be checked
- **Criteria:** advice boundary, reproducibility, interest of the customer, what the demo tells a provider
- **Chosen:** the simulation is an optional public tool. The agent proposes a provider only if it is the only one of several that offers it, and says why; otherwise it states the facts and asks. In the prototype Rot Invest publishes its conditions without a simulation, so a question about managed funds ends with a proposal of Blau Invest
- **Rejected / can overturn:** highest past result (past performance is no forecast; closest to advice); lowest costs (defined for a product, not for a provider with several funds). Overturned if the proposal is read as a judgement on funds instead of on evidence: Rot Invest has the lower purchase costs and is still not proposed. Also overturned if charts across all three providers matter more for the demo than this message
- **Details:** [03](design/03-agent-interfaces.md), [10](design/10-prototype-scope.md)
