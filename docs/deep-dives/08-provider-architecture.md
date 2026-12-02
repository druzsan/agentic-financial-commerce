# 08 — Provider-side architecture (Fondsgesellschaft)

Status: accepted · Related decisions: D-03, D-05, D-10, D-15

## Question

What is the system on the side of the Fondsgesellschaft made of, how does it connect to the
existing landscape, and where does it run?

## Guiding principles

1. **Two planes, and decisions that are shared.** Finding and verifying a provider involves no
   personal data and runs apart from opening a depot and buying. The agent channel has its own
   processes; rules, mandates, evidence and identification are built so that every channel can
   use the same ones.
2. **Protocol-agnostic core, thin adapters.** Agent protocols change faster than regulation.
   Nothing in the core knows MCP, A2A or any other protocol.
3. **No LLM on the transaction path.** State transitions and decisions are deterministic code and
   rules. An LLM may be added later for content, never for decisions.
4. **Everything the agent sends is untrusted.** Binding effects come only from artefacts signed
   by the customer or produced by trusted services.
5. **Evidence by construction.** Every step writes to an append-only audit trail.
6. **Buy regulated commodities, build the differentiating core.**

## Structure

The structure of the provider side, its two stages and the two journeys through it are
described in the [target architecture](../06-target-architecture.md). In short:

- A **public plane** serves journey 1, finding and verifying: the offer service, without any
  personal data.
- A **transaction plane** serves journey 2, opening and buying: the agent channel in front,
  the processes behind it.
- **Rules, mandates and consent, evidence and identification** are modules of the agent core in
  stage 1 and services for all channels in the target for 2030.

This document covers what lies below that structure: components, persistence, workflow,
security and deployment.

## Components

| Component | Responsibility | Build / buy |
| --- | --- | --- |
| Edge | TLS, WAF, caching of public content, rate limits per agent identity | Buy (cloud service) |
| Offer service (public plane) | Signed provider profile, products, fees, documents, performance data, simulations | Build |
| Agent channel | Protocol adapters: translate one agent protocol to commands of the core and back; callbacks of the wallet | Build (small) |
| Processes | Depot opening and orders as long-running cases: steps, waiting for humans, timeouts, resumption | Build; on Temporal when a process needs it |
| Rules | Decide `ALLOW`, step-up, review, hand-off, reject; versioned rules | Build the rule set; adopt an engine when other channels use it |
| Mandates and consent | Stores what the customer authorised, checks every agent action against it | Build |
| Identification | Wallet presentation and signature requests, approval requests, notifications | Buy the wallet verifier and the trust services; build the interface around them |
| Evidence | Append-only, tamper-evident record of all events and signed artefacts | Build on bought storage |
| Back office | Work queue for reviews, four-eyes approval | Reuse existing tool if present |
| Integration layer | Shields both planes from the data models of existing systems | Build |

Why each component is built, bought or reused, with which product, and what of the prototype
has to change before production: [target architecture](../06-target-architecture.md).

## Two planes, two kinds of traffic

The two planes behave differently and are separated on purpose:

| | Public plane | Transaction plane |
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
| Internet-facing parts | The agent channel holds no data and no key; the public plane has no path to personal data |
| Abuse | Rate limits per agent identity; anomaly rules feed the policy engine |
| Evidence | Append-only, hash-chained audit trail; signed artefacts in immutable storage |
| Third parties | Every bought service behind an own interface, so it can be replaced |

## Minimal cut and later extensions

The architecture should not be more complex than the first use case needs.

| Needed from the start | Added when required |
| --- | --- |
| Edge with rate limits | Second and third protocol adapter |
| One protocol adapter | Further mandate scopes, for example sales |
| Public plane with the offer service | Temporal (a state machine is enough for the first linear process) |
| Processes for depot opening and orders, with the rules | Event streaming to other systems |
| Mandates and consent, identification through the wallet | Decision services for other channels; platform features for partner banks |
| Evidence | |
| Integration with depot system and screening | |

Scaling follows the two planes: the public plane scales out behind a cache, the transaction
plane is small and scales with the database.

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

The choice of the platform and its alternatives are in the
[target architecture](../06-target-architecture.md). The prototype runs the same
software with Docker Compose; before production its one gateway process is split into the
units of the two planes.

## Left open on purpose

- Existing landscape of the client is assumed, not known. Each box under "Existing landscape" is
  an assumption to confirm in a real project.
- Cloud versus on-premises for the depot system itself is out of scope; the integration layer is
  designed to work with either.
- Outsourcing and ICT third-party requirements (DORA) apply to every bought component and belong
  in the roadmap, not in this document.
