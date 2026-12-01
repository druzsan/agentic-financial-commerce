import { backOffice } from '../api.ts'
import { Status } from '../components/Blocks.tsx'
import type { Provider } from '../config.ts'
import { moment } from '../format.ts'
import { actorName, anyStatus, eventName, outcomeName } from '../labels.ts'
import { usePolling } from '../usePolling.ts'

/** Requests that were refused before they belonged to any case are recorded under this name. */
const SECURITY = 'security'

interface Props {
  provider: Provider
  subject: string
  onSubject: (subject: string) => void
}

/** One event's details as a sentence instead of raw data. */
function describe(data: Record<string, unknown>): string {
  const parts: string[] = []
  if (data.from && data.to) parts.push(`${anyStatus(String(data.from))} → ${anyStatus(String(data.to))}`)
  if (data.outcome) parts.push(`Ergebnis: ${outcomeName(String(data.outcome))}`)
  if (Array.isArray(data.rules) && data.rules.length) parts.push(`Regeln: ${data.rules.join(', ')}`)
  if (data.reviewer) parts.push(`Bearbeiter: ${String(data.reviewer)}`)
  if (data.reason) parts.push(`Grund: ${String(data.reason)}`)
  if (data.attempted) parts.push(`versucht: ${String(data.attempted)}`)
  if (data.depot_model) parts.push(`Depotmodell: ${String(data.depot_model)}`)
  if (data.order_id) parts.push(`Auftrag ${String(data.order_id).slice(0, 8)}`)
  return parts.join(' · ')
}

/** The record of everything that happened to a case, and whether the record is intact. */
export function AuditView({ provider, subject, onSubject }: Props) {
  const { data: cases } = usePolling(`cases:${provider.id}`, () => backOffice.cases(provider))
  const { data: trail, error } = usePolling(`audit:${provider.id}:${subject}`, () =>
    backOffice.audit(provider, subject),
  )

  if (error) return <p className="problem">{provider.name} ist nicht erreichbar: {error}</p>

  return (
    <section className="card">
      <h3>Audit-Protokoll</h3>
      <label className="inline">
        Vorgang
        <select value={subject} onChange={(event) => onSubject(event.target.value)}>
          <option value={SECURITY}>Abgewiesene Anfragen ohne Fall</option>
          {[...(cases ?? [])].reverse().map((item) => (
            <option key={item.case_id} value={item.case_id}>
              {item.case_id.slice(0, 8)} · {item.customer_name || 'noch nicht identifiziert'}
            </option>
          ))}
        </select>
      </label>

      {trail && (
        <>
          <p>
            <Status tone={trail.chain_intact ? 'good' : 'bad'}>
              {trail.chain_intact ? 'Hash-Kette unversehrt' : 'Hash-Kette beschädigt'}
            </Status>
            <span className="muted">
              {' '}
              Jeder Eintrag enthält den Hash seines Vorgängers. Eine nachträgliche Änderung wäre
              sichtbar.
            </span>
          </p>
          {trail.events.length === 0 ? (
            <p className="muted">Keine Einträge.</p>
          ) : (
            <table>
              <thead>
                <tr>
                  <th>Nr.</th>
                  <th>Zeit</th>
                  <th>Ereignis</th>
                  <th>Akteur</th>
                  <th>Einzelheiten</th>
                  <th>Hash</th>
                </tr>
              </thead>
              <tbody>
                {trail.events.map((event) => (
                  <tr key={event.sequence}>
                    <td>{event.sequence}</td>
                    <td>{moment(event.at)}</td>
                    <td>{eventName(event.type)}</td>
                    <td>{actorName(event.actor)}</td>
                    <td>{describe(event.data)}</td>
                    <td>
                      <code>{event.hash.slice(0, 10)}</code>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </section>
  )
}
