# Decision log

Short form. Each entry links to the document with the full reasoning.

Status: **decided** = binding for concept, prototype and plan · **recommended** = options laid out with a recommended default; the decision belongs to the client

Every entry has the same form: the question, the options considered, the criteria, the chosen
option, and what was rejected together with what could overturn the choice. The core documents
give the context: [target concept](02-target-concept.md), [target architecture](06-target-architecture.md).

## D-01 Client archetype — decided

- **Question:** Which real company type does the fictional client represent?
- **Options:** Union Investment / Deka style fund company with bank network · asset manager without own depots · neo-broker
- **Criteria:** fit to the task text, public documentation, relevance of the channel conflict
- **Chosen:** Union Investment and Deka as references; two fictional fund companies (Blau Invest, Rot Invest) with own depot-keeping entity, own funds plus index products of several issuers, partner banks; Grau Broker as third provider with index products only
- **Rejected / can overturn:** neo-broker (no channel conflict, no bank network). Overturned if the client has no own direct channel (A-01)
- **Details:** [01](deep-dives/01-client-archetype.md)

## D-02 Advice boundary — decided

- **Question:** Where does investment advice happen, and who decides?
- **Options:** no advice · advice on the customer side · advice on the provider side
- **Criteria:** regulation (licence, suitability duties), liability, channel conflict
- **Chosen:** agent channel is non-advised; advice on the customer side is accepted but not relied upon; advice on the provider side by hand-off to an advisor; the customer decides. The demo agent may propose on the basis of provider data and acts only after explicit agreement; the legal exposure of such an agent is documented, not solved
- **Rejected / can overturn:** advice tool in the agent channel (full suitability duties, liability). Overturned if digital advice becomes a business goal
- **Details:** [02](deep-dives/02-advice-boundary.md)

## D-03 Agent interface — decided

- **Question:** Through which protocol do agents reach the provider?
- **Options:** MCP · A2A · ACP · AP2 · UCP · browser agents · REST only
- **Criteria:** deprecation risk, adoption in regulated finance, operating cost
- **Chosen:** protocol-neutral core with thin adapters; MCP as first adapter, because it is the only protocol in real use in regulated finance and, being stateless since 2026, cheap to operate
- **Rejected / can overturn:** commitment to a single commerce protocol (retail checkout semantics, unstable). Overturned if large assistants stop consuming third-party MCP servers
- **Details:** [03](deep-dives/03-agent-interfaces.md)

## D-04 Autonomy level — decided

- **Question:** How much may the agent do without the customer?
- **Options:** L0 inform · L1 prepare · L2 mandate · L3 full delegation
- **Criteria:** regulation, proof of the customer's will, liability, customer benefit
- **Chosen:** target for 2030 is L2: a mandate with explicit limits, including depot opening. Prototype implements L0 and L2, with L1 as step-up path outside the mandate; one mechanism for both (mandate = confirmation with wider scope)
- **Rejected / can overturn:** L3, unlimited delegation (no cap on damage, no proof of what the customer wanted). Overturned if mandates for software agents gain no legal recognition by 2030; then L1 with bundled confirmation is the target
- **Details:** [04](deep-dives/04-autonomy-levels.md)

## D-05 Detection of human intervention — decided

- **Question:** Who decides that a human must step in, and which human?
- **Options:** judgement of an LLM · deterministic rules · hybrid
- **Criteria:** reproducibility, auditability, resistance to manipulation
- **Chosen:** deterministic policy engine on the provider side with five outcomes; three human roles (customer, back office, advisor)
- **Rejected / can overturn:** LLM judgement (not reproducible, manipulable). Hybrid only for hints to the back office, never for decisions. Overturned only if supervisors accept decisions of a model as evidence, which is not in sight
- **Details:** [05](deep-dives/05-human-intervention.md)

## D-06 Identity and authorisation — decided

