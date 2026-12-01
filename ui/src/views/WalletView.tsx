import { useState, type FormEvent } from 'react'
import { agent, wallet } from '../api.ts'
import { Status } from '../components/Blocks.tsx'
import { NewCustomerForm } from '../components/NewCustomerForm.tsx'
import { day, euro, moment } from '../format.ts'
import { OPERATIONS, PRODUCT_CLASSES, operationName, productClassName } from '../labels.ts'
import { usePolling } from '../usePolling.ts'

const toggled = (values: string[], value: string) =>
  values.includes(value) ? values.filter((other) => other !== value) : [...values, value]

/** The customer's wallet: what it holds, what the agent may do, what needs a decision. */
interface Props {
  customer: string
  onNewCustomer: (customerId: string) => void
}

export function WalletView({ customer, onNewCustomer }: Props) {
  const { data, error, refresh } = usePolling(`wallet:${customer}`, async () => ({
    holdings: await wallet.holdings(customer),
    mandates: await wallet.mandates(customer),
    requests: await wallet.requests(customer),
    notifications: await wallet.notifications(customer),
  }))

  const [operations, setOperations] = useState(['open_depot', 'buy'])
  const [classes, setClasses] = useState(['index_fund'])
  const [perOrder, setPerOrder] = useState('500')
  const [total, setTotal] = useState('1000')
  const [days, setDays] = useState(30)
  const [problem, setProblem] = useState<string | null>(null)

  const act = (action: () => Promise<unknown>) =>
    action()
      .then(() => setProblem(null))
      .catch((failure: Error) => setProblem(failure.message))
      .finally(() => void refresh())

  const issue = (event: FormEvent) => {
    event.preventDefault()
    void act(async () =>
      wallet.issue(customer, {
        agent_key: (await agent.info()).public_key,
        operations,
        product_classes: classes,
        max_per_order: perOrder,
        max_total: total,
        valid_days: days,
      }),
    )
  }

  if (error) return <p className="problem">Die Wallet ist nicht erreichbar: {error}</p>
  if (!data) return <p className="hint">Lädt …</p>
  const { identity, profile } = data.holdings
  const pending = data.requests.filter((request) => request.status === 'pending')

  return (
    <div className="columns">
      <div>
        <section className="card">
          <h3>Freigaben</h3>
          {pending.length === 0 && <p className="muted">Keine offenen Anfragen.</p>}
          {pending.map((request) => (
            <div key={request.id} className="request">
              <div className="muted">Anfrage von</div>
              <strong>{request.provider_name}</strong>
              <p>{request.summary}</p>
              <ul>
                {request.reasons.map((reason) => (
                  <li key={reason}>{reason}</li>
                ))}
              </ul>
              <div className="actions">
                <button onClick={() => void act(() => wallet.approve(request.id))}>Freigeben</button>
                <button className="quiet" onClick={() => void act(() => wallet.decline(request.id))}>
                  Ablehnen
                </button>
              </div>
            </div>
          ))}
          {problem && <p className="problem">{problem}</p>}
        </section>

        <section className="card">
          <h3>Benachrichtigungen</h3>
          {data.notifications.length === 0 && <p className="muted">Noch keine.</p>}
          <ul className="plain">
            {[...data.notifications].reverse().map((note, index) => (
              <li key={index} className="notification">
                <div className="muted">
                  {note.provider_name} · {moment(note.at)}
                </div>
                {note.message}
              </li>
            ))}
          </ul>
        </section>
      </div>

      <div>
        <section className="card">
          <h3>Mandat für den Agenten</h3>
          <form className="mandate" onSubmit={issue}>
            <fieldset>
              <legend>Der Agent darf</legend>
              {Object.entries(OPERATIONS).map(([code, name]) => (
                <label key={code}>
                  <input
                    type="checkbox"
                    checked={operations.includes(code)}
                    onChange={() => setOperations(toggled(operations, code))}
                  />
                  {name}
                </label>
              ))}
            </fieldset>
            <fieldset>
              <legend>Für diese Produktklassen</legend>
              {Object.entries(PRODUCT_CLASSES).map(([code, name]) => (
                <label key={code}>
                  <input
                    type="checkbox"
                    checked={classes.includes(code)}
                    onChange={() => setClasses(toggled(classes, code))}
                  />
                  {name}
                </label>
              ))}
            </fieldset>
            <label>
              Höchstbetrag je Auftrag in €
              <input value={perOrder} onChange={(e) => setPerOrder(e.target.value)} inputMode="decimal" />
            </label>
            <label>
              Gesamtbudget in €
              <input value={total} onChange={(e) => setTotal(e.target.value)} inputMode="decimal" />
            </label>
            <label>
              Gültig für Tage
              <input type="number" min={1} value={days} onChange={(e) => setDays(Number(e.target.value))} />
            </label>
            <p className="muted">
              Mit dem Mandat gibt die Wallet Identitätsdaten und Kundenprofil an geprüfte Anbieter
              frei, wenn der Agent dort ein Depot eröffnet.
            </p>
            <button type="submit">Mandat unterschreiben</button>
          </form>
        </section>

        <section className="card">
          <h3>Erteilte Mandate</h3>
          {data.mandates.length === 0 && <p className="muted">Noch keines.</p>}
          {[...data.mandates].reverse().map(({ mandate, revoked }) => (
            <div key={mandate.id} className="request">
              <Status tone={revoked ? 'bad' : 'good'}>{revoked ? 'Widerrufen' : 'Gültig'}</Status>
              <div>{mandate.operations.map(operationName).join(', ')}</div>
              <div>{mandate.product_classes.map(productClassName).join(', ')}</div>
              <div>
                höchstens {euro(mandate.max_per_order)} je Auftrag, {euro(mandate.max_total)} gesamt
              </div>
              <div className="muted">gültig bis {day(mandate.valid_until)}</div>
              {!revoked && (
                <button className="quiet" onClick={() => void act(() => wallet.revoke(mandate.id))}>
                  Widerrufen
                </button>
              )}
            </div>
          ))}
        </section>
      </div>

      <div>
        <section className="card">
          <h3>Identitätsdaten</h3>
          <p className="muted">Vom Staat ausgestellt.</p>
          <dl>
            <dt>Name</dt>
            <dd>
              {identity.given_name} {identity.family_name}
            </dd>
            <dt>Geburtsdatum</dt>
            <dd>{day(identity.birth_date)}</dd>
            <dt>Staatsangehörigkeit</dt>
            <dd>{identity.nationality}</dd>
            <dt>Anschrift</dt>
            <dd>{identity.address}</dd>
          </dl>
        </section>
        <section className="card">
          <h3>Kundenprofil</h3>
          <p className="muted">
            Vom Kunden selbst erklärt und am {day(profile.signed_at)} unterschrieben.
          </p>
          <dl>
            <dt>Steuer-ID</dt>
            <dd>{profile.tax_id}</dd>
            <dt>Steuerlich ansässig in</dt>
            <dd>{profile.tax_residencies.join(', ')}</dd>
            <dt>Politisch exponiert</dt>
            <dd>{profile.pep_self_declared ? 'ja' : 'nein'}</dd>
            <dt>Handelt auf eigene Rechnung</dt>
            <dd>{profile.own_account ? 'ja' : 'nein'}</dd>
            <dt>Kenntnisse und Erfahrungen</dt>
            <dd>{profile.experienced_with.map(productClassName).join(', ') || 'keine'}</dd>
            <dt>Referenzkonto</dt>
            <dd>{profile.reference_iban}</dd>
          </dl>
        </section>
        <NewCustomerForm onCreated={onNewCustomer} />
      </div>
    </div>
  )
}
