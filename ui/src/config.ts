// Where the browser reaches the services of Docker Compose.

export const AGENT_URL = import.meta.env.VITE_AGENT_URL ?? 'http://localhost:8200'
export const MOCKS_URL = import.meta.env.VITE_MOCKS_URL ?? 'http://localhost:8100'

export interface Provider {
  id: string
  name: string
  colour: string
  /** Address of the provider's gateway, for the back-office views. */
  url: string
}

export const PROVIDERS: Provider[] = [
  { id: 'blau', name: 'Blau Invest', colour: '#1f4e9c', url: 'http://localhost:8001' },
  { id: 'rot', name: 'Rot Invest', colour: '#c0392b', url: 'http://localhost:8002' },
  { id: 'grau', name: 'Grau Broker', colour: '#6b7280', url: 'http://localhost:8003' },
]
