import { useEffect } from 'react'

/**
 * Triggers `callback` immediately, every `intervalMs` (default 15s) when the tab
 * is visible, and whenever the user clicks Refresh or focuses the window.
 */
export function useRealtimeSync(callback: () => void, intervalMs = 15000) {
  useEffect(() => {
    const onSync = () => callback()
    const onFocus = () => callback()
    window.addEventListener('thecure:sync', onSync)
    window.addEventListener('focus', onFocus)
    const timer = window.setInterval(() => {
      if (document.visibilityState === 'visible') {
        callback()
      }
    }, intervalMs)
    return () => {
      window.removeEventListener('thecure:sync', onSync)
      window.removeEventListener('focus', onFocus)
      window.clearInterval(timer)
    }
  }, [callback, intervalMs])
}
