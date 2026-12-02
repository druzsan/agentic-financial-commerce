# 1 — Ist-Analyse: how a securities depot is opened today

State of facts: 2026-12-01 · A structured inventory, not a legal analysis.

**In one sentence:** opening a depot is eleven steps built for a person at a screen or a desk;
an agent can take part in almost none of them, because four things are missing.

## Whom we looked at

| Role in the analysis | Providers | What they show |
| --- | --- | --- |
| Reference for the client | Union Investment (UnionDepot), Deka (DekaBank Depot) | A fund company with own depots and a network of partner banks |
| Benchmark for friction | ING, Scalable Capital, Trade Republic | How short the process can be when it is fully digital |

Neither reference opens a depot for an adult on its own website: Union Investment sends the
customer to a cooperative bank, Deka to a Sparkasse. The task assumes an own digital channel;
this is recorded as assumption A-01.

## The process: steps, proofs, legal root, roles

```mermaid
flowchart LR
    A[1 Choose<br/>provider] --> B[2–4 Application,<br/>tax data,<br/>declarations]
    B --> C[5 Identification<br/>separate app<br/>or provider]:::brk
    C --> D[6 Knowledge and<br/>experience]
    D --> E[7 Pre-contractual<br/>information<br/>several PDFs]
    E --> F[8 Contract<br/>signature or TAN]:::brk
    F --> G[9 Screening<br/>in the background]
    G --> H[10 Activate<br/>online access<br/>letter or transfer]:::brk
    H --> I[11 First order]
    classDef brk stroke-dasharray: 5 5
```

Dashed: the customer leaves the process (another app, another provider, the letterbox).

| # | Step | Data and proofs | Legal root | Who acts |
| --- | --- | --- | --- | --- |
| 1 | Choose provider and depot | — | — | Customer, advisor |
| 2 | Application data | Name, address, date and place of birth, nationality, reference account | GwG, contract | Customer |
| 3 | Tax data | Tax ID, tax residency (CRS, FATCA) | § 154 AO, tax reporting law | Customer |
| 4 | Declarations | PEP status, acting on own account | GwG | Customer |
| 5 | Identification | ID card or passport; by eID, video, post office or in the branch | §§ 10–13 GwG | Customer, identification provider |
| 6 | Knowledge and experience, or advice | Questionnaire (non-advised) or full suitability assessment (advised) | §§ 63, 64 WpHG | Customer, advisor |
| 7 | Pre-contractual information | Terms, price list, cost information, Basisinformationsblatt, inducements | WpHG, PRIIPs, consumer law | Provider |
| 8 | Contract | Signature or TAN; the depot number is the acceptance | Civil law | Customer, depot-keeping entity |
| 9 | Checks in the background | PEP and sanctions screening, tax ID check | GwG, sanctions law | Depot-keeping entity |
| 10 | Activation of online access | Code by letter or 1-cent transfer | IT security | Customer |
| 11 | First order or savings plan | Product, amount, cost information, direct debit | WpHG, payment law | Customer |

## Regulatory requirements

| Area | What it demands | Steps |
| --- | --- | --- |
| Anti-money-laundering (GwG) | Identify the customer, clarify PEP status and beneficial owner, keep records | 2, 4, 5, 9 |
| Tax (§ 154 AO, CRS, FATCA) | Know who may dispose of the depot; tax ID and tax residency | 3 |
| Investor protection (WpHG, KAGB) | Appropriateness or suitability check, cost information, disclosure of inducements, records | 6, 7, 11 |
| Product information (PRIIPs) | Basisinformationsblatt before the transaction | 7 |
| Consumer law | Information for distance contracts; 14 days right of withdrawal for the depot contract, none for single fund transactions | 7, 8 |
| Data protection (DSGVO) | Purpose limitation, data minimisation | all |
| IT security (DORA) | Secure authentication, control of third-party ICT providers | 5, 10 |

Changes ahead: the German EUDI Wallet starts on 02.01.2027; the EU Anti-Money-Laundering
Regulation applies from 10.07.2027.

## Roles

| Role | Task |
| --- | --- |
| Customer (for minors: both guardians) | Provides data, identifies, declares, signs |
| Partner bank, advisor | Introduces the customer, advises, is recorded as intermediary, receives commission |
| Fondsgesellschaft | Product, brand, digital channels |
| Depot-keeping entity of the group | Keeps the depot, concludes the contract, carries the identification and record-keeping duties |
| Identification provider | Carries out video, eID or post office identification |
| Compliance, Geldwäschebeauftragte:r | Rules, decisions on PEP and sanctions hits |
| Supervisor (BaFin), tax authority | Licence and supervision; receives tax reports |

## Friction points

| # | Friction | Evidence |
| --- | --- | --- |
| 1 | **No direct path.** The fund company's own website does not open a depot for an adult | Deka: Sparkasse search; Union: cooperative bank |
| 2 | **Prerequisites outside the process.** A bank relationship or activated online banking is required | Deka via Sparkasse |
| 3 | **Media breaks.** Identification in a separate app; codes by e-mail, letter or bank transfer | ING, Union |
| 4 | **Waiting times.** From "immediately" to several banking days | Scalable: up to 3 banking days |
| 5 | **Nothing is reused.** Identification is repeated at every provider; tax ID, residency and experience are typed in by hand each time | own assessment |
| 6 | **Conditions are written for human readers.** Terms, price list and inducements are separate PDFs, more than twenty pages in total | Deka: three documents |
| 7 | **Same product, different rules and prices.** One provider checks appropriateness, the other does not; the price depends on the channel | Union versus Deka |

## What an agent can do in this process today

| Step | Possible today | Why not |
| --- | --- | --- |
| Find and compare providers | Partly | Conditions sit in web pages and PDFs; nothing proves that a page belongs to a licensed provider |
| Fill in the application | Only by operating web forms like a person | No interface; agent vendors advise against use on financial sites |
| Identification, declarations, contract | No | Bound to the person: a live procedure, a signature or a TAN |
| Order after opening | At single providers | Scalable Capital offers an agent interface for existing customers; orders are approved in its app |

Two observations make the target concept plausible. The legal structure already fits a
prepared process: the application is the customer's offer, and the provider accepts after its
checks. And the terms already know a representative who acts for the customer; today that is
a person.

## The four gaps

1. **Offers** a machine can read and attribute to their source.
2. **Trust:** a way to verify that an endpoint belongs to a licensed provider.
3. **Authority:** a way for the customer to delegate, with proof.
4. **Process:** an interface that tells the agent what comes next and when a human is needed.

The [target concept](02-target-concept.md) answers these four gaps one by one.

Deep dive with the walk-through of one provider from its own documents, the comparison of the
five providers and all sources: [deep-dives/00-ist-analyse.md](deep-dives/00-ist-analyse.md).
The reference companies in detail: [deep-dives/01-client-archetype.md](deep-dives/01-client-archetype.md).