- **Question:** How are identification and the customer's will established with an agent in between?
- **Options (identity):** EUDI Wallet · eID · VideoIdent · agent-held credentials
- **Options (delegation, towards 2030):** D1 confirmation per act · D2 bundled confirmation · D3 mandate · D4 delegation at the provider · D5 licensed operator as representative · D6 reusable identification
- **Criteria:** legal acceptance from 2027, proof of the customer's will, fraud resistance, customer effort, availability
- **Chosen:** EUDI Wallet as base (mock in the prototype) for identity data, customer-signed profile and mandate; every binding act needs a signed artefact (mandate or confirmation); demo uses D3 with a budget as base and confirmation per act as step-up; appropriateness check always runs
- **Rejected / can overturn:** agent-held credentials (no proof of will); D5 and D6 depend on third parties. Overturned if the wallet roll-out fails or supervisors reject identification without a live interaction
- **Details:** [06](deep-dives/06-identity-and-authorization.md)

## D-07 Brand presence and LLM on the provider side — decided

- **Question:** How is the provider present without a website visit, and does it need an own LLM?
- **Options:** curated machine-readable content and tools · own LLM-based brand agent
- **Criteria:** risk of wrong statements and accidental advice, attack surface, cost
- **Chosen:** curated, signed content and data tools; a stateless portfolio simulation for three simple cases returns JSON with provider name, colour and notices, and the agent renders it; no LLM on the provider side
- **Rejected / can overturn:** brand agent (hallucination and injection risk); provider-rendered widgets (depend on each assistant, attack surface). Overturned if agents prefer conversational partners over data sources
- **Details:** [03](deep-dives/03-agent-interfaces.md)

## D-08 Prototype scope — decided

- **Question:** What is built, what is mocked?
- **Options:** provider gateway only · gateway plus own customer agent and mocks · scripted simulation
- **Criteria:** shows both sides, explainable, effort
- **Chosen:** gateway (real) plus small customer agent plus scripted mocks; weight on the provider side, because the provider is the client and its checks are the subject
- **Rejected / can overturn:** gateway only (the client-side safeguards stay invisible); scripted simulation (proves nothing about the checks). Overturned if a wallet test environment with mandates becomes available; then the wallet mock is replaced first
- **Details:** [10](deep-dives/10-prototype-scope.md)

## D-09 Scenario — decided

- **Question:** Which end-to-end scenario is implemented?
- **Options:** savings plan only · compare and open and buy · depot for a child · depot transfer
- **Criteria:** covers discovery, onboarding, order, escalation, manipulation
- **Chosen:** a customer interested in managed funds: the agent finds and verifies the providers, leaves out the broker, compares the two fund companies (costs of opening and keeping, buying and selling, ongoing costs, outcome over time where a simulation is offered) and proposes one of them; the customer issues a mandate, the agent opens the depot and buys a fund the customer names; escalation; manipulation
- **Rejected / can overturn:** savings plan only (no onboarding); depot for a child (two guardians, too complex for the time); depot transfer (a third party in the process). Overturned if the client's priority is existing customers; then the scenario starts at the order
- **Details:** [10](deep-dives/10-prototype-scope.md)

## D-10 Stack and persistence — decided

- **Question:** Which stack, and which persistence on the provider side?
- **Options (persistence):** PostgreSQL · event sourcing · document database
- **Options (workflow):** state machine in own code · Temporal · Camunda 8 · Azure Durable Functions
- **Options (rules):** rules as code · Open Policy Agent · Cedar · decision tables (DMN)
- **Criteria:** scalability in a real system, auditability, effort in the prototype
- **Chosen:** Python, FastAPI, PydanticAI, React, Docker Compose; PostgreSQL with state table and append-only audit table, schema versioned with Alembic (one table per migration). Workflow: an explicit state machine with its state in the database, as in the prototype, for depot opening and orders; Temporal (code-first, open source, fits the Python stack) behind the same interface with the first process that needs timers, retries or third parties over days, such as a savings plan or a depot transfer. Rules: code in stage 1, Open Policy Agent once other channels use them. Python stays in production on both planes: nothing needs a fast answer, and the volume is small
- **Rejected / can overturn:** SQLite (not a production path), document database (scale not needed), Camunda 8 (commercial licence, second modelling language), Durable Functions (Azure only), Cedar (made for access control, not for findings with a legal basis). Overturned if the client already runs a workflow engine, if compliance requires processes modelled in BPMN or rules as decision tables it edits itself, or if the client's platform standard allows only the JVM in regulated production; then the transaction plane is rewritten in that language
- **Details:** [target architecture](06-target-architecture.md), [08](deep-dives/08-provider-architecture.md), [10](deep-dives/10-prototype-scope.md)

