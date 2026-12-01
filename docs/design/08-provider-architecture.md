# 08 — Provider-side architecture (Fondsgesellschaft)

Status: accepted · Related decisions: D-03, D-05, D-10, D-15

## Question

What does the complete system on the side of the Fondsgesellschaft look like, how does it connect
to the existing landscape, and where does it run?

## Guiding principles

1. **One onboarding core, many channels.** The agent channel is a new entry into the same
   onboarding and order process that serves website, app and branch. No parallel shadow process.
2. **Protocol-agnostic core, thin adapters.** Agent protocols change faster than regulation.
   Nothing in the core knows MCP, A2A or any other protocol.
3. **No LLM on the transaction path.** State transitions and decisions are deterministic code and
   rules. An LLM may be added later for content, never for decisions.
4. **Everything the agent sends is untrusted.** Binding effects come only from artefacts signed
   by the customer or produced by trusted services.
5. **Evidence by construction.** Every step writes to an append-only audit trail.
6. **Buy regulated commodities, build the differentiating core.**

## Logical architecture

```mermaid
flowchart TB
    subgraph Client["Customer side"]
        CA[Customer agent]
        W[EUDI Wallet / trusted approval UI]
    end

    subgraph Edge["Edge"]
        FD[WAF / CDN]
        APIM[API gateway: rate limits, agent identity]
    end

    subgraph Adapters["Protocol adapters"]
        MCP[MCP adapter]
        A2A[A2A adapter]
        REST[REST / OpenAPI]
        FUT[future protocols]
    end

    subgraph Core["Agent gateway core (build)"]
        DISC[Discovery and offer service<br/>public, read-only]
        ONB[Onboarding orchestration]
        ORD[Order service]
        POL[Policy engine]
        MAN[Consent and mandate service]
        STEP[Step-up service]
        CASE[Back-office case management]
        AUD[(Audit and evidence store)]
    end

    subgraph ACL["Integration layer (anti-corruption layer)"]
        I1[Depot system adapter]
        I2[KYC / AML adapter]
        I3[Partner and CRM adapter]
        I4[Product data adapter]
        I5[Document archive adapter]
    end

    subgraph Existing["Existing landscape"]
        DEP[Depot / core banking system]
        KYC[AML and screening system]
        CRM[CRM, partner bank assignment]
        PIM[Fund and product data]
        DMS[Archive / DMS]
        WEB[Website and app onboarding]
    end

    subgraph Trust["External trust services (buy)"]
        IDV[Wallet verifier / ident provider]
        QTSP[Trust service provider: QES, seals]
        SCR[PEP and sanctions data]
    end

    CA --> FD --> APIM --> MCP & A2A & REST
    MCP & A2A & REST & FUT --> DISC & ONB & ORD
    WEB --> ONB
    ONB & ORD --> POL
    ONB & ORD --> MAN
    ONB & ORD --> STEP
    ONB --> CASE
    ONB & ORD & POL & STEP & CASE --> AUD
    STEP <--> W
    STEP --> IDV & QTSP
    ONB --> I1 & I2 & I3 & I5
    ORD --> I1
    DISC --> I4
    I1 --> DEP
    I2 --> KYC --> SCR
    I3 --> CRM
    I4 --> PIM
    I5 --> DMS
```

## Components

| Component | Responsibility | Build / buy |
| --- | --- | --- |
| Edge | TLS, WAF, caching of public content, rate limits per agent identity | Buy (cloud service) |
| Protocol adapters | Translate one agent protocol to core commands and back | Build (small) |
| Discovery and offer service | Signed provider profile, products, fees, documents, performance data, simulations | Build |
| Onboarding orchestration | Long-running case: steps, waiting for humans, timeouts, resumption | Build on Temporal |
| Order service | Order preparation, cost disclosure, confirmation, execution | Build |
| Policy engine | Decides `ALLOW`, step-up, review, hand-off, reject; versioned rules | Build rules, buy engine |
| Consent and mandate service | Stores what the customer authorised, checks every agent action against it | Build |
| Step-up service | Wallet presentation and signature requests, approval links, notifications | Build on bought trust services |
| Back-office case management | Work queue for reviews, four-eyes approval | Reuse existing tool if present |
| Audit and evidence store | Append-only, tamper-evident record of all events and signed artefacts | Build on bought storage |
| Integration layer | Shields the core from the data models of existing systems | Build |

