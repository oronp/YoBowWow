import { useEffect, useState, type FormEvent, type ReactNode } from 'react'
import { api, INFLUENCE_HELP, type AvatarFields, type Influence } from '../api.ts'
import { go } from '../router.ts'
import ChipInput from './ChipInput.tsx'

const EMPTY: AvatarFields = {
  name: '',
  emoji: '🎭',
  when_to_use: '',
  stance: '',
  voice: '',
  cares_about: [],
  ignores: [],
  influence: 'balanced',
  example_opening: '',
}

function Field({ label, hint, children }: { label: string; hint: string; children: ReactNode }) {
  return (
    <label className="field">
      <span className="field-label">{label}</span>
      <span className="field-hint">{hint}</span>
      {children}
    </label>
  )
}

export default function AvatarForm({ slug }: { slug?: string }) {
  const [form, setForm] = useState<AvatarFields>(EMPTY)
  const [loading, setLoading] = useState(Boolean(slug))
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (!slug) return
    api
      .get(slug)
      .then((a) => {
        const { slug: _s, origin: _o, created_at: _c, updated_at: _u, ...fields } = a
        setForm(fields)
      })
      .catch((e: Error) => setError(e.message))
      .finally(() => setLoading(false))
  }, [slug])

  const set = <K extends keyof AvatarFields>(key: K, value: AvatarFields[K]) =>
    setForm((f) => ({ ...f, [key]: value }))

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setSaving(true)
    setError(null)
    try {
      const saved = slug ? await api.update(slug, form) : await api.create(form)
      go(`#/a/${saved.slug}`)
    } catch (err) {
      setError((err as Error).message)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <p className="muted">Loading…</p>

  return (
    <form className="form" onSubmit={submit}>
      <a href={slug ? `#/a/${slug}` : '#/'} className="back">← Cancel</a>
      <h1>{slug ? `Edit ${form.name || slug}` : 'New avatar'}</h1>

      <div className="row">
        <Field label="Emoji" hint="Shown next to the name">
          <input className="emoji-input" value={form.emoji} maxLength={8} onChange={(e) => set('emoji', e.target.value)} />
        </Field>
        <Field label="Name" hint={slug ? `Identity: ${slug} (doesn't change)` : 'Short and memorable'}>
          <input required maxLength={60} value={form.name} onChange={(e) => set('name', e.target.value)} placeholder="Performance Hawk" />
        </Field>
      </div>

      <Field label="When to use" hint="One line. The agent matches every request against this, so be specific.">
        <input required maxLength={200} value={form.when_to_use} onChange={(e) => set('when_to_use', e.target.value)} placeholder="Latency, memory and throughput questions; anything on a hot path." />
      </Field>

      <Field label="Stance" hint="How it sees the problem: its worldview and the first question it asks.">
        <textarea required rows={4} maxLength={1200} value={form.stance} onChange={(e) => set('stance', e.target.value)} placeholder="Nothing is slow until it's measured. Asks first: what's the workload and where's the profile?" />
      </Field>

      <Field label="Voice" hint="How it speaks: tone, length, format.">
        <textarea required rows={3} maxLength={600} value={form.voice} onChange={(e) => set('voice', e.target.value)} placeholder="Numbers, not adjectives. Short bullets, a benchmark snippet when useful." />
      </Field>

      <div className="row">
        <Field label="Cares about" hint="What it always checks. Press Enter to add (1–8).">
          <ChipInput tone="care" value={form.cares_about} onChange={(v) => set('cares_about', v)} placeholder="p99 latency" />
        </Field>
        <Field label="Deliberately ignores" hint="What it leaves out. This is what makes avatars differ (0–8).">
          <ChipInput tone="ignore" value={form.ignores} onChange={(v) => set('ignores', v)} placeholder="Code style" />
        </Field>
      </div>

      <Field label="Influence" hint="How far this avatar may reshape the agent's answer.">
        <div className="segmented" role="radiogroup">
          {(['light', 'balanced', 'full'] as Influence[]).map((level) => (
            <button
              type="button"
              key={level}
              role="radio"
              aria-checked={form.influence === level}
              className={form.influence === level ? 'active' : ''}
              onClick={() => set('influence', level)}
            >
              <strong>{level}</strong>
              <small>{INFLUENCE_HELP[level]}</small>
            </button>
          ))}
        </div>
      </Field>

      <Field label="Example opening (optional)" hint="A sample first line, to anchor the tone.">
        <input maxLength={300} value={form.example_opening} onChange={(e) => set('example_opening', e.target.value)} placeholder="Before we optimize: what does the flame graph say?" />
      </Field>

      {error && <pre className="error">{error}</pre>}

      <div className="form-actions">
        <button type="submit" className="btn primary" disabled={saving || form.cares_about.length === 0}>
          {saving ? 'Saving…' : slug ? 'Save changes' : 'Create avatar'}
        </button>
        {form.cares_about.length === 0 && <span className="muted">Add at least one thing it cares about.</span>}
      </div>
    </form>
  )
}
