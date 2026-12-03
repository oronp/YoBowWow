import { api } from '../api.ts'
import AvatarIcon from './AvatarIcon.tsx'
import { InfluenceMeter, OriginBadge } from './Badges.tsx'
import { useAsync } from './useAsync.ts'

export default function AvatarList() {
  const { data, error, loading } = useAsync(api.list)

  if (loading) return <p className="muted">Loading avatars…</p>
  if (error) return <p className="error">Could not load avatars: {error}. Is the API running on :8000?</p>

  return (
    <section>
      <p className="lede">
        Each avatar is a stance: how it sees a problem, how it speaks, what it cares about and what it ignores.
        Your coding agent reads this library on every message and answers as the one that fits.
      </p>
      <div className="grid">
        {data!.map((a) => (
          <a key={a.slug} href={`#/a/${a.slug}`} className="card">
            <div className="card-head">
              <AvatarIcon slug={a.slug} />
              <div>
                <h3>{a.name}</h3>
                <OriginBadge origin={a.origin} />
              </div>
            </div>
            <p className="when">{a.when_to_use}</p>
            <div className="card-foot">
              <InfluenceMeter influence={a.influence} />
              <span className="muted">
                cares about {a.cares_about.length} · ignores {a.ignores.length}
              </span>
            </div>
          </a>
        ))}
        <a href="#/new" className="card card-new">
          <span className="card-plus" aria-hidden="true">＋</span>
          <span>New avatar</span>
        </a>
      </div>
    </section>
  )
}
