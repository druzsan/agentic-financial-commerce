# 09 — Business questions: partner banks and payments to agent providers

Status: draft for review · Related decision: D-16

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

| Option | Effect on partner banks | Risk |
| --- | --- | --- |
| A **Cheaper direct agent channel** | Customers bypass the banks | Open conflict. Precedent: Allianz closed its cheaper direct brand in 2009 after resistance of its agents |
| B **Home-bank attribution with the same price** | Every agent-originated customer is assigned to a partner bank, which receives the commission | Commission needs a real service in return (own reading of § 70 WpHG) |
| C **Gateway as a shared platform of the network** | Partner banks appear with their own brand; the Fondsgesellschaft operates the technology | Higher coordination effort, slower start |
| D **Separate brand for the agent channel** | Banks are not visibly bypassed | Brand dilution; conflict only hidden |

**Proposal: B now, C as the target.**

- Every case carries a partner bank assignment: existing relationship of the customer, otherwise
  the customer's choice, otherwise regional allocation.
- The partner bank earns its commission through a defined service: it is the destination of
  advisor hand-offs and of service requests of these customers.
- Precedent in the client's own world: Deka's robo-advisor forwards or assigns customers to their
  Sparkasse.

What would overturn this: a ban on inducements for non-advised sales (was part of the original
Commission proposal, later dropped), or partner banks unable to deliver the service that
justifies the commission.

### A harder question behind it

Agents compare costs without sympathy. A front load of several percent is difficult to defend
against a low-cost ETF at a neo-broker. The agent channel therefore puts pressure on the pricing
model itself, not only on the channel. Possible answers (share classes without front load for the
agent channel, a service fee instead of commission) reopen the conflict with the banks. This is a
strategic decision of the client. This work names it and does not solve it.

## Question 2: paying the agent provider

| Option | Classification (own reading) | Assessment |
| --- | --- | --- |
| A **No payment** | — | Matches the market today: OpenAI charges no fee on purchases; brokers expose their connectors for free |
| B **Fee per lead, without product steering** | Closest to a Tippgeber; boundary contested | Analogy: comparison portals are paid per conclusion. Acceptable only if disclosed and neutral |
| C **Commission per transaction or on holdings** | Inducement; the recipient brokers or advises and needs a licence | Destroys the premise that the agent works for the customer |
| D **The customer pays for the agent** | No inducement | Cleanest alignment; outside our control |

**Proposal: design for A, tolerate B at most, exclude C.**

- **Trust:** the value of an agent channel is that the agent acts for the customer. A provider
  that pays for being recommended undermines exactly that.
- **Regulation:** an agent that selects a fund from the user's context and submits the order is
  more than a tipster, see [02](02-advice-boundary.md). Payments would have to be disclosed and
  justified by both sides.
- **Strategy:** comparison portals show the lock-in. About 90 % of their revenue comes from
  provider commissions (S). Paying for visibility creates a gatekeeper.

Without payment, the Fondsgesellschaft competes for agent attention through the quality of its
data: complete, current, signed and verifiable. See [03](03-agent-interfaces.md).

What would overturn this: agent platforms introduce paid placement as the only way to be listed.
Then B with full disclosure is the fallback.

## Regulatory watchlist

- Retail Investment Strategy: new vote pending, no date.
- ESMA Common Supervisory Action 2027 on AI in investment services (chatbots, assistants,
  third-party AI tools).
- No statement of BaFin or ESMA specific to AI agents found so far.

## Prototype

- A case carries `partner_bank_id`; the advisor hand-off creates a lead for that bank.
- No payment flow to agent providers.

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
