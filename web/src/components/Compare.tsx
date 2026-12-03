import type { ReactNode } from 'react'
import { api, type Avatar } from '../api.ts'
import { go } from '../router.ts'
import AvatarIcon from './AvatarIcon.tsx'
import { InfluenceMeter } from './Badges.tsx'
import { useAsync } from './useAsync.ts'

function ListDiff({ mine, theirs, tone }: { mine: string[]; theirs: string[]; tone: 'care' | 'ignore' }) {
  if (mine.length === 0) return <p className="muted">Nothing listed.</p>
  return (
    <ul className="chips">
      {mine.map((item) => (
        <li key={item} className={`chip ${tone}${theirs.includes(item) ? ' shared' : ''}`}>
          {item}
        </li>
      ))}
    </ul>
  )
}

const ROWS: { label: string; render: (x: Avatar, other: Avatar) => ReactNode }[] = [
  { label: 'When to use', render: (x) => <p>{x.when_to_use}</p> },
  { label: 'Stance', render: (x) => <p>{x.stance}</p> },
  { label: 'Voice', render: (x) => <p>{x.voice}</p> },
  { label: 'Cares about', render: (x, o) => <ListDiff mine={x.cares_about} theirs={o.cares_about} tone="care" /> },
  { label: 'Ignores', render: (x, o) => <ListDiff mine={x.ignores} theirs={o.ignores} tone="ignore" /> },
  { label: 'Influence', render: (x) => <InfluenceMeter influence={x.influence} /> },
]

export default function Compare({ a, b }: { a?: string; b?: string }) {
  const { data: avatars, error } = useAsync(api.list)
  if (error) return <p className="error">{error}</p>
  if (!avatars) return <p className="muted">Loading…</p>

  const left = avatars.find((x) => x.slug === a)
  const right = avatars.find((x) => x.slug === b)
  const pick = (side: 'a' | 'b', slug: string) => {
    const params = new URLSearchParams({ ...(a && { a }), ...(b && { b }), [side]: slug })
    go(`#/compare?${params}`)
  }
  const select = (side: 'a' | 'b', selected?: Avatar) => (
    <div className="compare-picker">
      {selected && <AvatarIcon slug={selected.slug} size={40} />}
      <select
        aria-label={side === 'a' ? 'First avatar' : 'Second avatar'}
        value={selected?.slug ?? ''}
        onChange={(e) => pick(side, e.target.value)}
      >
        <option value="" disabled>Choose an avatar…</option>
        {avatars.map((x) => (
          <option key={x.slug} value={x.slug}>{x.name}</option>
        ))}
      </select>
    </div>
  )

  return (
    <section>
      <h1>Compare avatars</h1>
      <p className="lede">Two avatars differ in what they see, how they speak, and above all in what they choose to ignore.</p>
      <div className="compare">
        <div />
        {select('a', left)}
        {select('b', right)}
        {left && right &&
          ROWS.map((row) => (
            <div className="compare-row" key={row.label}>
              <h4>{row.label}</h4>
              <div className="panel">{row.render(left, right)}</div>
              <div className="panel">{row.render(right, left)}</div>
            </div>
          ))}
      </div>
      {left && right && <p className="muted small">Faded chips are shared by both; everything else is what sets each one apart.</p>}
    </section>
  )
}
