// Calls to the three kinds of services: the customer's agent, the wallet, a provider's gateway.

import { AGENT_URL, MOCKS_URL, type Provider } from './config.ts'
import type {
  AuditTrail,
  Chat,
  ChatSummary,
  ConfirmationRequest,
  Customer,
  CustomerData,
  IssuedMandate,
  MandateRequest,
  NewCustomer,
  Reply,
  ReviewItem,
  WalletNotification,
} from './types.ts'

async function request<T>(url: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(url, {
    method,
    headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  if (!response.ok) {
    const problem = await response.json().catch(() => ({}))
    throw new Error(problem.detail ?? `${response.status} ${response.statusText}`)
  }
  return response.status === 204 ? (undefined as T) : response.json()
}

export const agent = {
  info: () =>
    request<{ public_key: string; language_model: string | null }>(`${AGENT_URL}/agent`),
  chats: (customer: string) =>
    request<ChatSummary[]>(`${AGENT_URL}/agent/customers/${customer}/chats`),
  startChat: (customer: string) =>
    request<ChatSummary>(`${AGENT_URL}/agent/customers/${customer}/chats`, 'POST'),
  chat: (customer: string, chatId: string) =>
    request<Chat>(`${AGENT_URL}/agent/customers/${customer}/chats/${chatId}`),
  say: (customer: string, chatId: string, text: string) =>
    request<Reply>(`${AGENT_URL}/agent/customers/${customer}/chats/${chatId}/messages`, 'POST', {
      text,
    }),
}

const walletUrl = `${MOCKS_URL}/wallet`

export const wallet = {
  customers: () => request<Customer[]>(`${walletUrl}/customers`),
  addCustomer: (person: NewCustomer) => request<Customer>(`${walletUrl}/customers`, 'POST', person),
  holdings: (customer: string) => request<CustomerData>(`${walletUrl}/customers/${customer}`),
  mandates: (customer: string) =>
    request<IssuedMandate[]>(`${walletUrl}/customers/${customer}/mandates`),
  issue: (customer: string, mandate: MandateRequest) =>
    request<IssuedMandate>(`${walletUrl}/customers/${customer}/mandates`, 'POST', mandate),
  revoke: (mandateId: string) => request<void>(`${walletUrl}/mandates/${mandateId}/revocation`, 'POST'),
  notifications: (customer: string) =>
    request<WalletNotification[]>(`${walletUrl}/customers/${customer}/notifications`),
  requests: (customer: string) =>
    request<ConfirmationRequest[]>(`${walletUrl}/customers/${customer}/confirmation-requests`),
  approve: (requestId: string) =>
    request<void>(`${walletUrl}/confirmation-requests/${requestId}/approval`, 'POST'),
  decline: (requestId: string) =>
    request<void>(`${walletUrl}/confirmation-requests/${requestId}/refusal`, 'POST'),
}

export const backOffice = {
  cases: (provider: Provider) => request<ReviewItem[]>(`${provider.url}/backoffice/cases`),
  decide: (provider: Provider, caseId: string, approved: boolean, reviewer: string) =>
    request<void>(`${provider.url}/backoffice/cases/${caseId}/decision`, 'POST', {
      approved,
      reviewer,
    }),
  audit: (provider: Provider, subject: string) =>
    request<AuditTrail>(`${provider.url}/audit/${subject}`),
}
