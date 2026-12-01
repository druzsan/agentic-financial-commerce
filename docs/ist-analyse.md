# Ist-Analyse: opening a securities depot in Germany today

Status: draft for review · State of facts: 2026-12-01

A structured inventory, not a legal analysis. Facts come from the providers' public terms, price
lists and help pages. Markings: (not verified) = no primary source found; (own assessment) =
conclusion drawn from the facts, not a quoted fact.

## Scope

| Role in the analysis | Providers |
| --- | --- |
| Reference for the client | Union Investment (UnionDepot), Deka (DekaBank Depot) |
| Benchmark for friction | ING, Scalable Capital, Trade Republic |

## Channels

| Provider | Where an adult opens the depot | Direct online opening at the provider |
| --- | --- | --- |
| Union Investment | At a cooperative bank | Only for the children's depot |
| Deka | At a Sparkasse: branch or its online banking | No; the website leads to a Sparkasse search |
| ING | Online | Yes |
| Scalable Capital | App or web | Yes |
| Trade Republic | App or web | Yes |

## Process steps

The steps are the same everywhere; providers differ in order, channel and how much is digital.

| # | Step | What happens | Data and proofs | Legal root | Who acts |
| --- | --- | --- | --- | --- | --- |
| 1 | Choose provider and depot | Customer or advisor selects a depot model | — | — | Customer, advisor |
| 2 | Application data | Form on paper or online | Name, address, date and place of birth, nationality, contact, reference account | GwG, contract | Customer, advisor |
| 3 | Tax data | Entered by hand | Tax ID, tax residency (CRS, FATCA self-certification), optional exemption order | § 154 AO, tax reporting law | Customer |
| 4 | Declarations | Tick boxes in the form | PEP status, acting on own account | GwG | Customer |
| 5 | Identification | Separate procedure, often at a separate provider | ID card or passport; by eID, video, post office or in the branch | §§ 10–13 GwG | Customer, identification provider |
| 6 | Knowledge and experience, or advice | Non-advised: questionnaire. Advised in the branch: full suitability assessment with written statement | Knowledge and experience; with advice also finances, goals, risk tolerance | §§ 63, 64 WpHG | Customer, advisor |
| 7 | Pre-contractual information | Documents are handed out or put into a mailbox | Terms, price list, consumer information for distance contracts, cost information, Basisinformationsblatt, disclosure of inducements | WpHG, PRIIPs, consumer law | Provider |
| 8 | Contract | Signature on paper or confirmation by TAN; the depot-keeping entity accepts | Signed application; depot number as acceptance | Civil law | Customer, depot-keeping entity |
| 9 | Checks in the background | Screening and validation | PEP and sanctions result, tax ID check | GwG, sanctions law | Depot-keeping entity |
| 10 | Activation of online access | Separate activation | Code by letter or by a 1-cent transfer (Union) | IT security | Customer |
| 11 | First order or savings plan | Order in online banking or with the advisor | Product, amount; cost information; direct debit from the reference account | WpHG, payment law | Customer |

## Walk-through of one provider: DekaBank Depot, opened online through a Sparkasse

Taken from the provider's own documents (pre-contractual information 06.2026, information on the
institution 2026) and the Sparkasse pages.

```mermaid
flowchart LR
    A[deka.de:<br/>Depot eröffnen] --> B[Sparkasse search]
    B --> C{Online banking<br/>at a Sparkasse?}
    C -- no --> D[Branch or<br/>activate online banking first]
    C -- yes --> E[Application form<br/>in online banking]
    E --> F[Identification in a<br/>separate app: eID or video]
    F --> G[Confirm by TAN]
    G --> H[DekaBank opens depot,<br/>depot number]
    H --> I[Contract documents<br/>in the electronic mailbox]
    I --> J[First order:<br/>appropriateness check,<br/>direct debit]
```

