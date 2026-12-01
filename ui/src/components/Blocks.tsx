import { Fragment } from 'react'
import { euro, percent, whole } from '../format.ts'
import { caseStatus, orderStatus } from '../labels.ts'
import type {
  Block,
  CaseBlock,
  ComparisonBlock,
  OrderBlock,
  PortraitBlock,
  ProductCell,
  SimulationBlock,
  VerificationBlock,
} from '../types.ts'
import { SimulationChart } from './SimulationChart.tsx'

/** A provider's name with a dot in its colour. The text itself stays in the text colour. */
export function ProviderName({ name, colour }: { name: string; colour: string }) {
  return (
    <span className="provider-name">
      <span className="dot" style={{ background: colour }} />
      {name}
    </span>
  )
}

/** A state as icon plus words, so that it never depends on colour alone. */
export function Status({ tone, children }: { tone: 'good' | 'waiting' | 'bad'; children: string }) {
  const icon = { good: '✓', waiting: '…', bad: '✕' }[tone]
  return (
    <span className={`status ${tone}`}>
      <span aria-hidden="true">{icon}</span> {children}
    </span>
  )
}

function Verification({ block }: { block: VerificationBlock }) {
  return (
    <section className="card">
      <h3>Gefundene Anbieter, geprüft gegen das Register</h3>
      <ul className="plain">
        {block.items.map((item) => (
          <li key={item.endpoint} className="verification">
            <Status tone={item.trusted ? 'good' : 'bad'}>
              {item.trusted ? 'Geprüft' : 'Verworfen'}
            </Status>
            <div>
              <strong>{item.name}</strong>
              <div className="muted">{item.detail}</div>
              <code>{item.endpoint}</code>
            </div>
          </li>
        ))}
      </ul>
    </section>
  )
}

function Portraits({ block }: { block: PortraitBlock }) {
  return (
    <section className="card">
      <h3>Die Anbieter über sich</h3>
      <div className="portraits">
        {block.providers.map((provider) => (
          <div key={provider.name} className="portrait">
            <ProviderName name={provider.name} colour={provider.colour} />
            <blockquote>{provider.summary}</blockquote>
            <dl>
              {provider.facts.map((fact) => (
                <Fragment key={fact.label}>
                  <dt>{fact.label}</dt>
                  <dd>{fact.value}</dd>
                </Fragment>
              ))}
            </dl>
          </div>
        ))}
      </div>
      <p className="notice">Angaben der Anbieter, von ihnen signiert. Demodaten.</p>
    </section>
  )
}

function Product({ product }: { product: ProductCell }) {
  return (
    <div className="product">
      {product.name}
      <div className="muted">
        laufend {percent(product.ter)} · Kauf {percent(product.buy_cost)} · Verkauf{' '}
        {percent(product.sell_cost)}
        {product.fund_volume_million_eur &&
          ` · Fondsvolumen ${whole(Number(product.fund_volume_million_eur))} Mio. €`}
      </div>
    </div>
  )
}

