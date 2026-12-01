# 07 — Provider trust: how agent and customer know the Fondsgesellschaft is real

Status: draft for review · Related decision: D-14

Facts are as of 2026-12-01. Items marked (S) come from secondary sources.

## Question

Before an agent hands over personal data, it must know that the endpoint belongs to a licensed
Fondsgesellschaft and not to a look-alike. How can the agent check this, and how can the customer?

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

## Decision: layered verification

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

What would overturn this: a common trust registry for agent endpoints of financial institutions
(for example operated by supervisors or by the EUDI ecosystem) would replace layers 2 and 3.

## Attack considered: look-alike provider

A third party copies the public profile of the Fondsgesellschaft and serves it from a similar
domain, hoping agents send customer data there.

- Layer 1 passes (the attacker controls its own domain).
- Layer 2 fails: the attacker cannot produce a signature bound to the legal entity.
- Layer 3 fails as a consequence: the claimed LEI belongs to a different key and domain.
- Layer 4: the wallet would show a different, or no, registered relying party.

## Prototype

| Real mechanism | Stand-in in the prototype |
| --- | --- |
| Qualified seal, QWAC, vLEI | Provider profile signed with an Ed25519 key (JWS) |
| GLEIF, ESMA register and the licence-to-key binding | One mock trust registry: LEI → name, licence status, domain, public key |
| EUDI relying-party registration | Mock wallet shows the provider name from the trust registry before approval |

The customer agent verifies the profile before it starts the session that handles personal data.
A look-alike service with a copied profile and a foreign key fails this check in the demo.

The mock registry merges several real mechanisms into one. That is a simplification of the
prototype and is stated as such.

## Open points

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
