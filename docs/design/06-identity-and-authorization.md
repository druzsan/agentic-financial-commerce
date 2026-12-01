# 06 — Identity and authorisation: depot opening and purchase

Status: draft for review · Related decision: D-06

Legal statements are an orientation as of 2026-12-01, not legal advice. Items marked (S) come from
secondary sources, items marked (contested) are disputed among practitioners.

## Question

How does the Fondsgesellschaft know who the customer is and that the customer wants exactly this
transaction, when an agent sits in between? Two steps are considered: opening the depot and
buying a fund.

## Three things that are easily mixed up

| | Question | When | Legal root |
| --- | --- | --- | --- |
| **Identification** | Who is this person? | Once, at onboarding | Anti-money-laundering law (GwG) |
| **Authentication** | Is it the same person again? | Every later interaction | Contract, IT security rules, payment law for payments |
| **Authorisation** | Does this person want exactly this? | Every binding act | Civil law, record-keeping duties |

Yes, "identification" here means the legal duty of the institution that keeps the depot. Which
legal entity that is (a bank of the group or the Fondsgesellschaft itself) depends on the set-up
and is an assumption of this work.

## Identification today and from 2027

| Means | Today | Outlook |
| --- | --- | --- |
| ID document in person (branch, PostIdent) | Accepted | Stays |
| Online-Ausweis (eID) | Accepted | Stays |
| VideoIdent | Accepted on the basis of a BaFin circular of 2017 | Under the EU regulation from 10.07.2027 only as fallback (contested) |
| Qualified electronic signature | Accepted, today with a reference transfer | Reference transfer is dropped by the new German law |
| **EUDI Wallet** | Not available. German wallet "d-you" starts 02.01.2027, identity function only at launch | Becomes a legal identification means; signature function announced for later |

Relevant changes:

- **Digitale-Identitäten-Gesetz:** adds the wallet as identification means to the GwG. Passed by
  the Bundestag on 15.10.2026 and approved by the Bundesrat on 20.11.2026 (S). Promulgation not
  verified.
- **EU Anti-Money-Laundering Regulation:** applies from 10.07.2027. Electronic identification and
  qualified trust services become the standard for remote onboarding.
- **Acceptance duty:** large private relying parties in financial services must accept the wallet
  from about 24.12.2027, at the user's request. Whether onboarding falls under this duty is
  contested; for payment authentication it is clear.

Conclusion: the wallet is the right anchor for the 2030 picture, and it is not available at the
start. Identification therefore sits behind an interface with several means.

## What the wallet does not deliver

The identity data of the wallet covers name, date of birth and nationality; the address is
optional. Missing for a depot:

| Data | Source |
| --- | --- |
| Tax ID, tax residency (CRS, FATCA) | Declaration of the customer |
| PEP status | Declaration of the customer plus screening by the provider |
| Acting on own account (wirtschaftlich Berechtigter) | Declaration of the customer |
| Knowledge and experience | Declaration of the customer |
| Reference account | Customer; proof by the payment mandate |

An agent may prefill all of these. They become valid only when the customer confirms them.

## Step 1: opening the depot

| Step | Who acts | Evidence kept by the provider |
| --- | --- | --- |
| Start case, choose depot model | Agent | Request log |
| Prefill contact data and declarations | Agent | Marked as "agent-supplied, unconfirmed" |
| Identification | Customer, in the wallet | Verified identity data and the validation record |
| Confirmation of the declarations | Customer | Signed confirmation bound to the content |
| Screening (PEP, sanctions) | Provider | Screening result |
| Pre-contractual information | Provider delivers, agent may relay | Delivery record |
| Contract signature | Customer | Signed contract |
| Depot creation | Provider | Depot number, audit trail |

If agent-supplied data contradicts the verified identity data, the verified data wins.

## Step 2: buying a fund

No new identification. The customer is authenticated and authorises the order.

| Step | Who acts | Note |
| --- | --- | --- |
| Prepare order (product, amount, one-off or savings plan) | Agent | Draft without effect |
| Cost information before the order, Basisinformationsblatt | Provider delivers | Must reach the customer |
| Angemessenheit for the product class | Provider checks | Negative result: warning to the customer |
| Order confirmation | Customer | Bound to the exact order content |
| Funding by direct debit from the reference account | Customer mandate | Strong customer authentication applies to the payment side |
| Execution and confirmation | Provider | Record keeping |

Notes:

- There is no general legal duty of strong authentication for a securities order as such; it
  comes from the payment side and from IT security rules. We still require a personal
  confirmation per order in the conservative level, because it is our proof of the customer's will.
- For simple funds the appropriateness check may be skipped if the order is made at the
  customer's initiative. Whether an order prepared by an agent counts as such is untested.
  We therefore always run the check.
- A savings plan is confirmed once and then runs repeatedly. It is the simplest existing form of
  a standing authorisation and the bridge to mandates in [04](04-autonomy-levels.md).

## How the agent fits in

- The agent never holds credentials of the customer. It receives a token that is valid for one
  case only.
- Every binding act produces a **confirmation artefact** signed on the customer's side. It
  contains: who confirmed, which case or order, a hash of the exact content, a one-time value and
  an expiry time.
- The provider accepts an action only if the artefact is valid and the hash matches the current
  content. An agent can neither change the content after approval nor reuse an old approval.
