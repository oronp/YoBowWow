import { useEffect, useState } from 'react'
import { api } from './api.ts'
import AgentNote from './components/AgentNote.tsx'
import AvatarDetail from './components/AvatarDetail.tsx'
import AvatarForm from './components/AvatarForm.tsx'
import AvatarIcon from './components/AvatarIcon.tsx'
import AvatarList from './components/AvatarList.tsx'
import Compare from './components/Compare.tsx'
import SignIn from './components/SignIn.tsx'
import { go, useRoute } from './router.ts'
import { currentUser, rememberUser } from './user.ts'

export default function App() {
  const route = useRoute()
  const [user, setUser] = useState(currentUser)

  const switchUser = (username: string | null) => {
    rememberUser(username)
    setUser(username)
    if (!username) go('#/')
  }

  // A name remembered from before the roster was fixed (free sign-up) is no longer a user: ask again.
  useEffect(() => {
    if (!user) return
    api
      .users()
      .then((users) => {
        if (!users.some((u) => u.username === user)) {
          rememberUser(null)
          setUser(null)
        }
      })
      .catch(() => {}) // API down: the pages say so themselves
  }, [user])

  return (
    <div className="app">
      <header className="topbar">
        <a href="#/" className="brand">
          <AvatarIcon size={40} />
          <span>
            <strong>Avatars</strong>
            <small>Stances your coding agent can answer as</small>
          </span>
        </a>
        {user && (
          <nav>
            <span className="user-chip" title="Signed in (pretend: no password)">👤 {user}</span>
            <button type="button" className="btn ghost" onClick={() => switchUser(null)}>Switch user</button>
            <a href="#/compare" className="btn ghost">Compare</a>
            <a href="#/new" className="btn primary">+ New avatar</a>
          </nav>
        )}
      </header>
      {user ? (
        <main key={user}>
          <AgentNote user={user} />
          {route.name === 'library' && <AvatarList />}
          {route.name === 'new' && <AvatarForm key="new" />}
          {route.name === 'detail' && <AvatarDetail key={route.slug} slug={route.slug} />}
          {route.name === 'edit' && <AvatarForm key={route.slug} slug={route.slug} />}
          {route.name === 'compare' && <Compare a={route.a} b={route.b} />}
        </main>
      ) : (
        <main>
          <SignIn onSignIn={switchUser} />
        </main>
      )}
    </div>
  )
}
