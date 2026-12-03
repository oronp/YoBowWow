import { useState, type FormEvent } from 'react'
import { api } from '../api.ts'
import { USERNAME_PATTERN } from '../user.ts'
import { useAsync } from './useAsync.ts'

/** Pretend sign-in: pick an existing name or type a new one. No password, on purpose. */
export default function SignIn({ onSignIn }: { onSignIn: (username: string) => void }) {
  const { data: users, error: loadError } = useAsync(api.users)
  const [name, setName] = useState('')
  const [error, setError] = useState<string | null>(null)

  const signIn = async (username: string) => {
    setError(null)
    try {
      onSignIn((await api.signUp(username)).username)
    } catch (err) {
      setError((err as Error).message)
    }
  }

  const submit = (e: FormEvent) => {
    e.preventDefault()
    const username = name.trim()
    if (!USERNAME_PATTERN.test(username)) {
      setError('Use lowercase letters, digits and dashes, like "alice" or "dev-team".')
      return
    }
    void signIn(username)
  }

  return (
    <section className="signin">
      <h1>Who's using the library?</h1>
      <p className="lede">
        Everyone shares the starter avatars. The ones you, or your agent, create are yours alone. There's no password:
        this demo only pretends to have users.
      </p>

      {loadError && <p className="error">Could not load users: {loadError}. Is the API running on :8000?</p>}
      {users && users.length > 0 && (
        <div className="panel">
          <h4>Continue as</h4>
          <div className="user-list">
            {users.map((u) => (
              <button key={u.username} type="button" className="btn ghost" onClick={() => void signIn(u.username)}>
                👤 {u.username}
              </button>
            ))}
          </div>
        </div>
      )}

      <form className="panel signin-form" onSubmit={submit}>
        <label className="field">
          <span className="field-label">{users && users.length > 0 ? 'Or sign up' : 'Sign up'}</span>
          <span className="field-hint">Just a username: lowercase letters, digits and dashes.</span>
          <span className="signin-row">
            <input required maxLength={30} value={name} onChange={(e) => setName(e.target.value.toLowerCase())} placeholder="alice" />
            <button type="submit" className="btn primary">Continue</button>
          </span>
        </label>
        {error && <p className="error">{error}</p>}
      </form>
    </section>
  )
}
