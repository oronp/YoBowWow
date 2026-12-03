import AvatarDetail from './components/AvatarDetail.tsx'
import AvatarForm from './components/AvatarForm.tsx'
import AvatarIcon from './components/AvatarIcon.tsx'
import AvatarList from './components/AvatarList.tsx'
import Compare from './components/Compare.tsx'
import { useRoute } from './router.ts'

export default function App() {
  const route = useRoute()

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
        <nav>
          <a href="#/compare" className="btn ghost">Compare</a>
          <a href="#/new" className="btn primary">+ New avatar</a>
        </nav>
      </header>
      <main>
        {route.name === 'library' && <AvatarList />}
        {route.name === 'new' && <AvatarForm key="new" />}
        {route.name === 'detail' && <AvatarDetail key={route.slug} slug={route.slug} />}
        {route.name === 'edit' && <AvatarForm key={route.slug} slug={route.slug} />}
        {route.name === 'compare' && <Compare a={route.a} b={route.b} />}
      </main>
    </div>
  )
}
