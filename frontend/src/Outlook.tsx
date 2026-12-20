import { useEffect, useRef } from 'react'
import { demo } from './demo'
import { Icon } from './Icon'
import { activities, type Plan, type Recommendation } from './plans'
import type { Planning } from './usePlan'

function format(instant: string, zone: string, part: 'date' | 'clock' | 'both') {
  const day = { weekday: 'short', month: 'short', day: 'numeric' } as const
  const clock = { hour: 'numeric', minute: '2-digit', hour12: true } as const
  return new Intl.DateTimeFormat('en-GB', {
    timeZone: zone, ...(part === 'clock' ? {} : day), ...(part === 'date' ? {} : clock),
  }).format(new Date(instant)).replace(/am|pm/i, text => text.toUpperCase())
}

function range(w: Recommendation, zone: string) {
  const start = format(w.start_utc, zone, 'date')
  const end = format(w.end_utc, zone, 'date')
  return format(w.start_utc, zone, 'clock') + ' – ' + format(w.end_utc, zone, start === end ? 'clock' : 'both')
}

function points(n: number) {
  return n.toLocaleString('en-GB', { maximumFractionDigits: 2 })
}

const activityNames = {
  walking: 'walk', outdoor_exercise: 'outdoor workout', errands: 'errand run',
  commuting: 'commute', other: 'outdoor activity',
}

function forecastSummary(w: Recommendation) {
  const rows = w.evidence
  const peak = rows.reduce((a, b) => b.us_aqi > a.us_aqi ? b : a)
  const coldest = Math.min(...rows.map(r => r.apparent_temperature_c))
  const rain = Math.max(...rows.map(r => r.precipitation_probability_pct))
  const wind = Math.max(...rows.map(r => r.wind_speed_kmh))
  const visibility = Math.min(...rows.map(r => r.visibility_m))
  return <div className="forecastSummary">
    <p className={peak.us_aqi > 100 ? 'caution' : ''}>
      <strong>Forecast US AQI {peak.us_aqi}</strong> · {peak.us_aqi_category}
      {peak.us_aqi > 100 && <span className="block">Air pollution is elevated. Check local advisories and consider an indoor option.</span>}
    </p>
    <p>{rows.length > 1 ? 'Lowest feels-like temperature ' : 'Feels like '}{coldest} °C · Wind {rows.length > 1 && 'up to '}{wind} km/h</p>
    <p>Chance of precipitation {rows.length > 1 && 'up to '}{rain}% · Visibility {rows.length > 1 && 'down to '}{visibility < 1000 ? visibility + ' m' : points(visibility / 1000) + ' km'}</p>
    {rows.some(row => row.completeness === 'partial') && <p className="caution">Some supporting forecast measurements are missing.</p>}
  </div>
}

function WindowResult({ plan }: { plan: Plan & { status: 'recommended' } }) {
  const { primary: w, timezone: zone } = plan
  const date = format(w.start_utc, zone, 'date')
  const today = format(plan.reference_utc, zone, 'date')
  const compare = demo && plan.preferences.includes('air_quality') ? plan.alternatives[0] : undefined
  const peakAqi = (window: Recommendation) => Math.max(...window.evidence.map(row => row.us_aqi))
  const lower = plan.alternatives.some(alt => w.score < alt.score)
  return <>
    <div className="recommended">
      <strong>Best match for your {plan.duration_minutes}-minute {activityNames[plan.activity]}</strong>
      <p>{!demo && date === today && 'Today · '}{date}</p>
      <h3>{range(w, zone)}</h3>
      <p>Local time · {zone.replaceAll('_', ' ')}</p>
    </div>
    {compare && peakAqi(w) < peakAqi(compare) ?
      <p>With extra weight on air quality, the best match has a peak US AQI of <strong>{peakAqi(w)}</strong>,
        compared with {peakAqi(compare)} at {format(compare.start_utc, zone, 'both')}.</p> :
      <p>{lower ? 'This time has the lowest overall concern among the options shown.' :
      'This time was the best match we found for your choices.'} The comparison includes air quality, cold, wind and precipitation.</p>}
    <div className="concern"><strong>RiskShield concern · {points(w.score)} / 100</strong>
      <p>Lower scores mean less concern. Conditions can still change.</p></div>
    {forecastSummary(w)}
  </>
}

