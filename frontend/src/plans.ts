import { scenarioQuery, type Scenario } from './demo'
import { requestJson, record, type Point } from './api'

export const activities = {
  walking: 'Walking', outdoor_exercise: 'Outdoor exercise', errands: 'Errands',
  commuting: 'Commuting', other: 'Other outdoor activity',
}
export const preferences = {
  air_quality: 'Air quality', cold: 'Cold', wind: 'Wind', precipitation: 'Precipitation and visibility',
}
export type Preference = keyof typeof preferences
export type Selection = {
  activity: keyof typeof activities
  duration_minutes: 30 | 60 | 120
  period: 'anytime' | 'morning' | 'afternoon' | 'evening'
  preferences: Preference[]
}
export type PlanRequest = Point & Selection & { location_label?: string }
type Component = { component: Preference, total: number, selected: boolean, adjustment: number }
type Evidence = {
  start_utc: string, temperature_c: number | null, apparent_temperature_c: number, wind_speed_kmh: number,
  visibility_m: number, precipitation_probability_pct: number, us_aqi: number, us_aqi_category: string,
  completeness: 'complete' | 'partial', components: Component[]
}
export type Recommendation = {
  start_utc: string, end_utc: string, score: number, peak: number, overlaps_previous: boolean,
  evidence: Evidence[], comparison: string
}
type Source = { retrieved_at_utc: string | null, attribution: string }
const reasons = ['insufficient_forecast_evidence', 'independent_safeguard',
  'elevated_environmental_concern', 'no_valid_window_in_period'] as const
type Reason = typeof reasons[number]
export type Plan = Selection & {
  explanation: string, limitations: string[], weather: Source, air_quality: Source,
  reference_utc: string, safeguard_flags: string[], exclusions: Record<string, number>,
  alternatives: Recommendation[]
} & (
  | { status: 'recommended', primary: Recommendation, timezone: string, reason: null }
  | { status: 'no_clearly_favourable_window' | 'provider_unavailable', primary: null,
      timezone: string | null, reason: Reason }
)

function time(value: unknown) {
  return typeof value === 'string' && /Z$|[+-]\d\d:\d\d$/.test(value) && Number.isFinite(Date.parse(value))
}
function score(value: unknown) {
  return typeof value === 'number' && value >= 0 && value <= 100
}
function evidence(row: unknown) {
  return record(row) && time(row.start_utc) && typeof row.us_aqi_category === 'string'
    && (row.temperature_c === null || Number.isFinite(row.temperature_c))
    && [row.apparent_temperature_c, row.wind_speed_kmh, row.visibility_m, row.us_aqi,
      row.precipitation_probability_pct].every(Number.isFinite)
    && ['complete', 'partial'].includes(String(row.completeness))
    && Array.isArray(row.components) && row.components.length === 4 && row.components.every(c =>
      record(c) && typeof c.component === 'string' && Object.hasOwn(preferences, c.component)
      && score(c.total) && score(c.adjustment) && typeof c.selected === 'boolean')
}
function windowData(value: unknown, duration: number) {
  return record(value) && time(value.start_utc) && time(value.end_utc)
    && Date.parse(String(value.end_utc)) - Date.parse(String(value.start_utc)) === duration * 60000
    && score(value.score) && score(value.peak) && typeof value.overlaps_previous === 'boolean'
    && typeof value.comparison === 'string' && Array.isArray(value.evidence)
    && value.evidence.length === (duration === 120 ? 2 : 1) && value.evidence.every(evidence)
}

function matches(value: unknown, request: PlanRequest): value is Plan {
  if (!record(value) || value.activity !== request.activity || value.duration_minutes !== request.duration_minutes
    || value.period !== request.period || !Array.isArray(value.preferences)
    || value.preferences.length !== request.preferences.length
    || !request.preferences.every(p => Array.isArray(value.preferences) && value.preferences.includes(p))
    || !Array.isArray(value.alternatives) || value.alternatives.length > 2
    || !Array.isArray(value.limitations) || !value.limitations.every(note => typeof note === 'string')
    || !time(value.reference_utc) || !Array.isArray(value.safeguard_flags)
    || !value.safeguard_flags.every(flag => typeof flag === 'string')
    || !record(value.exclusions) || !Object.values(value.exclusions).every(Number.isInteger)
    || typeof value.explanation !== 'string') return false
  for (const source of [value.weather, value.air_quality]) {
    if (!record(source) || typeof source.attribution !== 'string'
      || (source.retrieved_at_utc !== null && !time(source.retrieved_at_utc))) return false
  }
  if (value.timezone !== null) {
    if (typeof value.timezone !== 'string') return false
    try { new Intl.DateTimeFormat('en', { timeZone: value.timezone }) } catch { return false }
  }
  if (value.status === 'recommended') {
    return !!value.timezone && value.reason === null && windowData(value.primary, request.duration_minutes)
      && value.alternatives.every(w => windowData(w, request.duration_minutes))
  }
  return (value.status === 'no_clearly_favourable_window' || value.status === 'provider_unavailable')
    && value.primary === null && !value.alternatives.length && reasons.some(reason => value.reason === reason)
}

export function getPlan(request: PlanRequest, signal: AbortSignal, scenario?: Scenario) {
  return requestJson('/api/v1/plans' + scenarioQuery(scenario), (value): value is Plan => matches(value, request),
    JSON.stringify(request), signal, 503)
}