- The confirmation is shown to the customer by a trusted screen (wallet or provider page), not by
  the agent. What the customer sees is what gets signed.

## Delegation to an agent

### Today

There is no legally recognised way to give a software agent power of representation. Wallet and
eIDAS know representation between persons only. Declarations of an agent are attributed to the
user under general civil law, and the institution carries the risk of proof. This is the reason
for the confirmation artefacts: they are that proof.

Emerging building blocks: mandate credentials of AP2 (now at the FIDO Alliance) and the wallet
specification for transaction confirmation and e-mandates in payments.

### Scenarios towards 2030

These are assumptions about a plausible development, not forecasts.

| | Scenario | How it works | Builds on | What still has to happen |
| --- | --- | --- | --- | --- |
| D1 | **Confirmation per act** | The customer confirms every binding act separately | Available with eID and provider app | Nothing |
| D2 | **Bundled confirmation** | The agent prepares the complete application. The customer approves once in the wallet: release of identity data, declarations, signature of the application, first order | Wallet identification and signature, confirmation of transaction data | Wallet signature function; combined request in one interaction |
| D3 | **Mandate** | The customer signs a mandate in the wallet: provider, operation types, product list, limits, validity, bound to the agent's key. The agent presents it with each action; the provider checks every action against it. Revocable; the customer is informed after each action | Mandate credentials, e-mandates of the wallet | Standard mandate format; acceptance as proof of the customer's will; liability rules |
| D4 | **Delegation at the provider** | An existing customer grants the agent scoped access on the provider's consent screen (read, restricted, full) | OAuth; in use today at Scalable Capital | Nothing; only for existing customers, per provider |
| D5 | **Licensed operator as representative** | The customer gives power of attorney to the company that operates the agent. That company is licensed and liable; the wallet holds the proof of representation | Representation between persons, as with asset managers today | Agent operators obtain licences; proof of representation in the wallet |
| D6 | **Reusable identification** | The wallet holds a proof "identified by bank X"; the new provider relies on it | Reliance on third parties in anti-money-laundering law | Scheme and liability between institutions |

Assessment:

- **D1** is the baseline for 2027 and remains the fallback.
- **D2** is the most likely next step. It needs no new legal concept: the customer still performs
  every binding act, only in one interaction instead of many.
- **D3** is the step to real autonomy for operations after the opening. It reuses the same
  check as D1 and D2: an action is valid only with a matching signed artefact.
- **D4** complements D3 for existing customers and works already.
- **D5** is legally the most conventional route to full delegation, but depends on business
  decisions of the agent vendors.
- **D6** is independent of the others and can be combined with any of them.

Assumed sequence: D1 from 2027, D2 from 2028, D3 by 2030.

### Selected for the demo

- **D2 for the depot opening and the first order:** one approval screen that lists everything
  the customer releases and signs.
- **D3 for later purchases** as optional extension: a mandate with product list and monthly
  budget. It adds a manipulation case, an order beyond the mandate.

## Decision

1. Wallet first, with eID and VideoIdent as fallbacks behind one identification interface.
2. Declarations are confirmed by the customer, never taken from the agent alone.
3. Every binding act requires a signed artefact bound to the content: a confirmation (D1, D2) or
   a mandate (D3).
4. The appropriateness check always runs in the agent channel.

What would overturn this: the wallet roll-out fails or is delayed by years (then eID and
provider-app confirmation become the anchor), or supervisors publish rules for agent-originated
transactions.

## Prototype

- Mock wallet with scripted personas: returns signed identity data and signed confirmations
  (Ed25519).
- One bundled approval for opening and first order (D2).
- Content hash, one-time value and expiry are verified by the gateway.
- Manipulation cases: confirmation reused for a changed order, expired confirmation, data
  contradicting the identity.

## Sources

- § 12 GwG: https://www.gesetze-im-internet.de/gwg_2017/__12.html
- BaFin circular on VideoIdent: https://www.bafin.de/SharedDocs/Veroeffentlichungen/DE/Rundschreiben/2017/rs_1703_gw_videoident.html
- Digitale-Identitäten-Gesetz, bill: https://dserver.bundestag.de/btd/21/074/2107408.pdf
- Bundestag decision: https://www.bundestag.de/dokumente/textarchiv/2026/kw42-de-digitale-identitaeten-gesetz-1223586
- German EUDI Wallet: https://bmds.bund.de/themen/digitaler-staat/digitale-identitaeten/eudi-wallet
- EUDI Architecture and Reference Framework: https://github.com/eu-digital-identity-wallet/eudi-doc-architecture-and-reference-framework
- Relying-party registration, Implementing Regulation (EU) 2025/848: https://eur-lex.europa.eu/eli/reg_impl/2025/848/oj
- AMLA consultation on customer due diligence: https://www.amla.europa.eu/policy/public-consultations/consultation-draft-rts-customer-due-diligence_en
- § 63 WpHG: https://www.gesetze-im-internet.de/wphg/__63.html
- § 55 ZAG: https://www.gesetze-im-internet.de/zag_2018/__55.html
- § 5 KAGB: https://www.gesetze-im-internet.de/kagb/__5.html
- FIDO Alliance on agent interactions: https://fidoalliance.org/fido-alliance-to-develop-standards-for-trusted-ai-agent-interactions/
