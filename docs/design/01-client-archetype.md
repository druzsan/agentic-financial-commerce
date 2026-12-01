# 01 — Client archetype: Union Investment and Deka

Status: draft for review · Related decision: D-01

Facts are as of 2026-12-01 from the providers' own terms and web pages. "Not verified" means no
primary source was found. A fuller description of today's opening process belongs to the
Ist-Analyse.

## Question

The task describes "eine große deutsche Fondsgesellschaft" with depots, an own website and app,
and cooperating branch banks. Which real companies serve as reference, and what do their depots
actually offer?

## The two references

| | Union Investment | Deka |
| --- | --- | --- |
| Network | Volksbanken and Raiffeisenbanken | Sparkassen |
| Depot | UnionDepot | DekaBank Depot |
| Depot-keeping entity | Union Investment Service Bank AG | DekaBank Deutsche Girozentrale |
| Own funds | Yes | Yes |
| Funds of other companies | Yes, at a higher depot fee | Yes, about 1,000 funds of Deka and partners |
| ETFs | Only in the UnionDepot Komfort, which needs an agreement with a cooperative bank | Yes, Deka ETFs (including an MSCI World ETF) and ETFs of other companies |
| Single stocks | No | No |
| Exchange brokerage | At the partner banks | At a sister broker |
| Checks for non-advised orders | Execution only: no appropriateness check in online banking, target-market check only | Appropriateness check |

Not verified: which specific third-party ETFs (for example of iShares or Xtrackers) are eligible
in either depot.

## How the depot is opened today

| | Union Investment | Deka |
| --- | --- | --- |
| Adult customer | At a cooperative bank; no direct online opening found | At a Sparkasse, in the branch or in its online banking |
| Direct online opening | Only the depot for children: data entry, eID or VideoIdent for all guardians, depot available immediately | None on the company's own website; the button leads to a Sparkasse search |
| Online steps via the bank | — | Form in online banking, eID or video identification, confirmation by TAN, depot number immediately |
| Required data found | Tax ID, IBAN, ID documents | Tax ID, reference account |

## Relation to the partner banks

| | Union Investment | Deka |
| --- | --- | --- |
| Assignment | Banks are "Vertriebspartner" that introduce customers | Every depot has an intermediary bank; the customer can change it |
| Front load | Not verified | "In der Regel 95 %" go to the Sparkasse |
| Ongoing commission | Not verified | Passed on completely for Deka funds, partly for others; 0.2–1.3 % p.a. for equity funds |
| Price difference by channel | Online depot for children without front load and depot fee, branch with fees | Not found |

## What this means for the case

1. **The depot is a fund depot, not a broker.** Funds and ETFs, no single stocks. The scenario
   "buy a specific product" uses a fund or ETF from the provider's eligible list.
2. **Neither reference has a real direct channel for adults.** Even the "own website" leads to a
   partner bank. The task states "Vertrieb über eigene Website/App"; we keep this as a premise of
   the case and record it as an assumption.
3. **Assignment to a partner bank already exists as a mechanism** (Deka). It is the natural
   answer to the channel conflict, see [09](09-business-model.md).
4. **The two references differ on the appropriateness check.** We run it in the agent channel,
   see [06](06-identity-and-authorization.md).

## Fictional client for concept and prototype

A fund company in the style of both references:

- Own depot-keeping entity within the group.
- Fund depot with own funds and index products (MSCI World, MSCI Emerging Markets) of several
  issuers, without extra depot fee for third-party products.
- Own digital channel for adults, plus a network of partner banks with customer assignment.

The prototype contains two such companies, so that an agent can compare them: Blau Invest
(modelled on Union Investment) and Rot Invest (modelled on Deka). A third provider, Grau Broker,
stands for a neo-broker that offers index products only, see [10](10-prototype-scope.md).

## Sources

- Union Investment, terms and special conditions (05.26): https://cdn.dam.union-investment.de/429052_agb_sonderbedingungen.pdf
- UnionDepot: https://www.union-investment.de/fonds_depot/uniondepot
- Union Investment, depot for children: https://kidstarter.union-investment.de/
- DekaBank Depot terms (01.26): https://www.deka.de/mms/DekaBank_Depot_AGB.pdf
- DekaBank Depot, inducements: https://mmscache.deka.de/1-632_DekaBank_Depot_Zuwendungen.pdf
- DekaBank Depot, consumer information for online opening: https://mmscache.deka.de/Merkblatt_Verbraucherinformation_fuer_mediale_Depoteroeffnung.pdf
- Deka, open a depot: https://www.deka.de/privatkunden/dekabank-depot/depot-eroeffnen
- Sparkasse on the DekaBank Depot: https://www.sparkasse.de/pk/produkte/sparen-und-anlegen/geld-anlegen/depot/deka-bank-depot.html