function Comparison({ block }: { block: ComparisonBlock }) {
  return (
    <section className="card">
      <h3>Vergleich der Depots</h3>
      <table className="even">
        <thead>
          <tr>
            <th />
            {block.providers.map((provider) => (
              <th key={provider.name}>
                <ProviderName {...provider} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th>Depoteröffnung</th>
            {block.providers.map((p) => (
              <td key={p.name}>{euro(p.opening_fee)}</td>
            ))}
          </tr>
          <tr>
            <th>Depotführung pro Jahr</th>
            {block.providers.map((p) => (
              <td key={p.name}>{euro(p.yearly_fee)}</td>
            ))}
          </tr>
          {block.rows.map((row) => (
            <tr key={row.label}>
              <th>
                {row.label}
                {row.hint && <div className="muted">{row.hint}</div>}
              </th>
              {row.cells.map((products, column) => (
                <td key={block.providers[column].name}>
                  {products.length === 0 && <span className="muted">nicht im Angebot</span>}
                  {products.map((product) => (
                    <Product key={product.name} product={product} />
                  ))}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {block.left_out.map((entry) => (
        <p key={entry.name} className="notice">
          Nicht berücksichtigt: {entry.name} ({entry.reason}).
        </p>
      ))}
    </section>
  )
}

function Simulation({ block }: { block: SimulationBlock }) {
  const costs = block.entries.map((entry) =>
    entry.simulation
      ? Number(entry.simulation.costs.purchase) + Number(entry.simulation.costs.depot)
      : null,
  )
  const highestCost = Math.max(1, ...costs.map((cost) => cost ?? 0))
  const figure = (pick: (entry: NonNullable<SimulationBlock['entries'][0]['simulation']>) => string) =>
    block.entries.map((entry) => (
      <td key={entry.provider}>{entry.simulation ? euro(pick(entry.simulation)) : ''}</td>
    ))

  return (
    <section className="card">
      <h3>{block.title}</h3>
      <SimulationChart entries={block.entries} />

      <h4>Kaufkosten und Depotgebühren über die Laufzeit</h4>
      <div className="bars">
        {block.entries.map((entry, index) => {
          const cost = costs[index]
          return (
            <div key={entry.provider} className="bar-row">
              <ProviderName name={entry.provider} colour={entry.colour} />
              {cost === null ? (
                <span className="muted">nicht im Angebot</span>
              ) : (
                <div className="bar-track">
                  <div
                    className="bar"
                    title={`Kaufkosten ${euro(entry.simulation!.costs.purchase)} · Depotgebühren ${euro(entry.simulation!.costs.depot)}`}
                    style={{ width: `${(cost / highestCost) * 100}%`, background: entry.colour }}
                  />
                  <span className="bar-value">{euro(cost)}</span>
                </div>
              )}
            </div>
          )
        })}
      </div>

      <table className="even">
        <thead>
          <tr>
            <th />
            {block.entries.map((entry) => (
              <th key={entry.provider}>
                <ProviderName name={entry.provider} colour={entry.colour} />
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          <tr>
            <th>Produkt</th>
            {block.entries.map((entry) => (
              <td key={entry.provider}>
                {entry.product ?? <span className="muted">nicht im Angebot</span>}
              </td>
            ))}
          </tr>
          <tr>
            <th>Einzahlungen</th>
            {figure((s) => s.summary.contributions)}
          </tr>
          <tr>
            <th>Endwert</th>
            {figure((s) => s.summary.end_value)}
          </tr>
          <tr>
            <th>Kaufkosten</th>
            {figure((s) => s.costs.purchase)}
          </tr>
          <tr>
            <th>Depotgebühren</th>
            {figure((s) => s.costs.depot)}
          </tr>
          <tr className="total">
            <th>Ergebnis nach Kosten</th>
            {figure((s) => s.summary.result)}
          </tr>
        </tbody>
      </table>
      {block.notices.map((notice) => (
        <p key={notice} className="notice">
          {notice}
        </p>
      ))}
    </section>
  )
}

function Case({ block }: { block: CaseBlock }) {
  const tone = block.status === 'rejected' ? 'bad' : block.status === 'opened' ? 'good' : 'waiting'
  return (
    <section className="card compact">
      <ProviderName name={block.provider} colour={block.colour} />
      <Status tone={tone}>{caseStatus(block.status)}</Status>
      {block.depot_number && <div>Depotnummer {block.depot_number}</div>}
      {block.notes.map((note) => (
        <p key={note}>{note}</p>
      ))}
    </section>
  )
}

function Order({ block }: { block: OrderBlock }) {
  const tone =
    block.status === 'executed' ? 'good' : block.status === 'awaiting_customer' ? 'waiting' : 'bad'
  return (
    <section className="card compact">
      <ProviderName name={block.provider} colour={block.colour} />
      <div>
        <strong>
          {block.side === 'buy' ? 'Kauf' : 'Verkauf'} über {euro(block.amount)}
        </strong>
        : {block.product}
      </div>
      <Status tone={tone}>{orderStatus(block.status)}</Status>
      {block.status === 'awaiting_customer' && (
        <ul>
          {block.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      )}
    </section>
  )
}

export function BlockView({ block }: { block: Block }) {
  switch (block.type) {
    case 'text':
      return <p className="bubble agent">{block.text}</p>
    case 'verification':
      return <Verification block={block} />
    case 'portraits':
      return <Portraits block={block} />
    case 'comparison':
      return <Comparison block={block} />
    case 'simulation':
      return <Simulation block={block} />
    case 'case':
      return <Case block={block} />
    case 'order':
      return <Order block={block} />
  }
}
