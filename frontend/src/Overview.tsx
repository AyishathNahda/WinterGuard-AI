import { useEffect, useState } from 'react'
import { demo } from './demo'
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
    {!demo && stale && <strong className="warning" role="status">Older estimates. Refresh for current conditions.</strong>}
    <div>{demo ? 'Synthetic data · Fixed scenario time' : 'Open-Meteo and CAMS'}</div>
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
    <h2><Icon name="weather" size={28}/>{demo ? 'Simulated conditions' : 'Current conditions'}</h2>
    <p role="status" className={state.stage === 'blocked' || state.stage === 'failed' ? 'warning' : ''}>
      {state.stage === 'ready' ? (demo ? 'Winter scenario · ' : 'Outdoor estimates · ') + state.place.label : state.message}
      {data?.status === 'partial' && <span className="block warning">Some measurements are unavailable.</span>}
    </p>
    {!demo && !state.place && !busy && <>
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
    {(!demo || !data) && state.place && !busy && <button className="textButton refresh" onClick={() => choose(state.place, true)}>
      <Icon name="reset" size={17}/>{state.stage === 'failed' || data?.status === 'partial' ? 'Retry' : 'Refresh'}
    </button>}
  </section>
}
