// German names for the codes the services use.

const CASE_STATUS: Record<string, string> = {
  started: 'Gestartet',
  identified: 'Identifiziert',
  in_review: 'In Prüfung',
  cleared: 'Geprüft, bereit zur Eröffnung',
  opened: 'Depot eröffnet',
  rejected: 'Abgelehnt',
}

const ORDER_STATUS: Record<string, string> = {
  proposed: 'Vorgeschlagen',
  awaiting_customer: 'Wartet auf Freigabe in der Wallet',
  executed: 'Ausgeführt',
  rejected: 'Abgelehnt',
  cancelled: 'Vom Kunden abgelehnt',
}

const EVENTS: Record<string, string> = {
  case_started: 'Fall gestartet',
  identity_accepted: 'Identität und Kundenprofil angenommen',
  identity_rejected: 'Identität oder Kundenprofil abgelehnt',
  checks_passed: 'Prüfungen bestanden',
  review_required: 'Manuelle Prüfung nötig',
  review_approved: 'Prüfung: freigegeben',
  review_rejected: 'Prüfung: abgelehnt',
  depot_opened: 'Depot eröffnet',
  process_violation: 'Prozessverstoß abgewiesen',
  order_covered: 'Auftrag durch Mandat gedeckt, ausgeführt',
  order_step_up_required: 'Auftrag braucht Freigabe des Kunden',
  order_confirmed: 'Auftrag vom Kunden freigegeben, ausgeführt',
  order_cancelled: 'Auftrag vom Kunden abgelehnt',
  order_rejected: 'Auftrag abgelehnt',
  confirmation_refused: 'Bestätigung zurückgewiesen',
  access_denied: 'Zugriff verweigert',
}

const ACTORS: Record<string, string> = {
  agent: 'Agent',
  customer: 'Kunde',
  back_office: 'Backoffice',
  system: 'System',
}

const OUTCOMES: Record<string, string> = {
  allow: 'erlaubt',
  customer_step_up: 'Kunde muss bestätigen',
  advisor_handoff: 'Übergabe an Beratung',
  manual_review: 'manuelle Prüfung',
  reject: 'abgelehnt',
}

const BASES: Record<string, string> = {
  law: 'Gesetz',
  business: 'Geschäftspolitik',
  mandate: 'Mandat',
}

export const OPERATIONS: Record<string, string> = {
  open_depot: 'Depot eröffnen',
  buy: 'Kaufen',
  sell: 'Verkaufen',
}

export const PRODUCT_CLASSES: Record<string, string> = {
  index_fund: 'Indexfonds',
  managed_equity_fund: 'Gemanagte Aktienfonds',
  mixed_fund: 'Mischfonds',
  real_estate_fund: 'Immobilienfonds',
}

const named = (names: Record<string, string>) => (code: string) => names[code] ?? code

export const caseStatus = named(CASE_STATUS)
/** A status of a case or of an order, as both appear in the audit trail. */
export const anyStatus = named({ ...ORDER_STATUS, ...CASE_STATUS })
export const orderStatus = named(ORDER_STATUS)
export const eventName = named(EVENTS)
export const actorName = named(ACTORS)
export const outcomeName = named(OUTCOMES)
export const basisName = named(BASES)
export const operationName = named(OPERATIONS)
export const productClassName = named(PRODUCT_CLASSES)
