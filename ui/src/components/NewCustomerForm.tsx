import { useState, type FormEvent } from 'react'
import { wallet } from '../api.ts'
import { PRODUCT_CLASSES } from '../labels.ts'

const EMPTY = {
  given_name: '',
  family_name: '',
  birth_date: '1990-01-01',
  us_tax_resident: false,
  politically_exposed: false,
  experienced_with: ['index_fund'],
}

/**
 * Adds a customer of one's own to the demo. What is entered here decides which path the
 * provider's rules take: a minor or a US tax resident is rejected, a politically exposed
 * person goes to the back office, missing experience leads to a warning.
 */
export function NewCustomerForm({ onCreated }: { onCreated: (customerId: string) => void }) {
  const [person, setPerson] = useState(EMPTY)
  const [problem, setProblem] = useState<string | null>(null)
  const change = (changes: Partial<typeof EMPTY>) => setPerson({ ...person, ...changes })

  const submit = (event: FormEvent) => {
    event.preventDefault()
    wallet.addCustomer(person).then(
      (created) => {
        setPerson(EMPTY)
        setProblem(null)
        onCreated(created.id)
      },
      (failure: Error) => setProblem(failure.message),
    )
  }

  return (
    <section className="card">
      <h3>Neue Person anlegen</h3>
      <form className="mandate wide" onSubmit={submit}>
        <label>
          Vorname
          <input
            required
            value={person.given_name}
            onChange={(event) => change({ given_name: event.target.value })}
          />
        </label>
        <label>
          Nachname
          <input
            required
            value={person.family_name}
            onChange={(event) => change({ family_name: event.target.value })}
          />
        </label>
        <label>
          Geburtsdatum
          <input
            required
            type="date"
            value={person.birth_date}
            onChange={(event) => change({ birth_date: event.target.value })}
          />
        </label>
        <label>
          <input
            type="checkbox"
            checked={person.us_tax_resident}
            onChange={(event) => change({ us_tax_resident: event.target.checked })}
          />
          auch in den USA steuerlich ansässig
        </label>
        <label>
          <input
            type="checkbox"
            checked={person.politically_exposed}
            onChange={(event) => change({ politically_exposed: event.target.checked })}
          />
          politisch exponiert
        </label>
        <fieldset>
          <legend>Kenntnisse und Erfahrungen mit</legend>
          {Object.entries(PRODUCT_CLASSES).map(([code, name]) => (
            <label key={code}>
              <input
                type="checkbox"
                checked={person.experienced_with.includes(code)}
                onChange={() =>
                  change({
                    experienced_with: person.experienced_with.includes(code)
                      ? person.experienced_with.filter((other) => other !== code)
                      : [...person.experienced_with, code],
                  })
                }
              />
              {name}
            </label>
          ))}
        </fieldset>
        <button type="submit">Anlegen und Kundenprofil unterschreiben</button>
        {problem && <p className="problem">{problem}</p>}
      </form>
    </section>
  )
}
