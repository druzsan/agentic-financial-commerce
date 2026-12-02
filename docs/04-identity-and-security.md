# 4 — Identity and security: who proves what, and what an agent cannot do

State of facts: 2026-12-01 · The target design assumes the wallet of 2030, see
[assumptions](assumptions.md) A-06, A-10 and A-11.

**In one sentence:** each side proves its identity through an anchor outside the conversation,
the agent is recognised but never trusted, and both sides are protected against an agent that
is wrong, misled or malicious.

## Three questions that are easily mixed up

| | Question | When | Answer in the target design |
| --- | --- | --- | --- |
| Identification | Who is this person? | Once, at onboarding | Identity data from the EUDI Wallet plus a qualified signature |
| Authentication | Is it the same party again? | Every request | The agent proves possession of the key the mandate names |
| Authorisation | Does the customer want exactly this? | Every binding act | A mandate that covers the act, or a confirmation bound to its content |

## Who proves what to whom

```mermaid
flowchart LR
    subgraph cs ["Customer side"]
        C([Customer])
        W[EUDI Wallet]
        A[Agent]
    end
    R[Trust register]
    subgraph ps ["Provider side"]
        P[Fondsgesellschaft]
    end
    P -- "signed profile" --> A
    A -- "checks company, licence,<br/>key and domain" --> R
    W -- "identity data, signed profile,<br/>signed mandate" --> P
    A -- "mandate + fresh proof<br/>with the agent key" --> P
    P -- "registered name shown<br/>with every request" --> W
    C -- "signs, approves, revokes" --> W
```

| Who | Proves to | What | With | Fails when |
| --- | --- | --- | --- | --- |
| Provider | Agent | It is this licensed company at this address | Profile signed with the registered key; trust register entry with licence scope, status and domain | Look-alike: wrong key, wrong domain, no or inactive licence |
| Provider | Customer | The party asking for data is the one the agent verified | The wallet shows the registered name with every request | The wallet shows another, or no, registered party |
| Customer | Provider | Identity | Identity data issued by the state, released by the wallet; qualified signature on the mandate | Data does not belong to the customer of the mandate |
| Customer | Provider | Declarations: tax data, PEP status, experience, reference account | Customer-signed profile in the wallet | Profile older than a year |
| Customer | Provider | Will | Mandate, or confirmation for one act | Signature, validity, revocation or scope do not match |
| Agent | Provider | It is the agent the customer named | A short-lived proof signed with the key in the mandate, for this provider, usable once | Other key, other provider, expired, used before |

**Before the trust register exists.** A register that anchors agent endpoints is an
assumption for 2030 (A-10). Until then the provider is verified in layers that exist today:
the endpoint is on the provider's official domain; the profile carries a qualified
electronic seal, which ties it to the legal entity; the entity and its licence are looked up
in the registers of ESMA and BaFin. From 2027 the wallet adds what the customer can see: the
registered name of the party that asks for data. The prototype implements the assumed state.

The agent's identity is used for rate limits, abuse handling and audit. It never carries
authority: no standard attests which model or software is calling, and the design does not
depend on one.

## Three signed artefacts

| Artefact | Signed by | Contains | What it makes impossible |
| --- | --- | --- | --- |
| **Mandate** | Customer, in the wallet | Agent key, operations, providers, product classes, limit per order and in total, data release, validity | Acting without the customer; acting beyond the limits |
| **Agent proof** | Agent | Mandate reference, provider, expiry of 60 seconds, one-time identifier | Using a copied mandate; replaying a request |
| **Confirmation** | Customer, in the wallet | Who confirms, which order, hash of its exact content, one-time value, expiry | Changing an order after approval; using an approval twice |

A fourth signature runs in the other direction: the provider attests its public content and
every simulation result, so an agent can show figures under the provider's name and prove
where they come from.

## Security of the provider against agents

Everything an agent sends is untrusted input. Unless noted, a row is implemented in the prototype and
covered by tests.

| An agent tries to | Defence | Result |
| --- | --- | --- |
| Alter a mandate, for example raise the budget | Signature check against the wallet's key | Refused |
| Use a mandate it copied | The proof must be signed with the agent key named in the mandate | Refused |
| Replay a captured request | Proofs are single-use and expire after 60 seconds | Refused |
| Use a revoked or expired mandate | Status is checked on every request | Refused at the next request |
| Touch the case of another customer | A case belongs to the customer of the mandate | Refused |
| Skip a step, for example order before the depot is open | The process accepts only the allowed next actions | Refused and recorded as a security event |
| Order beyond budget, operation or product class | Rules check every act against the mandate and count the budget | Approval request to the customer |
| Reuse an approval, or present it for a changed order | Content hash and one-time value | Refused |
| Talk the provider into something | No language model on the transaction path; strict schemas; no free text reaches a decision | Not possible by construction |
| Supply false customer data | The agent supplies none: identity data and declarations come from the wallet | Not possible by construction |
| Flood the public tools | Rate limits per agent identity at the edge; cached content | Production measure, not in the prototype |
| Deny afterwards what happened | Append-only, hash-chained audit trail with the rules behind every decision | Every act can be proven. The version of the rule set in each record is a target, not in the prototype |

## Security of the customer against agents and look-alikes

These safeguards live on the customer's side. The provider cannot enforce them, but its
interface makes them easy, and the reference agent demonstrates them.

| Risk | Safeguard | What the provider contributes | In the prototype |
| --- | --- | --- | --- |
| Data is sent to a look-alike provider | Trust before disclosure: verify every listed endpoint first | Signed profile; correct register entries; never asks an agent for an ID document | Yes: the look-alike is discarded |
| The model leaks personal data | Personal data bypasses the model: it flows from the wallet to the provider | No tool takes identity documents or signatures as input | Yes: the model sees no mandate, no key, no personal data |
| Foreign content injects instructions | Least privilege: while a transaction runs, only the tools of the verified provider are mounted | Public and transactional tools are separate; transactional answers carry no third-party free text | Yes: separate connections |
| The agent misrepresents what is signed | Approvals happen on a trusted screen, the wallet, never in the chat | Approval requests go to the wallet | Yes |
| A misled agent spends too much | Budget per order and in total; product classes; notification after every act; revocation | Enforces the limits and counts the budget | Yes |
| A compromised agent diverts money | Payouts go only to the reference account; changing it is never covered by a mandate | Rule | Target; the prototype stores the account and offers no change |
| A provider flatters its figures | Simulation results are signed; the agent proposes only what it can check | Signs its results | Yes |

Privacy before the contract: journey 1 needs no personal data at all. Selective disclosure is
part of the wallet; zero-knowledge proofs ("of age", "resident in Germany") could support
pre-checks later, but never replace the identification for the depot.

## What remains open

| Limit | Consequence |
| --- | --- |
| A provider can count a budget only at this provider | A budget across providers needs a counter on the customer's side |
| No attestation of the calling model exists | The design does not rely on agent identity for authority |
| The assistants of large vendors may not check provider proofs | The wallet shows the registered party in any case; it is the anchor the customer sees |
| The legal recognition of the mandate is an assumption | Without it the same checks run with a confirmation per act |

Simplified in the prototype and replaced before production: the proof is bound to mandate and
provider, not yet to the content of each request (target: HTTP Message Signatures); keys are
demo keys instead of keys in a hardware security module; wallet and trust register are mocks.

Deep dives: [06 identity and authorisation](deep-dives/06-identity-and-authorization.md) ·
[07 provider trust](deep-dives/07-provider-trust.md) ·
[04 autonomy levels and client-side safeguards](deep-dives/04-autonomy-levels.md).
