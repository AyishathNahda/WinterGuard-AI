import { useEffect, useRef, useState } from 'react'
import { findCities, type City } from './api'
import { Icon } from './Icon'
import type { LocationControl } from './useLocation'

function CitySearch({ select }: { select: (city: City) => void }) {
  const [query, setQuery] = useState('')
  const [cities, setCities] = useState<City[]>([])
  const [message, setMessage] = useState('')
  const [retry, setRetry] = useState(0)
  const [failed, setFailed] = useState(false)
  const term = query.trim()
  useEffect(() => {
    if (term.length < 2 || /\d/.test(term) || !/\p{L}/u.test(term)) return
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      try {
        const { results } = await findCities(term, controller.signal)
        if (controller.signal.aborted) return
        setCities(results)
        setMessage(results.some(city => city.city_alternative)
          ? 'We could not verify the neighbourhood. You can use a city centre instead for an approximate forecast.'
          : results.length ? 'Check the country and region before choosing.'
          : 'No verified match. Try a different spelling, search for a nearby city and country, or use your current location.')
      } catch {
        if (controller.signal.aborted) return
        setFailed(true)
        setMessage('City search is unavailable. Please try again.')
      }
    }, 350)
    return () => { clearTimeout(timer); controller.abort() }
  }, [query, term, retry])
  return <>
    <label htmlFor="city">Search by city or neighbourhood</label>
    <input id="city" type="search" autoComplete="off" maxLength={80} value={query}
      placeholder="Place, city or country" aria-describedby="results" onChange={event => {
        const value = event.target.value
        setCities([])
        setFailed(false)
        setQuery(value)
        setMessage(!value.trim() ? '' : value.trim().length < 2 ? 'Enter at least two letters.'
          : /\d/.test(value) || !/\p{L}/u.test(value) ? 'Use a city name without a street address.' : 'Searching…')
      }}/>
    <p role="status" id="results">{message}</p>
    {failed && <button className="textButton" onClick={() => {
      setRetry(retry + 1); setFailed(false); setMessage('Searching…')
    }}>Retry search</button>}
    <ul>{cities.map(city => <li key={city.id}><button onClick={() => select(city)}>
      <Icon name="pin" size={18}/><span>
        {city.city_alternative && <strong className="block warning">Approximate city alternative</strong>}
        {city.feature_code === 'PPLX' && <span className="block district">District or neighbourhood</span>}
        {[city.name, city.region, city.country || city.country_code].filter(Boolean).join(', ')}
      </span>
    </button></li>)}</ul>
  </>
}

export function LocationPicker({ location }: { location: LocationControl }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [opened, setOpened] = useState(false)
  const label = location.state.place?.label ?? 'Choose location'
  return <>
    <button className="location" aria-haspopup="dialog" aria-label={location.state.place ? 'Change location, ' + label : label}
      onClick={() => { setOpened(true); dialog.current?.showModal() }}>
      <Icon name="pin"/><span>{label}</span><Icon name="down" size={17}/>
    </button>
    <dialog className="picker" ref={dialog} aria-labelledby="pick" onClose={() => setOpened(false)}>
      <div className="flex items-center justify-between"><h2 id="pick">Choose location</h2>
        <button onClick={() => dialog.current?.close()} aria-label="Close location picker"><Icon name="close"/></button>
      </div>
      <p>Use your position once per visit with permission. Only rounded coordinates are sent for estimates. Your approximate city is matched on this device.</p>
      <button className="locate" onClick={() => { dialog.current?.close(); location.detect() }}>
        <Icon name="pin"/>Use current location
      </button>
      {opened && <CitySearch select={city => {
        dialog.current?.close()
        location.choose({ ...city, label: [city.name, city.country || city.country_code].filter(Boolean).join(', ') + (city.city_alternative ? ' (city centre)' : '') })
      }}/>}
    </dialog>
  </>
}
