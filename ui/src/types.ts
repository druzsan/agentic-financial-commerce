// The data the services return. Amounts arrive as decimal strings.

// --- customer agent ---

export interface TextBlock {
  type: 'text'
  text: string
}

export interface VerificationBlock {
  type: 'verification'
  items: { name: string; endpoint: string; trusted: boolean; detail: string }[]
}

export interface PortraitBlock {
  type: 'portraits'
  providers: {
    name: string
    colour: string
    summary: string
    facts: { label: string; value: string }[]
  }[]
}

export interface ProductCell {
  name: string
  /** What the product invests in, as its provider publishes it. */
  description: string
  /** Risk indicator of the Basisinformationsblatt, from 1 (lowest) to 7. */
  risk_indicator: number | null
  ter: string
  buy_cost: string
  sell_cost: string
  fund_volume_million_eur: string | null
  /** No other verified provider offers this product. */
  exclusive: boolean
}

export interface ComparisonBlock {
  type: 'comparison'
  title: string
  providers: { name: string; colour: string; opening_fee: string; yearly_fee: string }[]
  /** One row per index or product class; each cell lists that provider's products. */
  rows: { label: string; cells: ProductCell[][] }[]
  left_out: { name: string; reason: string }[]
}

export interface MonthValue {
  month: string
  contributions: string
  value: string
}

export interface Simulation {
  years: number
  series: MonthValue[]
  costs: { purchase: string; depot: string; product: string }
  summary: { contributions: string; end_value: string; result: string; result_percent: string }
}

/** One line of a chart: one product in one depot. */
export interface SimulationEntry {
  provider: string
  product: string
  /** What tells this line from the others: the provider, the product, or both. */
  label: string
  colour: string
  style: 'solid' | 'dashed' | 'dotted'
  simulation: Simulation
}

export interface SimulationBlock {
  type: 'simulation'
  title: string
  entries: SimulationEntry[]
  notices: string[]
}

export interface CaseBlock {
  type: 'case'
  provider: string
  colour: string
  status: string
  notes: string[]
  depot_number: string | null
}

export interface OrderBlock {
  type: 'order'
  provider: string
  colour: string
  product: string
  side: 'buy' | 'sell'
  amount: string
  status: string
  reasons: string[]
}

export type Block =
  | TextBlock
  | VerificationBlock
  | PortraitBlock
  | ComparisonBlock
  | SimulationBlock
  | CaseBlock
  | OrderBlock

export interface Reply {
  blocks: Block[]
  suggestions: string[]
}

export type ChatEntry = { sender: 'customer'; text: string } | { sender: 'agent'; reply: Reply }

export interface ChatSummary {
  id: string
  title: string
  started_at: string
}

export interface Chat extends ChatSummary {
  entries: ChatEntry[]
  suggestions: string[]
}

// --- wallet ---

export interface Customer {
  id: string
  name: string
}

export interface NewCustomer {
  given_name: string
  family_name: string
  birth_date: string
  us_tax_resident: boolean
  politically_exposed: boolean
  experienced_with: string[]
}

export interface CustomerData {
  customer_id: string
  identity: {
    given_name: string
    family_name: string
    birth_date: string
    nationality: string
    address: string
  }
  profile: {
    tax_id: string
    tax_residencies: string[]
    pep_self_declared: boolean
    own_account: boolean
    experienced_with: string[]
    reference_iban: string
    signed_at: string
  }
}

export interface Mandate {
  id: string
  operations: string[]
  product_classes: string[]
  max_per_order: string
  max_total: string
  valid_until: string
}

export interface IssuedMandate {
  mandate: Mandate
  revoked: boolean
}

export interface MandateRequest {
  agent_key: string
  operations: string[]
  product_classes: string[]
  max_per_order: string
  max_total: string
  valid_days: number
}

export interface WalletNotification {
  provider_name: string
  message: string
  at: string
}

export interface ConfirmationRequest {
  id: string
  provider_name: string
  summary: string
  reasons: string[]
  status: 'pending' | 'approved' | 'declined' | 'withdrawn'
}

// --- provider back office ---

export interface Finding {
  rule_id: string
  outcome: string
  basis: string
  reference: string
  message: string
}

export interface ReviewItem {
  case_id: string
  status: string
  customer_name: string
  birth_date: string | null
  findings: Finding[]
}

export interface AuditEvent {
  sequence: number
  type: string
  actor: string
  data: Record<string, unknown>
  at: string
  hash: string
}

export interface AuditTrail {
  events: AuditEvent[]
  chain_intact: boolean
}
