import { useEffect, useRef, useState, type FormEvent } from 'react'
import { agent } from '../api.ts'
import { BlockView } from '../components/Blocks.tsx'
import type { ChatEntry } from '../types.ts'

const OPENING = ['Vergleiche Depots für einen Sparplan']

interface Props {
  customer: string
  chat: ChatEntry[]
  onChat: (chat: ChatEntry[]) => void
}

/** The conversation between the customer and their own agent. */
export function AgentView({ customer, chat, onChat }: Props) {
  const [draft, setDraft] = useState('')
  const [working, setWorking] = useState(false)
  const [languageModel, setLanguageModel] = useState<string | null | undefined>(undefined)
  const end = useRef<HTMLDivElement>(null)

  useEffect(() => {
    agent.info().then(
      (info) => setLanguageModel(info.language_model),
      () => setLanguageModel(undefined),
    )
  }, [])

  useEffect(() => {
    // Braces matter: scrollIntoView returns a promise in current browsers, and an effect
    // must return nothing or a clean-up function.
    void end.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chat, working])

  const last = chat.at(-1)
  const suggestions = last?.from === 'agent' ? last.reply.suggestions : chat.length ? [] : OPENING

  const send = async (text: string) => {
    if (!text.trim() || working) return
    const asked: ChatEntry[] = [...chat, { from: 'customer', text }]
    onChat(asked)
    setDraft('')
    setWorking(true)
    try {
      onChat([...asked, { from: 'agent', reply: await agent.say(customer, text) }])
    } catch (problem) {
      const text = `Der Agent ist nicht erreichbar: ${(problem as Error).message}`
      onChat([...asked, { from: 'agent', reply: { blocks: [{ type: 'text', text }], suggestions: [] } }])
    } finally {
      setWorking(false)
    }
  }

  const restart = async () => {
    await agent.forget(customer)
    onChat([])
  }

  const submit = (event: FormEvent) => {
    event.preventDefault()
    void send(draft)
  }

  return (
    <div className="chat">
      <div className="transcript">
        {chat.length === 0 && (
          <p className="hint">
            Der Agent arbeitet für den Kunden. Er sucht Anbieter, prüft sie gegen das Register und
            vergleicht ihre Angebote. Handeln darf er erst mit einem Mandat aus der Wallet.{' '}
            {languageModel
              ? `Er versteht freie Sprache (Sprachmodell ${languageModel}).`
              : languageModel === null
                ? 'Ohne Sprachmodell versteht er die vorgeschlagenen Sätze.'
                : ''}
          </p>
        )}
        {chat.map((entry, index) =>
          entry.from === 'customer' ? (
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
            <button key={suggestion} className="chip" onClick={() => void send(suggestion)}>
              {suggestion}
            </button>
          ))}
        </div>
        <form onSubmit={submit}>
          <input
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Nachricht an den Agenten"
            aria-label="Nachricht an den Agenten"
          />
          <button type="submit" disabled={working}>
            Senden
          </button>
          <button type="button" className="quiet" onClick={() => void restart()}>
            Neu beginnen
          </button>
        </form>
      </div>
    </div>
  )
}
