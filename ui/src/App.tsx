import { useCallback, useEffect, useState } from 'react'
import { wallet } from './api.ts'
import { PROVIDERS } from './config.ts'
import type { Customer } from './types.ts'
import { AgentView } from './views/AgentView.tsx'
import { AuditView } from './views/AuditView.tsx'
import { BackofficeView } from './views/BackofficeView.tsx'
import { PersonsView } from './views/PersonsView.tsx'
import { WalletView } from './views/WalletView.tsx'

type View = 'agent' | 'wallet' | 'persons' | 'backoffice' | 'audit'

// Two sides of the same process: what the customer sees and what the provider sees.
const SIDES: { name: string; views: { id: View; name: string }[] }[] = [
  {
    name: 'Kundenseite',
    views: [
      { id: 'agent', name: 'Kundenagent' },
      { id: 'wallet', name: 'Wallet' },
      { id: 'persons', name: 'Personen' },
    ],
  },
  {
    name: 'Anbieterseite',
    views: [
      { id: 'backoffice', name: 'Backoffice' },
      { id: 'audit', name: 'Audit-Protokoll' },
    ],
  },
]

export default function App() {
  const [view, setView] = useState<View>('agent')
  const [customers, setCustomers] = useState<Customer[]>([])
  const [customer, setCustomer] = useState('anna')
  /** Which chat each customer has open; a customer without an entry starts a new one. */
  const [openChats, setOpenChats] = useState<Record<string, string | null>>({})
  const [providerId, setProviderId] = useState(PROVIDERS[0].id)
  const [auditSubject, setAuditSubject] = useState('security')

  useEffect(() => {
    wallet.customers().then(setCustomers, () => setCustomers([]))
  }, [customer])

  const openChat = useCallback(
    (chatId: string | null) => setOpenChats((all) => ({ ...all, [customer]: chatId })),
    [customer],
  )

  const provider = PROVIDERS.find((candidate) => candidate.id === providerId)!
  const onProviderSide = view === 'backoffice' || view === 'audit'

  return (
    <>
      <header>
        <h1>Agentic Commerce: Depoteröffnung 2030</h1>
        <nav>
          {SIDES.map((side) => (
            <div key={side.name} className="side">
              <span className="side-name">{side.name}</span>
              {side.views.map((item) => (
                <button
                  key={item.id}
                  className={view === item.id ? 'tab active' : 'tab'}
                  onClick={() => setView(item.id)}
                >
                  {item.name}
                </button>
              ))}
            </div>
          ))}
        </nav>

        {onProviderSide ? (
          <div className="context" role="group" aria-label="Anbieter">
            {PROVIDERS.map((candidate) => (
              <button
                key={candidate.id}
                className={candidate.id === providerId ? 'tab active' : 'tab'}
                onClick={() => {
                  setProviderId(candidate.id)
                  setAuditSubject('security')
                }}
              >
                <span className="dot" style={{ background: candidate.colour }} />
                {candidate.name}
              </button>
            ))}
          </div>
        ) : (
          <label className="context">
            Kunde
            <select value={customer} onChange={(event) => setCustomer(event.target.value)}>
              {customers.map((person) => (
                <option key={person.id} value={person.id}>
                  {person.name}
                </option>
              ))}
            </select>
          </label>
        )}
      </header>

      <main>
        {view === 'agent' && (
          <AgentView customer={customer} chatId={openChats[customer] ?? null} onChat={openChat} />
        )}
        {view === 'wallet' && <WalletView customer={customer} />}
        {view === 'persons' && (
          <PersonsView customers={customers} customer={customer} onCustomer={setCustomer} />
        )}
        {view === 'backoffice' && (
          <BackofficeView
            provider={provider}
            onAudit={(caseId) => {
              setAuditSubject(caseId)
              setView('audit')
            }}
          />
        )}
        {view === 'audit' && (
          <AuditView provider={provider} subject={auditSubject} onSubject={setAuditSubject} />
        )}
      </main>
    </>
  )
}
