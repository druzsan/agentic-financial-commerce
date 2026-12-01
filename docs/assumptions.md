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
| A-09 | Partner banks keep receiving commissions for assigned customers and deliver service in return | Basis of the answer to the channel conflict | Pricing and channel strategy must be renegotiated |