| # | Step | What the documents say |
| --- | --- | --- |
| 1 | Entry | The fund company's website leads to a Sparkasse search. The depot is opened "über die Internet-Filiale der jeweiligen Sparkasse" |
| 2 | Prerequisite | Online opening only "mit freigeschaltetem Sparkassen Online-Banking" |
| 3 | Application | The customer fills in the form and confirms the entered data before sending |
| 4 | Identification | eID in the app of an identification provider (ID card and PIN, fully automatic, around the clock) or video call in another app (ID card or passport) |
| 5 | Confirmation | "Bestätigen Sie Ihren Auftrag mit Eingabe einer TAN" |
| 6 | Contract | The application is the customer's binding offer. The contract is concluded when DekaBank opens the depot "nach erfolgter Identifizierung" |
| 7 | Result | "Sie erhalten sofort die Depotnummer"; contract documents in the electronic mailbox |
| 8 | Intermediary | The Sparkasse named in the application is the intermediary of the depot |
| 9 | Withdrawal | 14 days for a depot contract concluded at a distance. No right of withdrawal for single purchases and sales, because prices fluctuate |
| 10 | Orders | Online through deka.de or the Sparkasse platform, without advice. DekaBank checks knowledge and experience; if the product is not appropriate, it informs the customer, who may still order |
| 11 | Payment | Direct debit from the customer's reference account |
| 12 | Reporting | A statement for every executed transaction; for savings plans at least every half year |
| 13 | Records | Electronic communication on orders is recorded and kept for at least five years. This also applies when an authorised representative acts for the customer |

Two observations (own assessment):

- The customer receives a large amount of text: four pages of pre-contractual information and
  twenty pages of information on the institution, plus terms, price list and the inducement
  disclosure. This is written for a human who will hardly read it, and it is exactly what an
  agent can read completely.
- The legal structure already fits an agent-prepared process: the application is an offer, the
  provider accepts after its checks. And the terms already know a representative acting for the
  customer, today a person.

## Comparison across providers