## D-11 Demo mode — decided

- **Question:** Live LLM or scripted run in the demo?
- **Options:** live · scripted · recording
- **Criteria:** reliability, credibility
- **Chosen:** all three exist and show the same process: the user interface with a language model, the same interface without one (requests by suggested sentences), and a scripted run on the command line. The provider side is identical in all of them, so a failure of the model costs nothing
- **Rejected / can overturn:** a recording only (shows no reaction to a question from the audience). Nothing overturns it: the modes are fallbacks of each other
- **Details:** [10](deep-dives/10-prototype-scope.md)

## D-12 Languages — decided

- **Question:** Which language for which artefact?
- **Options:** everything in German · everything in English · split by reader
- **Criteria:** who reads it; terms of German law that have no exact English word
- **Chosen:** split by reader: repository, code and tool schemas in English; everything a person reads in the system in German (UI, agent dialogue, provider content); slides in German. German legal terms are kept where they are unambiguous
- **Rejected / can overturn:** everything in German (tool schemas and code are read by agents and engineers of any vendor). Overturned if the client's engineering standard is German throughout

## D-13 References for the Ist-Analyse — decided

- **Question:** Which providers describe today's process?
- **Options:** one fund company in depth · the two large fund companies with bank networks · a broad market survey
- **Criteria:** fit to the client, public documentation, effort
- **Chosen:** Union Investment and Deka as references, because both match the client described in the task; a direct bank and two neo-brokers with well documented processes as benchmark for friction
- **Rejected / can overturn:** a market survey (breadth without depth; the steps are the same everywhere). Overturned if the client is neither of the two types; then its own process is the reference

## D-14 Provider trust — decided

- **Question:** How do agent and customer verify the provider?
- **Options:** domain only · signed profile · register lookup · qualified certificate or seal · wallet relying-party registration
- **Criteria:** closes the chain endpoint → domain → legal entity → licence, usable today, visible to the customer
- **Chosen:** today layered verification; for 2030 the assumption that the relying-party register of the wallet ecosystem also anchors agent endpoints; the prototype implements this assumed state
- **Rejected / can overturn:** single mechanism today (none closes the chain). Overturned if verifiable LEI, a supervisory registry or vendor directories become the standard first
- **Details:** [07](deep-dives/07-provider-trust.md)

## D-15 Architecture and deployment — decided

- **Question:** How is the provider side structured, how much does the agent channel share with the channels that exist, and where does it run?
- **Options:** A agent facade on the existing onboarding · B own agent stack with a public and a transaction plane · C the same planes on decision services shared by all channels · D one onboarding core for all channels
- **Criteria:** time until each of the two journeys is live, same rules in every channel, fit for mandates and proof, exposure of existing systems, effort and risk, dependence on a landscape that is not known
- **Chosen:** B as stage 1, C as the target for 2030. A public plane without personal data serves finding and verifying; a transaction plane serves opening and buying. Rules, mandates, evidence and identification are separate modules from the start and become services for all channels when a second channel needs them. Compliance owns the rule set. The wallet is a third-party service on the customer's side. Anti-corruption layer to existing systems; the platform is decided in D-19
- **Rejected / can overturn:** A (puts mandates into a process built for a person in a browser, and presumes an own onboarding that may not exist); D (the agent channel would wait for the replacement of what exists). Overturned if the client already runs a channel-neutral onboarding platform, or if no second channel ever needs the shared decisions; then stage 1 remains
- **Details:** [target architecture](06-target-architecture.md), [08](deep-dives/08-provider-architecture.md)

## D-16 Partner banks and agent fees — recommended

- **Question:** How are partner banks treated, and is the agent provider paid?
- **Options (banks):** cheaper direct channel · assignment with the same price · shared platform · separate brand
- **Options (agent):** no payment · fee per lead · commission · customer pays
- **Criteria:** channel conflict, inducement rules, trust in the agent, dependency on gatekeepers
- **Chosen:** these are strategic decisions of the client; this work recommends a default for each and builds on it. Partner banks: assignment to a partner bank at the same price, because it continues a mechanism that exists today, sharpens no conflict, and needs only that every customer can be assigned to a bank (A-09). Agent providers: no payment, because a payment would weaken the premise that the agent works for the customer and may count as an inducement to an unlicensed party. The technical design stays neutral: a case carries a partner bank reference, there is no payment flow to agent providers
- **Rejected / can overturn:** a cheaper direct channel (open conflict with the network that carries distribution); a separate brand (hides the conflict); a shared platform of the network is not rejected but slower, and the architecture allows it later. Overturned if customers cannot be assigned to a partner bank, if the commission cannot be justified by a service of the bank in a channel without advice, or if agent platforms make paid listing the only way to be found
- **Details:** [09](deep-dives/09-business-model.md)

