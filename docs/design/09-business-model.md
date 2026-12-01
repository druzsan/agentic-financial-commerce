# 09 — Business questions: partner banks and payments to agent providers

Status: analysis, no decision · Related entry: D-16

This document analyses two business questions the agent channel raises. It lays out options and
their consequences and deliberately recommends none: both are strategic decisions of the client.

Figures and legal statements are as of 2026-12-01 and serve orientation. Items marked (S) come
from secondary sources, items marked (own reading) are interpretation and need confirmation by
compliance before they are presented as fact.

## Questions

1. Partner banks are paid for distribution. What happens to this relationship when agents open
   depots directly?
2. Should the company that provides the customer's agent be paid when a product is chosen?

## Today's money flow

- Partner banks receive the front load (Ausgabeaufschlag) and an ongoing commission on the
  holdings (Bestandsprovision).
- Order of magnitude: Union Investment reports about 1.7 bn € commission expenses for 2025, of
  which about 1.3 bn € volume-based. Deka reports about 1.9 bn € commission expenses in fund
  business for 2025.
- One published example of a Sparkasse: 3.61 % front load passed on completely, plus 0.42 % p.a.
  ongoing commission out of 1.25 % p.a. product costs.
- Legal basis: inducements (Zuwendungen) are allowed only if they improve the quality of the
  service for the customer, do not conflict with the customer's interest and are disclosed
  (§ 70 WpHG).
- The EU Retail Investment Strategy would have tightened this test. The European Parliament
  rejected the directive part on 12.11.2026; current rules continue, the outcome is open.

Distribution is therefore not a side topic. It is the economic backbone of the client's network.

## Question 1: channel conflict

| Option | Effect on partner banks | Consequences and risks |
| --- | --- | --- |
| A **Cheaper direct agent channel** | Customers bypass the banks | Open conflict. Precedent: Allianz closed its cheaper direct brand in 2009 after resistance of its agents |
| B **Assignment to a partner bank at the same price** | Every agent-originated customer is assigned to a bank, which receives the commission | Continuity with today's model; Deka's robo-advisor already assigns customers to their Sparkasse. The commission needs a real service in return (own reading of § 70 WpHG) |
| C **Gateway as a shared platform of the network** | Partner banks appear with their own brand; the Fondsgesellschaft operates the technology | No bypass at all; higher coordination effort and slower start |
| D **Separate brand for the agent channel** | Banks are not visibly bypassed | Brand dilution; the conflict is hidden, not solved |

Observations:

- Both reference companies already route their "direct" online opening through a partner bank.
  The real starting point is closer to B and C than the task text suggests.
- Agents compare costs without sympathy. A front load of several percent is difficult to defend
  against a low-cost ETF at a neo-broker. The agent channel puts pressure on the pricing model
  itself, not only on the channel.
- Possible reactions on the pricing side (share classes without front load, a service fee
  instead of commission) reopen the conflict with the banks.

## Question 2: paying the agent provider

| Option | Classification (own reading) | Consequences and risks |
| --- | --- | --- |
| A **No payment** | — | Matches the market today: OpenAI charges no fee on purchases; brokers expose their connectors for free. The provider competes through the quality of its data |
| B **Fee per lead, without product steering** | Closest to a Tippgeber; boundary contested | Analogy: comparison portals are paid per conclusion. Needs disclosure and neutrality |
| C **Commission per transaction or on holdings** | Inducement; the recipient brokers or advises and needs a licence | Conflicts with the premise that the agent works for the customer |
| D **The customer pays for the agent** | No inducement | Cleanest alignment of interests; outside the provider's control |

Observations:

- **Trust:** the value of an agent channel rests on the agent acting for the customer. Payments
  for recommendations weaken that.
- **Regulation:** an agent that selects a fund from the user's context and submits the order is
  more than a tipster, see [02](02-advice-boundary.md). Payments would have to be disclosed and
  justified by both sides.
- **Dependency:** comparison portals show the lock-in. About 90 % of their revenue comes from
  provider commissions (S). Where visibility is paid for, a gatekeeper emerges.
- **Market power:** if agent platforms make paid placement the only way to be listed, the
  provider has little choice.

## Regulatory watchlist

- Retail Investment Strategy: new vote pending, no date.
- ESMA Common Supervisory Action 2027 on AI in investment services (chatbots, assistants,
  third-party AI tools).
- No statement of BaFin or ESMA specific to AI agents found so far.

## What concept and prototype take from this

The technical design stays neutral towards these options:

- A case has a field for the partner bank, which every option except A needs. The prototype
  leaves it empty: assigning a customer to a bank needs the partner data of the client.
- The advisor hand-off would create a lead for that bank; it is an outcome of the policy engine
  that nothing produces yet, see [05](05-human-intervention.md).
- There is no payment flow to agent providers; adding one would not change the architecture.

## Sources

- Union Investment annual report 2025: https://cdn.dam.union-investment.de/1046512_UMH_Geschaeftsbericht_2025.pdf
- Deka annual report 2025: https://gb.deka.de/documents/DekaGruppe_Geschaeftsbericht_2025_DE_s.pdf
- Example cost statement of a Sparkasse: https://www.kasseler-Sparkasse.de/content/dam/myif/kasseler-spk/work/dokumente/pdf/allgemein/Kundeninformation_Wertpapiergeschaeft.pdf
- § 70 WpHG: https://www.gesetze-im-internet.de/wphg/__70.html
- Retail Investment Strategy, vote of 12.11.2026: https://www.williamfry.com/knowledge/parliament-rejects-ris-directive-backs-priips-amendment/
- BaFin Merkblatt Anlagevermittlung: https://www.bafin.de/SharedDocs/Veroeffentlichungen/DE/Merkblatt/mb_091204_tatbestand_anlagevermittlung.html
- Allianz24: https://versicherungsmonitor.de/2009/07/21/allianz-scheitert-im-internet/
- bevestor and Sparkassen: https://www.sparkasse.de/pk/produkte/sparen-und-anlegen/geld-anlegen/depot/bevestor.html
- OpenAI merchants: https://chatgpt.com/merchants
- Check24 depot comparison: https://depot.check24.de/
- Bundeskartellamt, sector inquiry comparison portals: https://www.bundeskartellamt.de/SharedDocs/Publikation/DE/Sektoruntersuchungen/Sektoruntersuchung_Vergleichsportale_Bericht.pdf
- ESMA supervisory action on AI: https://www.esma.europa.eu/press-news/esma-news/esma-and-national-authorities-examine-use-ai-investment-services
