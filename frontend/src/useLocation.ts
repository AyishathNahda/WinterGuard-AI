import { useCallback, useEffect, useRef, useState } from 'react'
import { getCurrent, type ConditionsData, type Point } from './api'

import { demo, demoPlace, type Scenario } from './demo'
import { nearbyCity } from './locality'

export type Place = Point & { label: string, automatic?: boolean, scenario?: Scenario }
type State = { stage: 'idle' | 'detecting' | 'blocked', message: string, place?: undefined }
  | { stage: 'loading' | 'failed', place: Place, message: string }
  | { stage: 'ready', place: Place, data: ConditionsData }

const denied = 'Location access is blocked. Allow it in your browser settings or search for a city.'
const round = (value: number) => Number(value.toFixed(2))

export function useLocation(clearPlan: () => void) {
  const [state, setState] = useState<State>({ stage: 'idle', message: 'Choose a location for current outdoor estimates.' })
  const active = useRef<AbortController | null>(null)

  const begin = useCallback(() => {
    active.current?.abort()
    active.current = new AbortController()
    return active.current.signal
  }, [])

  const choose = useCallback(({ label, latitude, longitude, automatic, scenario }: Place, refresh = false) => {
    if (!refresh) clearPlan()
    const signal = begin()
    const place = { scenario, label: automatic ? 'Current location' : label, latitude: round(latitude), longitude: round(longitude), automatic }
    setState({ stage: 'loading', place, message: 'Getting current estimates…' })
    getCurrent(place, signal).then(data => {
      if (!signal.aborted) setState({ stage: 'ready', data, place })
    }).catch(() => {
      if (!signal.aborted) setState({ stage: 'failed', place,
        message: 'Current estimates are unavailable. Try again or choose another city.' })
    })
  }, [begin, clearPlan])

  const detect = useCallback(() => {
    clearPlan()
    const signal = begin()
    function fail(message: string) {
      if (!signal.aborted) setState({ stage: 'blocked', message })
    }
    if (!window.isSecureContext) return fail('Location access needs HTTPS or localhost. Search by city instead.')
    if (!navigator.geolocation) return fail('This browser cannot share your location. Search by city instead.')
    setState({ stage: 'detecting', message: 'Finding your location… You can also search by city.' })
    try {
      navigator.geolocation.getCurrentPosition(({ coords }) => {
        if (!signal.aborted) choose({ label: 'Current location', automatic: true, latitude: coords.latitude, longitude: coords.longitude })
      }, error => fail(error.code === 1 ? denied : error.code === 3
        ? 'Location detection timed out. Try again or search by city.'
        : 'Your location is unavailable. Try again or search by city.'),
      { enableHighAccuracy: false, timeout: 10000, maximumAge: 0 })
    } catch { fail('Location access is unavailable. Search by city instead.') }
  }, [begin, choose, clearPlan])

  useEffect(() => {
    if (demo) {
      const timer = setTimeout(() => choose(demoPlace('winter')), 0)
      return () => { clearTimeout(timer); active.current?.abort() }
    }
    const signal = begin()
    async function checkPermission() {
      if (!window.isSecureContext || !navigator.geolocation || !navigator.permissions) return
      try {
        const permission = await navigator.permissions.query({ name: 'geolocation' })
        if (signal.aborted) return
        if (permission.state === 'granted') detect()
        if (permission.state === 'denied') setState({ stage: 'blocked', message: denied })
      } catch { /* Some browsers only support an explicit location request. */ }
    }
    void checkPermission()
    return () => active.current?.abort()
  }, [begin, choose, detect])

  const [named, setNamed] = useState<{ place: Place, label: string }>()
  const place = state.place
  useEffect(() => {
    if (!place?.automatic) return
    const controller = new AbortController()
    nearbyCity(place, controller.signal).then(name => {
      if (name && !controller.signal.aborted) setNamed({ place, label: 'Near ' + name })
    })
    return () => controller.abort()
  }, [place])

  const display: State = named && named.place === place && state.place
    ? { ...state, place: { ...state.place, label: named.label } } : state
  return { state: display, choose, detect }
}

export type LocationControl = ReturnType<typeof useLocation>
