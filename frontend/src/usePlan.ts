import { useCallback, useEffect, useRef, useState } from 'react'
import { RequestFailure } from './api'
import { getPlan, type Plan, type Selection } from './plans'
import type { Place } from './useLocation'

type Outcome = { kind: 'empty' | 'loading' } | { kind: 'error', message: string }
  | { kind: 'result', plan: Plan }

function message(error: unknown) {
  if (error instanceof RequestFailure) {
    switch (error.status) {
      case 429: return 'The planner is busy. Wait a minute before trying again.'
      case 422: return 'Check your location and activity choices before trying again.'
      case 503: return 'A forecast provider is unavailable. Please try again later.'
      case 504: return 'The forecast request timed out. Please try again.'
      default: return 'We could not verify the forecast response. Please try again.'
    }
  }
  return 'We could not reach the planner. Check your connection and try again.'
}

export function usePlan() {
  const [outcome, setOutcome] = useState<Outcome>({ kind: 'empty' })
  const active = useRef<AbortController | null>(null)
  const clear = useCallback(() => {
    active.current?.abort()
    active.current = null
    setOutcome({ kind: 'empty' })
  }, [])
  useEffect(() => () => active.current?.abort(), [])

  async function submit(place: Place, selection: Selection) {
    if (active.current) return
    const controller = new AbortController()
    active.current = controller
    setOutcome({ kind: 'loading' })
    try {
      const plan = await getPlan({
        ...selection, latitude: place.latitude, longitude: place.longitude,
        location_label: place.label.length <= 100 && place.label !== 'Current location' ? place.label : undefined,
      }, controller.signal, place.scenario)
      if (!controller.signal.aborted) setOutcome({ kind: 'result', plan })
    } catch (error) {
      if (!controller.signal.aborted) setOutcome({ kind: 'error', message: message(error) })
    } finally {
      if (controller === active.current) active.current = null
    }
  }
  return { outcome, clear, submit }
}

export type Planning = ReturnType<typeof usePlan>
