import { useCallback, useState } from 'react'
import { api } from '../api.ts'
import AvatarIcon from './AvatarIcon.tsx'
import { Chips, InfluenceMeter, OriginBadge } from './Badges.tsx'
import { useAsync } from './useAsync.ts'

export default function AvatarDetail({ slug }: { slug: string }) {
  const { data: a, error, loading } = useAsync(useCallback(() => api.get(slug), [slug]))
  const [prompt, setPrompt] = useState<string | null>(null)

  if (loading) return <p className="muted">Loading…</p>
  if (error || !a) return <p className="error">{error ?? 'Not found'}</p>

  const togglePrompt = async () => {
    setPrompt(prompt === null ? (await api.prompt(slug)).prompt : null)
  }

  return (
    <article className="detail">
      <a href="#/" className="back">← All avatars</a>
      <div className="detail-head">
        <AvatarIcon slug={a.slug} size={72} />
        <div className="grow">
          <h1>{a.name}</h1>
          <div className="meta">
            <OriginBadge origin={a.origin} />
            <code>{a.slug}</code>
            <InfluenceMeter influence={a.influence} withHelp />
          </div>
        </div>
        <div className="actions">
          <a href={`#/compare?a=${a.slug}`} className="btn ghost">Compare</a>
          <a href={`#/a/${a.slug}/edit`} className="btn primary">Edit</a>
        </div>
      </div>

      <section className="panel when-panel">
        <h4>When to use</h4>
        <p>{a.when_to_use}</p>
      </section>

      <div className="two-col">
        <section className="panel">
          <h4>Stance · how it sees the problem</h4>
          <p>{a.stance}</p>
        </section>
        <section className="panel">
          <h4>Voice · how it speaks</h4>
          <p>{a.voice}</p>
          {a.example_opening && <blockquote>“{a.example_opening}”</blockquote>}
        </section>
        <section className="panel">
          <h4>Cares about</h4>
          <Chips items={a.cares_about} tone="care" />
        </section>
        <section className="panel">
          <h4>Deliberately ignores</h4>
          <Chips items={a.ignores} tone="ignore" />
        </section>
      </div>

      <section className="panel">
        <button className="btn ghost" onClick={togglePrompt}>
          {prompt === null ? 'Show what the agent sees' : 'Hide agent view'}
        </button>
        {prompt !== null && <pre className="prompt">{prompt}</pre>}
      </section>

      <p className="muted small">
        Updated {new Date(a.updated_at).toLocaleString()} · Changes apply to the agent on its next message.
      </p>
    </article>
  )
}
