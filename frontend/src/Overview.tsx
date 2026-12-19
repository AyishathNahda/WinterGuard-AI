import { useEffect, useState } from 'react'
import { Icon, type SymbolName } from './Icon'
import type { ConditionsData } from './api'
import type { LocationControl } from './useLocation'

type Reading = Exclude<keyof ConditionsData, 'weather' | 'air_quality' | 'status' | 'us_aqi_category'>
const metrics: [SymbolName, string, Reading, string][] = [
  ['temperature', 'Temperature', 'temperature_c', '°C'], ['cold', 'Feels like', 'apparent_temperature_c', '°C'],
  ['air_quality', 'US AQI', 'us_aqi', ''], ['humidity', 'Humidity', 'relative_humidity_pct', '%'],
  ['wind', 'Wind', 'wind_speed_kmh', 'km/h'], ['visibility', 'Visibility', 'visibility_m', 'km'],
]

function LocalTime({ source }: { source: ConditionsData['weather'] }) {
  if (!source.time_utc) return 'Unavailable'
  const date = new Date(source.time_utc)
  let label
  try {
    label = date.toLocaleString('en-GB', {
      timeZone: source.timezone || 'UTC', day: 'numeric', month: 'short',
      hour: '2-digit', minute: '2-digit', timeZoneName: 'short',
    })
  } catch { label = date.toUTCString() }
  return <time dateTime={source.time_utc}>{label}</time>
}

function Freshness({ data }: { data: ConditionsData }) {
  const [now, setNow] = useState(Date.now)
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), 60000)
    return () => clearInterval(timer)
  }, [])
  const stale = [data.weather, data.air_quality].some(s => s.time_utc && now - Date.parse(s.time_utc) > 65 * 60000)
  const aqi = data.us_aqi
  return <div className="freshness">
    <div className={aqi === null ? '' : aqi >= 151 ? 'high' : aqi > 50 ? 'warning' : 'good'}>
      US AQI · {data.us_aqi_category ?? 'Unavailable'}
    </div>
    <div>Weather · <LocalTime source={data.weather}/></div>
    <div>Air quality · <LocalTime source={data.air_quality}/></div>
    {stale && <strong className="warning" role="status">Older estimates. Refresh for current conditions.</strong>}
    <div>Open-Meteo and CAMS</div>
  </div>
}

function reading(key: Reading, value: number | null | undefined, unit: string) {
  if (value == null) return <><span className="sr-only">Unavailable</span><span aria-hidden="true">— {unit}</span></>
  if (key === 'visibility_m' && value < 1000) return value + ' m'
  return (key === 'visibility_m' ? (value / 1000).toFixed(1) : value) + ' ' + unit
}

export function Conditions({ location }: { location: LocationControl }) {
  const { state, choose, detect } = location
  const data = state.stage === 'ready' ? state.data : null
  const busy = state.stage === 'detecting' || state.stage === 'loading'
  return <section className="panel conditions">
    <h2><Icon name="weather" size={28}/>Current conditions</h2>
    <p role="status" className={state.stage === 'blocked' || state.stage === 'failed' ? 'warning' : ''}>
      {state.stage === 'ready' ? 'Outdoor estimates · ' + state.place.label : state.message}
      {data?.status === 'partial' && <span className="block warning">Some measurements are unavailable.</span>}
    </p>
    {!state.place && !busy && <>
      <button className="locate" onClick={detect}><Icon name="pin"/>Use current location</button>
      <p className="privacy">One check per visit with permission. Only rounded coordinates are sent. Or choose a city above.</p>
    </>}
    <dl className="metrics" aria-busy={busy}>
      {metrics.map(([icon, label, key, unit]) => <div key={icon}>
        <dt><Icon name={icon}/>{label}</dt>
        <dd>{reading(key, data?.[key], unit)}</dd>
      </div>)}
    </dl>
    {data && <Freshness data={data}/>}
    {state.place && !busy && <button className="textButton refresh" onClick={() => choose(state.place)}>
      <Icon name="reset" size={17}/>{state.stage === 'failed' || data?.status === 'partial' ? 'Retry' : 'Refresh'}
    </button>}
  </section>
}

type Recommendation = {
  window: string, score: number, explanation: string, alternatives: string[],
  contributions: string[], evidence: string[], limitations: string[],
}

type Outcome = { kind: 'empty' } | { kind: 'excluded', reason: string }
  | { kind: 'recommended', plan: Recommendation }

function Details({ title, items }: { title: string, items: string[] }) {
  if (!items.length) return null
  return <details><summary>{title}</summary><ul>{items.map(item => <li key={item}>{item}</li>)}</ul></details>
}

function WindowResult({ plan }: { plan: Recommendation }) {
  return <>
    <h3>{plan.window}</h3>
    <strong>Concern score {plan.score} / 100</strong>
    <p>{plan.explanation}</p>
    <Details title="Alternative times" items={plan.alternatives}/>
    <Details title="Environmental contributions" items={plan.contributions}/>
    <Details title="Forecast evidence" items={plan.evidence}/>
    <Details title="Limitations" items={plan.limitations}/>
  </>
}

export function Outlook({ outcome }: { outcome: Outcome }) {
  return <section className="panel outlook" aria-live="polite">
    <h2><Icon name="shield" size={26}/>RiskShield outlook</h2>
    {outcome.kind === 'recommended' ? <WindowResult plan={outcome.plan}/> :
      outcome.kind === 'excluded' ? <>
        <h3 className="warning">No clearly favourable window</h3><p>{outcome.reason}</p>
      </> : <div className="empty">
        <svg viewBox="0 0 168 85" width="168" aria-hidden="true">
          <circle cx="86" cy="43" r="40" fill="#e3f3fa"/>
          <circle cx="111" cy="24" r="11" fill="#ffcd81"/>
          <path d="m23 68 37-42 18 21 19-17 40 38" fill="#a2cde3"/>
          <path d="m40 49 20-23 17 20-11-6-6 5-5-6" fill="white"/>
          <path d="M8 72Q48 48 87 62t71 9" fill="#cae7ef"/>
          <path d="M31 67q68 20 113-6l15 12H21" fill="#9bcedd"/>
          <path d="M80 68V10" stroke="#1a4660" strokeWidth="5" strokeLinecap="round"/>
          <path d="M72 15h33l9 8-9 8H72z" fill="#00877f"/>
          <path d="M88 36H56l-8 8 8 8h32z" fill="#276280"/>
          <path d="M15 69 26 44l11 25zm104 0 13-35 13 35z" fill="#357c83"/>
          <path d="M35 72 43 53l8 19zm102-1 10-22 10 22z" fill="#17465e"/>
        </svg>
        <h3>No activity plan yet</h3>
        <p>RiskShield compares forecast conditions with your preferences to find a suitable time outdoors.</p>
      </div>}
  </section>
}