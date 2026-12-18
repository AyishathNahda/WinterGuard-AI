const baseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

export type HealthResponse = {
  name: string
  version: string
  status: 'ok'
}

function isHealth(value: unknown): value is HealthResponse {
  if (!value || typeof value !== 'object') return false
  return 'name' in value && typeof value.name === 'string' && !!value.name.trim()
    && 'version' in value && typeof value.version === 'string' && !!value.version.trim()
    && 'status' in value && value.status === 'ok'
}

async function getJson<T>(
  path: string,
  validate: (value: unknown) => value is T,
  signal: AbortSignal,
): Promise<T> {
  const controller = new AbortController()
  const cancel = () => controller.abort()
  signal.throwIfAborted()
  signal.addEventListener('abort', cancel, { once: true })
  const timer = setTimeout(cancel, 5000)
  try {
    const response = await fetch(baseUrl + path, {
      signal: controller.signal, cache: 'no-store', credentials: 'omit',
    })
    if (!response.ok) throw new Error(`Server returned HTTP ${response.status}.`)
    const data: unknown = await response.json()
    if (!validate(data)) throw new SyntaxError()
    return data
  } catch (error) {
    if (controller.signal.aborted) throw new Error('The request timed out after 5 seconds.', { cause: error })
    if (error instanceof SyntaxError) throw new Error('Unexpected response from the backend.', { cause: error })
    if (error instanceof TypeError) throw new Error('Could not reach the backend. Check that FastAPI is running.', { cause: error })
    throw error
  } finally {
    clearTimeout(timer)
    signal.removeEventListener('abort', cancel)
  }
}

export const getHealth = (signal: AbortSignal) => getJson('/health', isHealth, signal)
