# Assumptions

Assumptions the concept and the prototype rest on. Each one is a point where a real project would
ask the client first.

| ID | Assumption | Why it is needed | If it is wrong |
| --- | --- | --- | --- |
| A-01 | The client runs an own digital channel for adult customers, as stated in the task | Both real references route adults to partner banks | The agent channel becomes a shared platform of the bank network from the start |
| A-02 | A group entity keeps the depots and is the party obliged to identify the customer | Determines who must perform the checks | Duties are split between Fondsgesellschaft and a third-party bank; more integration |
| A-03 | The depot holds funds and ETFs, no single stocks | Matches both references; keeps order logic simple | Order service needs exchange trading features |
| A-04 | The agent channel is non-advised | Keeps the Fondsgesellschaft out of the adviser role | Suitability assessment has to be built into the channel |
| A-05 | Customers in scope: adult natural persons, tax resident in Germany only, acting on their own account | The common case; everything else is rejected or reviewed manually | More rules and document types |
| A-06 | The German EUDI Wallet offers identification from 2027 and signatures some time before 2030 | Anchor of the target picture | eID and confirmation in the provider app remain the anchor |
| A-07 | Customer agents can use third-party MCP servers | Basis of the interface decision | Another adapter becomes the first one |
| A-08 | The existing landscape offers interfaces for depot creation, orders, screening and partner assignment | Needed by the integration layer | Integration effort dominates the roadmap |
| A-09 | Every customer can be assigned to a partner bank | Needed by most options for the channel conflict and by the advisor hand-off | Hand-off goes to an advisory unit of the Fondsgesellschaft |
| A-10 | By 2030 the relying-party register of the wallet ecosystem also serves as trust anchor for agent endpoints | Basis of provider verification in the prototype | Layered verification of today remains; more effort on the agent side |
| A-11 | By 2030 the wallet supports mandates for software agents, a customer-signed profile and data release under a mandate; supervisors accept this for identification and contract | Basis of the delegation design and of the demo | Mandate covers orders only; the opening needs one bundled approval by the customer |
| A-12 | Providers that offer the portfolio simulation answer it in a common schema | Makes results comparable across providers | Agents normalise the answers themselves |
| A-13 | By 2030 an agent that proposes products or transmits orders as a service is operated under a licence, or the legal role of such agents is clarified | The demo agent proposes on the basis of provider data and passes on orders | Agents execute explicit instructions only; providers accept orders only from operators with a clarified status. The mechanism of the provider side is unaffected |
| A-14 | Pre-contractual and cost information delivered to the customer's wallet before contract and order counts as provided in good time, also when an agent acts shortly afterwards | Basis of opening and buying without a further approval | The first order in a product needs one acknowledgement by the customer; a parameter of the rules |