## Two traffic classes

The public and the transactional surface behave differently and are separated on purpose:

| | Public surface | Transactional surface |
| --- | --- | --- |
| Content | Provider profile, products, fees, documents, performance, simulations | Cases, orders, step-ups |
| Authentication | None, optionally agent identity for rate limits | Bound to a case and to customer authorisation |
| Volume | High and bursty (agents compare many providers) | Low (bounded by real customers) |
| Scaling | Cache and CDN, precomputed data | Consistency first |
| Data | No personal data | Personal data, regulated |

## Persistence options

| Option | Strength | Weakness | Fit |
| --- | --- | --- | --- |
| **PostgreSQL** as system of record | ACID, mature, managed everywhere, JSONB for flexible payloads | Workflow logic stays in application code | Prototype and target |
| **Durable workflow engine** (Temporal) | Long-running cases, timers, retries, resumption after failure | New platform to operate | Target |
| **Event sourcing** (append-only log plus projections) | Audit trail is the data model | More complex to query and to evolve | Target, for audit only |
| **Document database** (Cosmos DB, MongoDB) | Horizontal scale, schema freedom | Weaker transactions; scale not needed for onboarding volumes | Not chosen |
| **Immutable object storage** (WORM) | Legally robust retention of signed documents | Storage only | Target, for evidence |
| **Redis** | Nonces, rate limits, cache | Not durable | Target, auxiliary |

Proposal for the prototype: PostgreSQL with a `cases` table for current state and an append-only,
hash-chained `audit_events` table. The schema is versioned with Alembic; every migration
creates, drops or alters exactly one table, so each step is small and can be reverted alone. The orchestration is an explicit state machine behind an
interface, so a workflow engine can replace it without touching the core rules.

## Workflow engine

An onboarding case lives for hours or days: it waits for the customer and for the back office,
approvals expire, external calls fail and are retried, and a service may restart in between.
A workflow engine stores every step, resumes after a failure and handles timers and retries.

| | State machine in own code | Temporal | Camunda 8 | Azure Durable Functions |
| --- | --- | --- | --- | --- |
| Process is described as | Status column and transition table | A function in Python | BPMN diagram, rules in DMN tables | A function in code |
| Timers, retries, resumption | Written by hand | Built in | Built in | Built in |
| Readable for Fachbereich and audit | No | No | Yes | No |
| Human tasks | Own tables | Own tables plus signals | Built-in task list | Own tables |
| Licence and lock-in | None | Open source; self-hosted or as a service | Commercial licence for production | Azure only |
| Fit to the Python stack | Native | Official Python SDK | Workers in any language, modelling in a second tool | Python supported |

**Decision: Temporal for the target architecture.**

- The process stays code in the same language as the core, testable like any other code.
- Waiting for a human for days is a single line in the workflow, not a scheduler.
- Open source without licence cost; can run on the same container platform.

The weakness is that compliance cannot read a Python function. Countermeasures: the process is
documented as a diagram next to the code, the policy rules are data with a legal basis per rule,
and the audit trail shows every case in readable form.

What would overturn this: the client already operates a workflow engine (then that one is used),
or compliance requires executable process models in BPMN (then Camunda 8).

The prototype does not run Temporal. Its process is linear with few states, so an explicit state
machine is easier to read. It sits behind the same interface a Temporal workflow would implement.

### How the process would read in Temporal

An illustrative sketch, not executed in this repository. It shows the point of the decision: the
whole process is one function, and waiting for a person is one line.

