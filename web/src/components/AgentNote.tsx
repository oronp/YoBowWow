import { api } from '../api.ts'
import { useAsync } from './useAsync.ts'

/** Which user the agent on this machine works as (AVATARS_USER), next to who is signed in here. */
export default function AgentNote({ user }: { user: string }) {
  const { data } = useAsync(api.agentUser)
  if (!data) return null
  if (data.error) return <p className="agent-note warn">{data.error}</p>
  if (data.user === user) {
    return <p className="agent-note">Your coding agent on this machine works as <strong>{user}</strong> too.</p>
  }
  return (
    <p className="agent-note warn">
      Your coding agent on this machine works as <strong>{data.user}</strong>, so it sees {data.user}'s avatars, not
      yours. To switch it, set <code>AVATARS_USER={user}</code> in <code>.env</code> (no restart needed).
    </p>
  )
}