## D-17 Proposal of the demo agent — decided

- **Question:** Between comparable providers, which one does the customer's agent propose?
- **Options:** none, the customer chooses unaided · highest past result · lowest costs · the provider whose figures can be checked
- **Criteria:** advice boundary, reproducibility, interest of the customer, what the demo tells a provider
- **Chosen:** the simulation is an optional public tool. The agent proposes a provider only if it is the only one of several that offers it, and says why; otherwise it states the facts and asks. In the prototype Rot Invest publishes its conditions without a simulation, so a question about managed funds ends with a proposal of Blau Invest
- **Rejected / can overturn:** highest past result (past performance is no forecast; closest to advice); lowest costs (defined for a product, not for a provider with several funds). Overturned if the proposal is read as a judgement on funds instead of on evidence: Rot Invest has the lower purchase costs and is still not proposed. Also overturned if charts across all three providers matter more for the demo than this message
- **Details:** [03](deep-dives/03-agent-interfaces.md), [10](deep-dives/10-prototype-scope.md)

## D-18 Build, buy or reuse — decided

- **Question:** Which components are built, which are bought, which are reused from the client?
- **Options:** per component: build · adopt open source · buy a product or service · reuse what the client runs
- **Criteria:** does the law want it certified, does every company need it alike, does the client have it, does it encode the provider's own process, can it be replaced
- **Chosen:** build the offer service, the agent channel, processes, rule set, mandates and consent, evidence and the integration layer. Buy edge, managed database, security module, wallet verifier, qualified seals, signatures and time stamps. Reuse product data, depot system, screening, identification provider, case management and staff identity. Adopt Temporal and Open Policy Agent when their conditions occur. Wallet and trust register are not the provider's to build
- **Rejected / can overturn:** building a wallet verifier or trust services (certification is not the provider's business); buying an onboarding suite (none models mandates of agents). Overturned per component if the client holds a contract for an equivalent product, or if a product for agent mandates appears
- **Details:** [target architecture](06-target-architecture.md)

## D-19 Platform — decided

- **Question:** Where does the provider side run?
- **Options:** Azure in a German region · AWS including its European Sovereign Cloud · a European provider · the data centre of the group or of the bank network's IT provider
- **Criteria:** managed services the design needs, supervisory rules on outsourcing with exit plan and concentration, who can be compelled to hand over data, what the client already runs
- **Chosen:** the client's existing platform for regulated workloads decides; where none exists, Azure in a German region with keys under the client's control. Only the transaction plane holds personal data. Everything above the platform is portable; edge, security module and immutable storage sit behind interfaces
- **Rejected / can overturn:** a European provider as default (managed services have to be checked one by one); a hosted workflow service (it would see process content). Overturned if the supervisor or the client's policy excludes providers from the United States
- **Details:** [target architecture](06-target-architecture.md)

## D-20 Keys and formats of signed artefacts — decided

- **Question:** Which keys and formats carry the signed artefacts in production?
- **Options:** own JWT format with Ed25519 as in the prototype · the formats of the wallet ecosystem (SD-JWT VC, OpenID4VP) · a mandate standard such as mandate credentials
- **Criteria:** support in security modules, acceptance as evidence, stability of the standard, effort of a later change
- **Chosen:** keys in a security module with an algorithm it supports; public content under a qualified seal; identity data in the formats of the wallet ecosystem inside a bought verifier; mandate and confirmation in an own format behind an interface until a standard exists; every request signed by the agent
- **Rejected / can overturn:** Ed25519 keys outside a module (cannot be protected the same way); committing to a mandate format today (none is stable). Overturned as soon as wallets issue mandates in a standard format
- **Details:** [target architecture](06-target-architecture.md)
