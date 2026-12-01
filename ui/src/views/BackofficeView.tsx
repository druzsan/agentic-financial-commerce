import { useState } from 'react'
import { backOffice } from '../api.ts'
import { Status } from '../components/Blocks.tsx'
import type { Provider } from '../config.ts'
import { day } from '../format.ts'
import { basisName, caseStatus, outcomeName } from '../labels.ts'
import { usePolling } from '../usePolling.ts'

interface Props {
  provider: Provider
  onAudit: (caseId: string) => void
}

/** What an employee of the provider sees: cases the rules could not decide alone. */
export function BackofficeView({ provider, onAudit }: Props) {
  const {
    data: cases,
    error,
    refresh,
  } = usePolling(`cases:${provider.id}`, () => backOffice.cases(provider))
  const [reviewer, setReviewer] = useState('m.keller')
  const [problem, setProblem] = useState<string | null>(null)

  const decide = (caseId: string, approved: boolean) =>
    backOffice
      .decide(provider, caseId, approved, reviewer)
      .then(() => setProblem(null))
      .catch((failure: Error) => setProblem(failure.message))
      .finally(() => void refresh())

  if (error) return <p className="problem">{provider.name} ist nicht erreichbar: {error}</p>
  if (!cases) return <p className="hint">Lädt …</p>
  const waiting = cases.filter((item) => item.status === 'in_review')

  return (
    <div className="stack">
      <section className="card">
        <h3>Fälle zur Prüfung</h3>
        <label className="inline">
          Bearbeiter
          <input value={reviewer} onChange={(event) => setReviewer(event.target.value)} />
        </label>
        {waiting.length === 0 && <p className="muted">Kein Fall wartet auf eine Entscheidung.</p>}
        {waiting.map((item) => (
          <div key={item.case_id} className="request">
            <strong>{item.customer_name}</strong>
            {item.birth_date && <span className="muted"> · geboren am {day(item.birth_date)}</span>}
            <table>
              <thead>
                <tr>
                  <th>Regel</th>
                  <th>Folge</th>
                  <th>Grundlage</th>
                </tr>
              </thead>
              <tbody>
                {item.findings.map((finding) => (
                  <tr key={finding.rule_id}>
                    <td>{finding.message}</td>
                    <td>{outcomeName(finding.outcome)}</td>
                    <td>
                      {basisName(finding.basis)}: {finding.reference}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="actions">
              <button onClick={() => void decide(item.case_id, true)}>Freigeben</button>
              <button className="quiet" onClick={() => void decide(item.case_id, false)}>
                Ablehnen
              </button>
              <button className="quiet" onClick={() => onAudit(item.case_id)}>
                Audit-Protokoll
              </button>
            </div>
          </div>
        ))}
        {problem && <p className="problem">{problem}</p>}
      </section>

      <section className="card">
        <h3>Alle Fälle</h3>
        {cases.length === 0 ? (
          <p className="muted">Noch kein Fall.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Fall</th>
                <th>Kunde</th>
                <th>Stand</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {[...cases].reverse().map((item) => (
                <tr key={item.case_id}>
                  <td>
                    <code>{item.case_id.slice(0, 8)}</code>
                  </td>
                  <td>{item.customer_name || <span className="muted">noch nicht identifiziert</span>}</td>
                  <td>
                    <Status
                      tone={
                        item.status === 'rejected' ? 'bad' : item.status === 'opened' ? 'good' : 'waiting'
                      }
                    >
                      {caseStatus(item.status)}
                    </Status>
                  </td>
                  <td>
                    <button className="quiet" onClick={() => onAudit(item.case_id)}>
                      Audit-Protokoll
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  )
}