```python
@workflow.defn
class OnboardingWorkflow:
    def __init__(self) -> None:
        self.review: ReviewDecision | None = None

    @workflow.signal
    def review_decided(self, decision: ReviewDecision) -> None:
        self.review = decision  # sent by the back office

    @workflow.run
    async def run(self, case_id: str) -> CaseStatus:
        customer = await workflow.execute_activity(
            request_customer_data, case_id, start_to_close_timeout=timedelta(minutes=5)
        )
        decision = await workflow.execute_activity(
            screen_and_evaluate, customer, start_to_close_timeout=timedelta(minutes=1)
        )
        if decision.outcome is Outcome.REJECT:
            return CaseStatus.REJECTED
        if decision.outcome is Outcome.MANUAL_REVIEW:
            # Sleeps here for days if necessary and survives restarts of the service.
            await workflow.wait_condition(lambda: self.review is not None, timeout=timedelta(days=10))
            if not self.review.approved:
                return CaseStatus.REJECTED
        await workflow.execute_activity(
            open_depot, case_id, start_to_close_timeout=timedelta(minutes=5)
        )
        return CaseStatus.OPENED
```

Each `execute_activity` is a call to the outside world that Temporal retries on failure. The
state machine of the prototype expresses the same steps as a table of allowed transitions and
stores the current state in PostgreSQL.

## Security

| Concern | Measure |
| --- | --- |
| Untrusted agent input | Strict schemas at the adapters; no free text reaches a decision; no LLM on the transaction path |
| Authority of an action | Checked against a signed confirmation or mandate of the customer, never against the agent's claim |
| Process integrity | State machine accepts only the allowed next actions; everything else is rejected and logged |
| Personal data | Enters through the wallet or a trusted page, not through agent tools; encrypted at rest; field-level access in the back office |
| Keys | Signing keys in a hardware security module; no secrets in containers |
| Network | Only the edge is public; core, database and integration layer in a private network |
| Abuse | Rate limits per agent identity; anomaly rules feed the policy engine |
| Evidence | Append-only, hash-chained audit trail; signed artefacts in immutable storage |
| Third parties | Every bought service behind an own interface, so it can be replaced |

## Minimal cut and later extensions

The architecture should not be more complex than the first use case needs.

| Needed from the start | Added when required |
| --- | --- |
| Edge with rate limits | Second and third protocol adapter |
| One protocol adapter | Further mandate scopes, for example sales |
| Discovery and offer service | Temporal (a state machine is enough for the first linear process) |
| Onboarding and order logic with policy rules | Event streaming to other systems |
| Step-up service | Shared platform features for partner banks |
| Audit store | |
| Integration with depot system and screening | |

Scaling follows the two traffic classes above: the public surface scales out behind a cache, the
transactional surface is small and scales with the database.

## Deployment sketch on Azure

| Concern | Service |
| --- | --- |
| Edge | Azure Front Door with WAF, API Management |
| Compute | Azure Container Apps (or AKS if the client already runs Kubernetes) |
| Data | Azure Database for PostgreSQL Flexible Server, zone redundant |
| Messaging | Azure Service Bus |
| Workflow | Temporal, self-hosted on the container platform |
| Keys and signing | Key Vault Managed HSM |
| Evidence | Blob Storage with immutability policy |
| Observability | Azure Monitor, Application Insights, OpenTelemetry |
| Regions | Germany West Central, second EU region for disaster recovery |

The prototype mirrors this with Docker Compose: one container per deployable unit, so the step to
Container Apps is a configuration change, not a redesign.

## Left open on purpose

- Existing landscape of the client is assumed, not known. Each box under "Existing landscape" is
  an assumption to confirm in a real project.
- Cloud versus on-premises for the depot system itself is out of scope; the integration layer is
  designed to work with either.
- Outsourcing and ICT third-party requirements (DORA) apply to every bought component and belong
  in the roadmap, not in this document.
