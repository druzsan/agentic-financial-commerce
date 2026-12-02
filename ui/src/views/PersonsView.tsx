import { NewCustomerForm } from '../components/NewCustomerForm.tsx'
import type { Customer } from '../types.ts'

interface Props {
  customers: Customer[]
  customer: string
  onCustomer: (customerId: string) => void
}

/** Who the demo can be run as: the prepared persons, and persons of one's own. */
export function PersonsView({ customers, customer, onCustomer }: Props) {
  return (
    <div className="columns">
      <section className="card">
        <h3>Personen</h3>
        <p className="muted">
          Jede Person hat eine eigene Wallet und eigene Chats mit dem Agenten. Die vorbereiteten
          Personen führen auf verschiedene Wege durch den Prozess.
        </p>
        <ul className="plain">
          {customers.map((person) => (
            <li key={person.id} className="notification person">
              <span>{person.name}</span>
              {person.id === customer ? (
                <span className="muted">ausgewählt</span>
              ) : (
                <button className="quiet" onClick={() => onCustomer(person.id)}>
                  Auswählen
                </button>
              )}
            </li>
          ))}
        </ul>
      </section>
      <NewCustomerForm onCreated={onCustomer} />
    </div>
  )
}
