import { api } from '../api.ts'
import { useAsync } from './useAsync.ts'

/** Pretend sign-in: pick one of the fixed users. No sign-up and no password, on purpose. */
export default function SignIn({ onSignIn }: { onSignIn: (username: string) => void }) {
  const { data: users, error: loadError } = useAsync(api.users)

  return (
    <section className="signin">
      <h1>Who's using the library?</h1>
      <p className="lede">
        Everyone shares the starter avatars. The ones you, or your agent, create are yours alone. There's no password
        and no sign-up: this demo only pretends to have users, and they are fixed. Reviewing? Pick <strong>checker</strong>,
        the user your coding agent works as by default.
      </p>

      {loadError && <p className="error">Could not load users: {loadError}. Is the API running on :8000?</p>}
      {users && (
        <div className="panel">
          <h4>Continue as</h4>
          <div className="user-list">
            {users.map((u) => (
              <button key={u.username} type="button" className="btn ghost" onClick={() => onSignIn(u.username)}>
                👤 {u.username}
              </button>
            ))}
          </div>
        </div>
      )}
    </section>
  )
}
