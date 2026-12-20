import { useRef } from 'react'
import { Alpine } from './Alpine'
import { Icon } from './Icon'
import { Conditions } from './Overview'
import { Outlook } from './Outlook'
import { Planner } from './Planner'

import { useLocation, type LocationControl } from './useLocation'
import { usePlan } from './usePlan'
import { demo, demoPlace, scenarios } from './demo'
import { LocationPicker } from './LocationPicker'

function Header({ location }: { location: LocationControl }) {
  const help = useRef<HTMLDialogElement>(null)
  return <header>
    <div className="wrap bar">
      <div className="brand">
        <svg width="40" height="44" viewBox="0 0 40 44" aria-hidden="true">
          <path fill="#00796f" d="M20 0 39 7v12q0 15-19 25Q1 34 1 19V7Z"/>
          <path fill="#103650" d="M20 0 1 7v12q0 15 19 25Z"/>
          <g stroke="white" strokeWidth="2" strokeLinecap="round" fill="none">
            {[0,60,120].map(angle => <path key={angle} transform={`rotate(${angle} 20 20)`}
              d="M20 7v26M16 10l4 4 4-4M16 30l4-4 4 4"/>)}
          </g>
        </svg>
        <span>WinterGuard <b>AI</b></span>
      </div>
      {demo ? <label className="scenario">Winter scenario
        <select value={location.state.place?.scenario ?? 'winter'} onChange={event => {
          const key = event.target.value
          if (key === 'winter' || key === 'smog' || key === 'snow') location.choose(demoPlace(key))
        }}>
          {Object.entries(scenarios).map(([key, title]) => <option key={key} value={key}>{title}</option>)}
        </select>
      </label> : <LocationPicker location={location}/>}
      <button className="help" onClick={() => help.current?.showModal()}><Icon name="help"/>How it works</button>
    </div>
    <dialog ref={help} aria-labelledby="guide">
      <div className="flex items-center justify-between"><h2 id="guide">How it works</h2>
        <button onClick={() => help.current?.close()} aria-label="Close guide"><Icon name="close"/></button>
      </div>
      <p>Try the planner by choosing an activity, duration and time of day. Select conditions you want RiskShield to give extra weight.</p>
      <p>RiskShield compares hourly forecasts. Lower scores mean less environmental concern. A window can still be excluded for severe conditions or missing evidence.</p>
      {demo ? <p>Compare three fictional winter days in Toronto. Change a preference and generate a new plan to see how the same measurements rank differently.</p> : <p>Current conditions are outdoor model estimates. Select a city or allow a one-time location check. Generate a plan to compare future activity times separately from current conditions.</p>}
    </dialog>
  </header>
}

export default function App() {
  const planning = usePlan()
  const location = useLocation(planning.clear)
  return <>
    <Header location={location}/>
    <main className="wrap">
      {demo && <div className="demoBanner"><strong>Synthetic demo</strong>
        <span>Toronto, Canada · 20 Dec 2026 · 6:00 AM</span>
        <span>AWS SAM Local · Simulated weather and air quality</span></div>}
      <div className="hero">
        <Alpine/>
        <div><h1>Plan your time outdoors</h1>
          <p>Personalise your outing around winter weather, air quality and what matters to you.</p>
        </div>
      </div>
      <div className="layout">
        <Planner place={location.state.place} planning={planning}/>
        <div className="flex flex-col gap-6"><Conditions location={location}/><Outlook outcome={planning.outcome} label={location.state.place?.label}/></div>
      </div>
    </main>
    <footer className="wrap">
      <p>RiskShield is an experimental environmental comparison score. It cannot guarantee safety.</p>
      {demo ? <p>Fictional measurements for demonstration only. No device location or live forecasts are used.</p> : <>
      <p>We use rounded coordinates for estimates. We do not store your location or preferences.</p>
      <p>Weather and air quality · <a href="https://open-meteo.com/">Open-Meteo</a> and <a href="https://atmosphere.copernicus.eu/">CAMS</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · Cities via <a href="https://www.geonames.org/">GeoNames</a> (<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>, adapted)</p></>}
    </footer>
  </>
}