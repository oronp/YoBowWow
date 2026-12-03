import { useEffect, useState } from 'react'

/** Loads once on mount. Callers remount (via `key`) when the input changes. */
export function useAsync<T>(load: () => Promise<T>) {
  const [state, setState] = useState<{ data?: T; error?: string; loading: boolean }>({ loading: true })
  useEffect(() => {
    let alive = true
    load()
      .then((data) => alive && setState({ data, loading: false }))
      .catch((e: Error) => alive && setState({ error: e.message, loading: false }))
    return () => {
      alive = false
    }
  }, [load])
  return state
}
