import { useCallback, useState } from 'react'
import { api, type Avatar } from '../api.ts'
import { go } from '../router.ts'
import AvatarIcon from './AvatarIcon.tsx'
import { Chips, InfluenceMeter, OriginBadge } from './Badges.tsx'
import LearnedNotes from './LearnedNotes.tsx'
import { useAsync } from './useAsync.ts'

export default function AvatarDetail({ slug }: { slug: string }) {
  const { data, error, loading } = useAsync(useCallback(() => api.get(slug), [slug]))
  const [prompt, setPrompt] = useState<string | null>(null)
  const [changed, setChanged] = useState<Avatar | null>(null) // after archive / restore
  const [busy, setBusy] = useState(false)
  const [actionError, setActionError] = useState<string | null>(null)
  const a = changed ?? data

  if (loading) return <p className="muted">Loading…</p>
  if (error || !a) return <p className="error">{error ?? 'Not found'}</p>

  const run = async (action: () => Promise<void>) => {
    setBusy(true)
    setActionError(null)
    try {
      await action()
    } catch (e) {
      setActionError((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  const archive = () => {
    if (!confirm(`Archive ${a.name}? Your agent will stop using it. You can restore it later.`)) return
    run(async () => setChanged(await api.archive(a.slug)))
  }
  const restore = () => run(async () => setChanged(await api.restore(a.slug)))
  const remove = () => {
    if (!confirm(`Delete ${a.name} for good? This can't be undone.`)) return
    run(async () => {
      await api.remove(a.slug)
      go('#/')
    })
  }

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
            {a.archived_at && <span className="badge archived">archived</span>}
            <code>{a.slug}</code>
            <InfluenceMeter influence={a.influence} withHelp />
          </div>
        </div>
        <div className="actions">
          {a.archived_at ? (
            <>
              <button type="button" className="btn danger" onClick={remove} disabled={busy}>
                Delete permanently
              </button>
              <button type="button" className="btn primary" onClick={restore} disabled={busy}>
                Restore
              </button>
            </>
          ) : (
            <>
              {a.owner !== null && (
                <button type="button" className="btn ghost" onClick={archive} disabled={busy}>
                  Archive
                </button>
              )}
              <a href={`#/compare?a=${a.slug}`} className="btn ghost">Compare</a>
              <a href={`#/a/${a.slug}/edit`} className="btn primary">Edit</a>
            </>
          )}
        </div>
      </div>

      {a.archived_at && (
        <p className="archived-banner">
          Archived {new Date(a.archived_at).toLocaleString()} · your agent no longer uses it. Restore it to use or
          edit it again, or delete it for good.
        </p>
      )}
      {actionError && <p className="error">{actionError}</p>}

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

      {!a.archived_at && <LearnedNotes slug={a.slug} />}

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
