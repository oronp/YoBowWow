import { INFLUENCE_HELP, ORIGIN_LABEL, type Influence, type Origin } from '../api.ts'

export function OriginBadge({ origin }: { origin: Origin }) {
  return <span className={`badge origin-${origin}`}>{ORIGIN_LABEL[origin]}</span>
}

const LEVELS: Influence[] = ['light', 'balanced', 'full']

export function InfluenceMeter({ influence, withHelp = false }: { influence: Influence; withHelp?: boolean }) {
  const level = LEVELS.indexOf(influence)
  return (
    <span className="influence" title={INFLUENCE_HELP[influence]}>
      <span className="meter" aria-hidden>
        {LEVELS.map((l, i) => (
          <span key={l} className={i <= level ? 'on' : ''} />
        ))}
      </span>
      <span className="influence-label">{influence} influence</span>
      {withHelp && <span className="muted"> · {INFLUENCE_HELP[influence]}</span>}
    </span>
  )
}

export function Chips({ items, tone }: { items: string[]; tone: 'care' | 'ignore' }) {
  if (items.length === 0) return <p className="muted">Nothing listed.</p>
  return (
    <ul className="chips">
      {items.map((item) => (
        <li key={item} className={`chip ${tone}`}>
          {item}
        </li>
      ))}
    </ul>
  )
}
