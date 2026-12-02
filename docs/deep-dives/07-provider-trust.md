# 07 — Provider trust: how agent and customer know the Fondsgesellschaft is real

Status: accepted · Related decision: D-14

Facts are as of 2026-12-01. Items marked (S) come from secondary sources.

## Question

Before an agent hands over personal data, it must know that the endpoint belongs to a licensed
Fondsgesellschaft and not to a look-alike. How can the agent check this, and how can the customer?

The document first describes the state today, then an assumed development until 2030 on which
the prototype is based.

## The chain that has to hold

```
endpoint  →  domain  →  legal entity  →  licence
```

Each mechanism covers only part of this chain:

| Mechanism | Proves | Usable today | Gap |
| --- | --- | --- | --- |
| TLS and `.well-known` documents | Control of the domain | Yes | Says nothing about the company behind it |
| MCP registry namespace | Control of the domain | Yes (registry in preview) | Same |
| MCP Server Card, A2A Agent Card | Self-description; A2A cards can be signed | Yes | No agreed trust anchor for the signature |
| LEI (GLEIF API) | Legal entity exists, official name | Yes, open API | No link to a domain |
| ESMA register | Entity is authorised, with LEI and supervisor | Yes, open API | No link to a domain |
| BaFin Unternehmensdatenbank | Entity is supervised in Germany | Search and export only, no documented API | Not made for machines |
| QWAC (qualified website certificate) | Domain belongs to a named legal entity, issued by a qualified trust service | Yes | Agent HTTP stacks do not evaluate it today |
| Qualified electronic seal | A document comes from a named legal entity | Yes | Needs a verifier on the agent side |
| vLEI (verifiable LEI) | Cryptographic proof of the organisation, can sign a profile | Emerging | Low adoption |
| EUDI Wallet relying-party registration | Registered identity and purpose of the party requesting data, shown to the customer by the wallet | From 2027 in Germany | Covers the wallet interaction, not the whole dialogue |

No single mechanism closes the chain today. The missing piece is the link from licence to domain.
QWAC, seal and vLEI close it cryptographically; the registers alone do not.

## Today: layered verification

The Fondsgesellschaft publishes every proof that is cheap today and designs for the wallet as the
anchor the customer can see.

| Layer | Check by the agent | Provided by the Fondsgesellschaft |
| --- | --- | --- |
| 1 Domain | Endpoint is on the domain named in the profile, valid TLS | Stable official domain, `.well-known` profile |
| 2 Signature | Profile is signed; the key is bound to the legal entity | Signed provider profile with LEI, supervisor and register number, sealed with a qualified seal |
| 3 Register | LEI exists, entity is authorised, names match | Correct, maintained register entries |
| 4 Human-visible | — | Registered relying party in the EUDI ecosystem; the wallet shows who asks for which data and why |

Rules that follow:

- **Customer agent:** no personal data before layers 1–3 pass. Identification and signature only
  through layer 4, never through the chat.
- **Fondsgesellschaft:** personal data is requested through the wallet (or a trusted approval
  page), not through agent tools. An honest provider never asks the agent for an ID document.
  This makes a look-alike that asks for it recognisable.

## Assumed development until 2030

Assumption: the register of relying parties of the EUDI ecosystem becomes the common trust anchor
for agent endpoints as well.

| Today | Assumed for 2030 |
| --- | --- |
| Every regulated provider must register as relying party to talk to wallets, with legal identity and intended use, and receives a certificate | Unchanged; this already exists |
| The certificate is used only towards the wallet | The provider signs its agent-facing profile with the same certificate |
| Licence data sits in separate registers without link to domains or keys | The registration references the supervisory licence, or supervisors publish registers that machines can read |
| Agent software checks none of this | Agent frameworks verify provider profiles against the same trust list the wallets use |
| Warnings about unlicensed firms are published as web pages | The register carries the current status: licence valid, restricted, withdrawn, warning issued |

Result: one check replaces layers 2 and 3. Agent and customer rely on the same anchor, and the
customer sees in the wallet the same provider the agent verified.

### What the agent checks in 2030

| Check | Question answered |
| --- | --- |
| Signature of the profile against the register | Does this endpoint belong to the registered company? |
| Licence scope | Is the company allowed to keep depots and sell funds? |
| Status | Is the licence valid today, is there a warning? |
| Registered purpose | Does what the provider asks for match what it registered? |

A mandate can refer to this check: "any provider that is verified and licensed for depot
business" instead of a list of names, see [06](06-identity-and-authorization.md).

Why this assumption is plausible: it needs no new institution. Registration, certificates and
trust lists are being built for the wallet anyway; the step is to reuse them for a second purpose.

Alternatives that could take this role instead:

| Alternative | Weakness |
| --- | --- |
| Profiles signed with a verifiable LEI | Separate ecosystem with low adoption |
| A registry run by the supervisors | Supervisors do not operate technical infrastructure of this kind today |
| Verified directories of the assistant vendors | Creates a gatekeeper between provider and customer |

The decision to rely on layered verification today and on this anchor in the target picture is
overturned if one of the alternatives becomes the standard first.

## Attack considered: look-alike provider

A third party copies the public profile of the Fondsgesellschaft and serves it from a similar
domain, hoping agents send customer data there.

- Layer 1 passes (the attacker controls its own domain).
- Layer 2 fails: the attacker cannot produce a signature bound to the legal entity.
- Layer 3 fails as a consequence: the claimed LEI belongs to a different key and domain.
- Layer 4: the wallet would show a different, or no, registered relying party.

## Prototype

The prototype implements the assumed state of 2030.

| Assumed mechanism | Stand-in in the prototype |
| --- | --- |
| Relying-party register with licence reference and status | Mock trust register: LEI → name, licence scope and status, domain, public key |
| Profile signed with the registered certificate | Provider profile signed with an Ed25519 key (JWS) |
| Wallet shows the registered relying party | Mock wallet shows the provider name from the trust register in approvals and notifications |

The customer agent finds providers in a directory that anyone can be listed in, and verifies
every listed endpoint before it uses anything from it. The demo contains a look-alike: the same
software with a copy of Blau Invest's data, listed under a similar name. It fails the check
because its profile is not signed with the registered key. An attacker who replays the genuine
signed profile fails as well, because the address is not on the registered domain.

## Left open on purpose

- Whether assistants of the large vendors will evaluate such proofs at all is outside our
  control. Layer 4 does not depend on them, which is why it is the anchor.
- Who operates a trust registry for agent endpoints in the target picture: industry body,
  supervisor or the wallet ecosystem. This is a roadmap topic, not a prototype topic.

## Sources

- MCP registry: https://modelcontextprotocol.io/registry/about
- MCP Server Cards: https://modelcontextprotocol.io/seps/2127-mcp-server-cards
- GLEIF API: https://www.gleif.org/en/lei-data/gleif-api
- GLEIF on organisational identity for agents: https://www.gleif.org/en/newsroom/blog/why-ai-agents-need-verifiable-organizational-identity
- ESMA registers: https://registers.esma.europa.eu/publication/helpApp
- BaFin Unternehmensdatenbank: https://portal.mvp.bafin.de/database/InstInfo/
- EUDI relying-party registration, Implementing Regulation (EU) 2025/848: https://eur-lex.europa.eu/eli/reg_impl/2025/848/oj/eng
- German EUDI Wallet FAQ: https://eudi-wallet.gov.de/en/faq
