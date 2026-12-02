import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { agent } from '../api.ts'
import { BlockView } from '../components/Blocks.tsx'
import { moment } from '../format.ts'
import type { ChatEntry, ChatSummary } from '../types.ts'

/** Stands in a suggested sentence for what only the customer can decide. */
const GAP = '…'

const OPENING = [
  'Welche Anbieter haben gemanagte Fonds?',
  'Vergleiche alle gemanagten Fonds von Blau Invest',
]

interface Shown {
  page: string
  entries: ChatEntry[]
  suggestions: string[]
}

interface Props {
  customer: string
  /** The chat that is open, or null for a new one that starts with the first message. */
  chatId: string | null
  onChat: (chatId: string | null) => void
}

/** The customer's chats with their own agent: the open one, and older ones to return to. */
export function AgentView({ customer, chatId, onChat }: Props) {
  const [chats, setChats] = useState<ChatSummary[]>([])
  // What is on the page, and which chat of which customer it belongs to.
  const page = `${customer}:${chatId}`
  const [shown, setShown] = useState<Shown>({ page, entries: [], suggestions: OPENING })
  const { entries, suggestions } =
    shown.page === page ? shown : { entries: [], suggestions: OPENING }
  const [draft, setDraft] = useState('')
  const [working, setWorking] = useState(false)
  const [languageModel, setLanguageModel] = useState<string | null | undefined>(undefined)
  const end = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLInputElement>(null)

  const loadChats = useCallback(
    () => agent.chats(customer).then(setChats, () => setChats([])),
    [customer],
  )

  useEffect(() => {
    agent.info().then(
      (info) => setLanguageModel(info.language_model),
      () => setLanguageModel(undefined),
    )
  }, [])

  useEffect(() => {
    void loadChats()
  }, [loadChats])

  // Show the chosen chat as the agent has it. A new chat has nothing to load.
  useEffect(() => {
    if (chatId === null) return
    agent.chat(customer, chatId).then(
      (chat) => setShown({ page, entries: chat.entries, suggestions: chat.suggestions }),
      () => onChat(null),
    )
  }, [customer, chatId, page, onChat])

  useEffect(() => {
    // Braces matter: scrollIntoView returns a promise in current browsers, and an effect
    // must return nothing or a clean-up function.
    void end.current?.scrollIntoView({ behavior: 'smooth' })
  }, [entries, working])

  const send = async (text: string) => {
    if (!text.trim() || working) return
    setDraft('')
    setWorking(true)
    const asked: ChatEntry[] = [...entries, { sender: 'customer', text }]
    setShown({ page, entries: asked, suggestions: [] })
    try {
      const id = chatId ?? (await agent.startChat(customer)).id
      const reply = await agent.say(customer, id, text)
      setShown({
        page: `${customer}:${id}`,
        entries: [...asked, { sender: 'agent', reply }],
        suggestions: reply.suggestions,
      })
      if (chatId === null) onChat(id)
      void loadChats()
    } catch (problem) {
      const text = `Der Agent ist nicht erreichbar: ${(problem as Error).message}`
      const reply = { blocks: [{ type: 'text' as const, text }], suggestions: [] }
      setShown({ page, entries: [...asked, { sender: 'agent', reply }], suggestions: [] })
    } finally {
      setWorking(false)
    }
  }

  /** A complete sentence is sent; one with gaps goes into the input to be completed. */
  const choose = (suggestion: string) => {
    if (!suggestion.includes(GAP)) return void send(suggestion)
    setDraft(suggestion)
    // Once the sentence is in the input, mark its first gap so that typing fills it.
    requestAnimationFrame(() => {
      const gap = suggestion.indexOf(GAP)
      input.current?.focus()
      input.current?.setSelectionRange(gap, gap + GAP.length)
    })
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    void send(draft)
  }

  return (
    <div className="chat-layout">
      <aside className="chat-list">
        <button onClick={() => onChat(null)} disabled={chatId === null}>
          Neuer Chat
        </button>
        {chats.map((chat) => (
          <button
            key={chat.id}
            className={chat.id === chatId ? 'chat-link active' : 'chat-link'}
            onClick={() => onChat(chat.id)}
          >
            {chat.title}
            <span className="muted">{moment(chat.started_at)}</span>
          </button>
        ))}
        {chats.length === 0 && <p className="muted">Noch keine früheren Chats.</p>}
      </aside>

      <div className="chat">
        <div className="transcript">
          {entries.length === 0 && (
            <p className="hint">
              Der Agent arbeitet für den Kunden. Er sucht Anbieter, prüft sie gegen das Register
              und vergleicht ihre Angebote. Handeln darf er erst mit einem Mandat aus der Wallet.{' '}
              {languageModel
                ? `Er versteht freie Sprache (Sprachmodell ${languageModel}).`
                : languageModel === null
                  ? 'Ohne Sprachmodell versteht er die vorgeschlagenen Sätze.'
                  : ''}
            </p>
          )}
          {entries.map((entry, index) =>
            entry.sender === 'customer' ? (
              <p key={index} className="bubble customer">
                {entry.text}
              </p>
            ) : (
              <div key={index} className="reply">
                {entry.reply.blocks.map((block, position) => (
                  <BlockView key={position} block={block} />
                ))}
              </div>
            ),
          )}
          {working && <p className="bubble agent working">Der Agent arbeitet …</p>}
          <div ref={end} />
        </div>

        <div className="composer">
          <div className="suggestions">
            {suggestions.map((suggestion) => (
              <button key={suggestion} className="chip" onClick={() => choose(suggestion)}>
                {suggestion}
              </button>
            ))}
          </div>
          <form onSubmit={submit}>
            <input
              ref={input}
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder="Nachricht an den Agenten"
              aria-label="Nachricht an den Agenten"
            />
            <button type="submit" disabled={working}>
              Senden
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
