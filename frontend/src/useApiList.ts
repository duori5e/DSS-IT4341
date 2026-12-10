import { useEffect, useState } from 'react'

type LoadState = 'loading' | 'ready' | 'error'

export function useApiList<T>(path: string) {
  const [items, setItems] = useState<T[]>([])
  const [state, setState] = useState<LoadState>('loading')
  const [error, setError] = useState('')

  async function load(signal?: AbortSignal) {
    setState('loading')
    setError('')
    try {
      const response = await fetch(path, { signal, headers: { Accept: 'application/json' } })
      if (!response.ok) throw new Error(`API trả về HTTP ${response.status}`)
      const data: unknown = await response.json()
      if (!Array.isArray(data)) throw new Error('Dữ liệu trả về không phải danh sách')
      if (!signal?.aborted) {
        setItems(data as T[])
        setState('ready')
      }
    } catch (cause) {
      if (signal?.aborted) return
      setItems([])
      setState('error')
      setError(cause instanceof Error ? cause.message : 'Không thể tải dữ liệu')
    }
  }

  useEffect(() => {
    const controller = new AbortController()
    void load(controller.signal)
    return () => controller.abort()
  }, [path])

  return { items, state, error, reload: () => void load() }
}
