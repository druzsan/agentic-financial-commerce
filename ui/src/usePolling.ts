import { useCallback, useEffect, useRef, useState } from 'react'

/**
 * Load data now and then again every few seconds, so that the views of the customer and of
 * the provider show what the other side just did.
 *
 * `key` names what is loaded. When it changes, the old data is no longer shown.
 */
export function usePolling<T>(key: string, load: () => Promise<T>, everyMs = 2000) {
  const [loaded, setLoaded] = useState<{ key: string; data?: T; error?: string }>({ key })
  const latestLoad = useRef(load)
  useEffect(() => {
    latestLoad.current = load
  })

  const refresh = useCallback(
    () =>
      latestLoad.current().then(
        (data) => setLoaded({ key, data }),
        (problem: Error) => setLoaded({ key, error: problem.message }),
      ),
    [key],
  )

  useEffect(() => {
    void refresh()
    const timer = setInterval(() => void refresh(), everyMs)
    return () => clearInterval(timer)
  }, [refresh, everyMs])

  const current = loaded.key === key ? loaded : { key }
  return { data: current.data ?? null, error: current.error ?? null, refresh }
}
