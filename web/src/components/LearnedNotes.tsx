import { useCallback, useState } from 'react'
import { api } from '../api.ts'
import { useAsync } from './useAsync.ts'

/** The notes your feedback left on this avatar. Your agent saves them; only you see them. */
export default function LearnedNotes({ slug }: { slug: string }) {
  const { data, error, loading } = useAsync(useCallback(() => api.memories(slug), [slug]))
  const [forgotten, setForgotten] = useState<number[]>([])
  const [forgetError, setForgetError] = useState<string | null>(null)

  if (loading) return null
  const notes = (data ?? []).filter((m) => !forgotten.includes(m.id))

  const forget = async (id: number) => {
    setForgetError(null)
    try {
      await api.forgetMemory(slug, id)
      setForgotten([...forgotten, id])
    } catch (e) {
      setForgetError((e as Error).message)
    }
  }

  return (
    <section className="panel">
      <h4>Learned from your feedback</h4>
      {error && <p className="error">{error}</p>}
      {forgetError && <p className="error">{forgetError}</p>}
      {notes.length === 0 ? (
        <p className="muted">
          Nothing yet. Tell your agent how you'd like this avatar to answer differently ("shorter", "skip the summary")
          and it saves a note here. Notes apply only to you.
        </p>
      ) : (
        <ul className="notes">
          {notes.map((m) => (
            <li key={m.id}>
              <span className="grow">{m.note}</span>
              <span className="muted note-date">{new Date(m.created_at).toLocaleDateString()}</span>
              <button type="button" className="btn ghost compact" onClick={() => forget(m.id)} title="Forget this note">
                Forget
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