function noMatch(plan: Plan) {
  const flags = plan.safeguard_flags
  if (plan.status === 'provider_unavailable') return ['Forecast temporarily unavailable',
    'We could not get both the weather and air quality forecasts. Please try again shortly.']
  if (plan.reason === 'insufficient_forecast_evidence') return ['Some forecast information is missing',
    'There is not enough reliable information to compare times for this activity. Check again after the next forecast update.']
  if (plan.reason === 'no_valid_window_in_period') return ['No time left in this period',
    'The remaining forecast does not include enough time for your whole activity in this period. Try another time of day.']
  const reasons = [
    flags.includes('aqi_preference') ? 'air pollution above the limit for your air quality preference' :
      flags.includes('aqi_all_profiles') && 'high air pollution',
    flags.includes('extreme_cold') && 'extreme cold',
    flags.includes('strong_wind') && 'strong winds',
    flags.includes('low_visibility') && 'low visibility',
    flags.some(f => f.startsWith('severe_weather')) && 'severe weather',
  ].filter(Boolean)
  const missing = flags.includes('visibility_unverified')
  if (missing && !reasons.length && plan.reason === 'independent_safeguard') {
    return ['Visibility could not be checked', 'We need a visibility forecast to suggest a time. Please check again later.']
  }
  const reason = reasons.length ? 'The forecast includes ' + reasons.join(' and ') + '.' :
    'The forecast shows too much environmental concern during the available times.'
  return ['No favourable time found', 'We could not find a suitable time for your ' + activityNames[plan.activity]
    + '. ' + reason + (missing ? ' Visibility was also missing for some hours.' : '')
    + ' Consider an indoor alternative or check again when the forecast updates.']
}

function ForecastResult({ plan, label }: { plan: Plan, label?: string }) {
  const zone = plan.timezone ?? 'UTC'
  const [title, explanation] = plan.primary ? [] : noMatch(plan)
  return <>
    <p className="planContext">{demo && 'Synthetic demo · '}{label} · {activities[plan.activity]} · {plan.duration_minutes} min</p>
    {plan.status === 'recommended' ? <>
      <WindowResult plan={plan}/>
      {plan.alternatives.length > 0 && <div className="alternatives">
        <h4>Other times to consider</h4>
        {plan.alternatives.map(w => <details key={w.start_utc}>
          <summary>{format(w.start_utc, zone, 'date')} · {range(w, zone)}
            <span className="block">Concern {points(w.score)} / 100{w.overlaps_previous && ' · Overlapping time'}</span>
            {w.evidence.some(r => r.us_aqi > 100) && <span className="block warning">Elevated air pollution</span>}
          </summary>
          {forecastSummary(w)}
        </details>)}
      </div>}
    </> : <>
      <h3 className="warning">{title}</h3><p>{explanation}</p>
      {plan.status === 'provider_unavailable' && <Retry/>}
    </>}
    {plan.status !== 'provider_unavailable' && <p className="sources">
      {demo ? 'Simulated forecast · AWS SAM Local · ' : 'Forecasts from Open-Meteo and CAMS. Checked '}{format(plan.reference_utc, zone, 'both')} ({zone}).
    </p>}
  </>
}

function Retry() {
  return <button className="textButton" type="submit" form="planner"><Icon name="reset" size={17}/>Retry plan</button>
}

export function Outlook({ outcome, label }: { outcome: Planning['outcome'], label?: string }) {
  const panel = useRef<HTMLElement>(null)
  useEffect(() => {
    if (outcome.kind === 'empty') return
    const node = panel.current
    if (node && (outcome.kind === 'loading' || document.activeElement === document.body || document.activeElement === node)) {
      node.focus({ preventScroll: true })
      node.scrollIntoView({ block: outcome.kind === 'loading' ? 'nearest' : 'start' })
    }
  }, [outcome])
  return <section ref={panel} tabIndex={-1} aria-label="RiskShield outlook"
    className={'panel outlook ' + (outcome.kind === 'empty' ? '' : outcome.kind)}>
    <h2><Icon name="shield" size={26}/>RiskShield outlook</h2>
    <span className="sr-only" role="status">{outcome.kind === 'result' && (outcome.plan.primary
      ? 'Your recommended time is ready.' : noMatch(outcome.plan)[0])}</span>
    {outcome.kind === 'loading' ? <p role="status">Checking hourly forecasts and comparing activity times…</p>
      : outcome.kind === 'error' ? <><p role="alert" className="warning">{outcome.message}</p><Retry/></>
      : outcome.kind === 'result' ? <ForecastResult plan={outcome.plan} label={label}/>
      : <div className="empty">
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