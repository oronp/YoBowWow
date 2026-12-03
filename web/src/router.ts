import { useEffect, useState } from 'react'

export type Route =
  | { name: 'library' }
  | { name: 'new' }
  | { name: 'detail'; slug: string }
  | { name: 'edit'; slug: string }
  | { name: 'compare'; a?: string; b?: string }

export function parseHash(hash: string): Route {
  const [path, query = ''] = hash.replace(/^#/, '').split('?')
  const parts = path.split('/').filter(Boolean)
  if (parts[0] === 'new') return { name: 'new' }
  if (parts[0] === 'compare') {
    const params = new URLSearchParams(query)
    return { name: 'compare', a: params.get('a') ?? undefined, b: params.get('b') ?? undefined }
  }
  if (parts[0] === 'a' && parts[1]) {
    return parts[2] === 'edit' ? { name: 'edit', slug: parts[1] } : { name: 'detail', slug: parts[1] }
  }
  return { name: 'library' }
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parseHash(window.location.hash))
  useEffect(() => {
    const onChange = () => setRoute(parseHash(window.location.hash))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}

export const go = (hash: string) => {
  window.location.hash = hash
}