| | Union Investment | Deka (via Sparkasse) | ING | Scalable Capital | Trade Republic |
| --- | --- | --- | --- | --- | --- |
| Identification | eID or video (children's depot); via the partner bank otherwise | eID or video | eID, video, post office | eID, video, post office | Video or photo procedure (not verified) |
| Confirmation of the contract | Signed application, accepted with the depot number | TAN in online banking | — | — | — |
| Check for non-advised orders | None in online banking, target-market check only | Appropriateness check | (not verified) | (not verified) | (not verified) |
| Stated duration | Children's depot "sofort aufrufbar" | "Sie erhalten sofort die Depotnummer" | (not verified) | "bis zu 3 Bankarbeitstage" | "in weniger als 10 Minuten" (not verified) |
| Prerequisite | Relationship with a cooperative bank | Activated online banking at a Sparkasse | — | — | EU mobile number, SEPA account (not verified) |
| Special features | Second guardian completes by e-mail link; birth certificate upload | Every depot has an intermediary bank | Reference number by e-mail, then identification | Data passed to the identification step automatically | Tax ID within 90 days (not verified) |

## Roles

| Role | Task |
| --- | --- |
| Customer | Provides data, identifies, declares, signs |
| Legal guardians | For minors: both act and identify |
| Partner bank, advisor | Introduces the customer, advises, is recorded as intermediary, receives commission |
| Fondsgesellschaft | Product, brand, digital channels |
| Depot-keeping entity | Keeps the depot, concludes the contract, carries the identification and record-keeping duties |
| Identification provider | Carries out video, eID or post office identification |
| Compliance, Geldwäschebeauftragte:r | Rules, decisions on PEP and sanctions hits |
| Supervisor (BaFin) | Licence and supervision |
| Tax authority | Receives reports; validates tax data |
| Bank of the reference account | Executes direct debits and payouts |

## Regulatory requirements

| Area | Requirement | Consequence in the process |
| --- | --- | --- |
| Anti-money-laundering (GwG) | Identify the customer, verify the identity, clarify PEP status and beneficial owner, keep records | Steps 2, 4, 5, 9 |
| Tax (§ 154 AO, CRS, FATCA) | Know who may dispose of the depot; collect tax ID and tax residency | Step 3 |
| Investor protection (WpHG) | Appropriateness or suitability check, cost information before the transaction, disclosure of inducements, record keeping | Steps 6, 7, 11 |
| Product information (PRIIPs) | Basisinformationsblatt before the transaction | Step 7 |
| Consumer law | Information for distance contracts; 14 days right of withdrawal for the depot contract, none for single fund transactions | Steps 7, 8 |
| Fund law (KAGB) | Conduct rules of the WpHG apply to ancillary services of a fund company | Steps 6, 7, 11 |
| Data protection (DSGVO) | Purpose limitation and minimisation of personal data | All steps |
| IT security (DORA) | Secure authentication, control of third-party ICT providers | Steps 5, 10 |

Changes ahead (see [06](design/06-identity-and-authorization.md)): German EUDI Wallet from
02.01.2027, EU Anti-Money-Laundering Regulation from 10.07.2027.

## Friction points

| # | Friction | Evidence |
| --- | --- | --- |
| 1 | **No direct path.** The fund company's own website does not open a depot for an adult | Deka: Sparkasse search; Union: opening at a cooperative bank |
| 2 | **Prerequisites outside the process.** An existing bank relationship or activated online banking is required | Deka via Sparkasse |
| 3 | **Media breaks.** Identification runs in a separate app or at a separate provider; codes arrive by e-mail, letter or bank transfer | ING reference number by e-mail; Union activation code by letter or 1-cent transfer |
| 4 | **Waiting times.** From "immediately" to several banking days | Scalable: up to 3 banking days |
| 5 | **Identification is repeated at every provider.** Nothing is reused | (own assessment) |
| 6 | **Declarations are typed in by hand.** Tax ID, tax residency and experience are in no document the customer can present | Tax ID required at opening (Deka, Union children's depot) |
| 7 | **Cases with several persons.** A children's depot needs both guardians and a birth certificate | Union children's depot |
| 8 | **Conditions are spread over several documents for human readers.** Terms, price list and inducements are separate PDFs | Deka: three separate documents |
| 9 | **Different rules for the same product.** One provider checks appropriateness, the other does not | Union versus Deka |
| 10 | **Price depends on the channel.** | Union children's depot: online without front load and depot fee, branch with fees |

## What an agent can do in this process today

| Step | Possible for an agent today | Why not |
| --- | --- | --- |
| Find and compare providers | Partly | Conditions are in web pages and PDFs, not in structured data; no proof that a page belongs to a licensed provider |
| Fill in the application | Only by operating web forms like a human | No interface; agent vendors advise against use on financial sites |
| Identification | No | Bound to the person and to a live procedure |
| Declarations | No | Must come from the customer |
| Contract | No | Signature or TAN of the customer |
| Order after opening | Only at providers with an agent interface | Scalable Capital offers one for existing customers; orders are approved in its app |

(own assessment) The process was built for a human at a screen or a desk. For agents four things
are missing:

1. Offers and conditions a machine can read and attribute.
2. A way to verify the provider.
3. A way for the customer to delegate authority with proof.
4. A process interface that tells the agent what comes next and when a human is needed.

These four gaps are the subject of the target concept, see [03](design/03-agent-interfaces.md),
[07](design/07-provider-trust.md), [06](design/06-identity-and-authorization.md) and
[05](design/05-human-intervention.md).

## Sources

- Union Investment, terms and special conditions (05.26): https://cdn.dam.union-investment.de/429052_agb_sonderbedingungen.pdf
- UnionDepot: https://www.union-investment.de/fonds_depot/uniondepot
- Union Investment, depot for children: https://kidstarter.union-investment.de/
- DekaBank Depot terms (01.26): https://www.deka.de/mms/DekaBank_Depot_AGB.pdf
- DekaBank Depot, inducements: https://mmscache.deka.de/1-632_DekaBank_Depot_Zuwendungen.pdf
- DekaBank Depot, pre-contractual information for distance contracts: https://mmscache.deka.de/Merkblatt_Verbraucherinformation_fuer_mediale_Depoteroeffnung.pdf
- DekaBank Depot, information on the institution: https://mmscache.deka.de/DekaBank_Depot_Institutsinfo.pdf
- Berliner Sparkasse on the DekaBank Depot: https://www.berliner-sparkasse.de/de/home/privatkunden/deka-investments/dekabank-depot.html
- Deka, open a depot: https://www.deka.de/privatkunden/dekabank-depot/depot-eroeffnen
- Deka, frequent questions: https://www.deka.de/privatkunden/service-und-wissen/online-services/haeufige-fragen
- Sparkasse on the DekaBank Depot: https://www.sparkasse.de/pk/produkte/sparen-und-anlegen/geld-anlegen/depot/deka-bank-depot.html
- ING, identification: https://www.ing.de/hilfe/log-in/legitimation/
- Scalable Capital, identification: https://help.scalable.capital/er%C3%B6ffnungsprozess-09f032ac/wie-l%C3%A4uft-die-identifizierung-ab-7745a93d
- Trade Republic, support: https://support.traderepublic.com/de-de/717
- § 12 GwG: https://www.gesetze-im-internet.de/gwg_2017/__12.html
- § 154 AO: https://www.gesetze-im-internet.de/ao_1977/__154.html
- § 63 WpHG: https://www.gesetze-im-internet.de/wphg/__63.html
- § 5 KAGB: https://www.gesetze-im-internet.de/kagb/__5.html
