import { demo, scenarioQuery, type Scenario } from './demo'

const liveBase = import.meta.env.VITE_API_BASE_URL || (import.meta.env.DEV ? 'http://127.0.0.1:8000' : '')
const samLive = import.meta.env.MODE === 'live'
const baseUrl = demo ? '/simulation' : samLive ? '/live' : liveBase.replace(/\/+$/, '')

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

export class RequestFailure extends Error {
  status: number
  constructor(status: number) { super('Request failed'); this.status = status }
}

export async function requestJson<T>(
  path: string,
  validate: (value: unknown) => value is T,
  body: string | undefined,
  signal: AbortSignal,
  structuredError?: number,
): Promise<T> {
  const controller = new AbortController()
  const cancel = () => controller.abort()
  signal.throwIfAborted()
  signal.addEventListener('abort', cancel, { once: true })
  const timer = setTimeout(cancel, import.meta.env.DEV && !demo && !samLive ? 10500 : 26000)
  let responseStatus: number | undefined
  try {
    const response = await fetch(baseUrl + path, {
      ...(body ? { method: 'POST', body, headers: { 'Content-Type': 'application/json' } } : {}),
      signal: controller.signal, cache: 'no-store', credentials: 'omit',
    })
    const mode = response.headers.get('x-winterguard-mode')
    if ((demo && mode !== 'synthetic') || (samLive && mode !== 'live') || (!demo && mode === 'synthetic')) {
      throw new RequestFailure(502)
    }
    if (!response.ok && response.status !== structuredError) throw new RequestFailure(response.status)
    if (!response.ok) responseStatus = response.status
    const data: unknown = await response.json()
    if (!validate(data)) throw new SyntaxError()
    if (structuredError && record(data) && (data.status === 'provider_unavailable') !== !response.ok) throw new SyntaxError()
    return data
  } catch (error) {
    if (controller.signal.aborted) throw new RequestFailure(504)
    if (error instanceof SyntaxError) throw new RequestFailure(responseStatus ?? 502)
    if (error instanceof TypeError) throw new Error('Could not reach WinterGuard. Check your connection and try again.', { cause: error })
    throw error
  } finally {
    clearTimeout(timer)
    signal.removeEventListener('abort', cancel)
  }
}

export const getHealth = (signal: AbortSignal) => requestJson('/health', isHealth, undefined, signal)
export type Point = { latitude: number, longitude: number }
export type City = Point & { feature_code?: string | null, city_alternative?: boolean, id: number, name: string, region: string | null, country: string | null, country_code: string | null }
type Source = { time_utc: string | null, timezone: string | null }
const readings = ['temperature_c', 'apparent_temperature_c', 'relative_humidity_pct', 'wind_speed_kmh', 'visibility_m', 'us_aqi'] as const
export type ConditionsData = Record<typeof readings[number], number | null> & {
  status: 'complete' | 'partial', weather: Source, air_quality: Source, us_aqi_category: string | null
}

export function record(value: unknown): value is Record<string, unknown> {
  return !!value && typeof value === 'object'
}
function nullable(value: unknown) { return value === null || typeof value === 'string' }

function isCities(value: unknown): value is { results: City[] } {
  return record(value) && Array.isArray(value.results) && value.results.every(city =>
    record(city) && Number.isInteger(city.id) && typeof city.name === 'string'
    && Number.isFinite(city.latitude) && Number.isFinite(city.longitude)
    && [city.region, city.country, city.country_code].every(nullable))
}

function isSource(value: unknown) {
  return record(value) && nullable(value.timezone) && (value.time_utc === null ||
    (typeof value.time_utc === 'string' && Number.isFinite(Date.parse(value.time_utc))))
}

function isCurrent(value: unknown): value is ConditionsData {
  return record(value) && value.kind === 'current_estimate' && ['complete', 'partial'].includes(String(value.status))
    && readings.every(key => value[key] === null || Number.isFinite(value[key]))
    && nullable(value.us_aqi_category) && isSource(value.weather) && isSource(value.air_quality)
}

export const findCities = (query: string, signal: AbortSignal) =>
  requestJson('/api/v1/locations?query=' + encodeURIComponent(query), isCities, undefined, signal)

export const getCurrent = ({ latitude, longitude, scenario }: Point & { scenario?: Scenario }, signal: AbortSignal) =>
  requestJson('/api/v1/current' + scenarioQuery(scenario), isCurrent, JSON.stringify({ latitude, longitude }), signal)
