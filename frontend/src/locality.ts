import type { Point } from './api'

type Centre = [latitude: number, longitude: number, name: string, country: string, population: number, capital: boolean]
let index: Promise<Centre[]> | undefined

function loadCities() {
  // Only the static file is requested. Positions stay out of this lookup.
  index ??= fetch(import.meta.env.BASE_URL + 'localities.json', { credentials: 'omit' })
    .then(response => {
      if (!response.ok) throw new Error()
      return response.json()
    }).catch(error => { index = undefined; throw error })
  return index
}

export async function nearbyCity(point: Point, signal: AbortSignal): Promise<string | undefined> {
  try {
    const rows = await loadCities()
    if (signal.aborted) return
    const scale = Math.cos(point.latitude * Math.PI / 180)
    const candidates: { name: string, km: number, large: boolean }[] = []
    let country: string | undefined
    for (const [lat, lon, name, code, population, capital] of rows) {
      if (Math.abs(lat - point.latitude) > 0.1) continue
      const dx = Math.abs(lon - point.longitude)
      const km = 111.2 * Math.hypot(lat - point.latitude, Math.min(dx, 360 - dx) * scale)
      if (km > 10) continue
      if (country && country !== code) return
      country = code
      candidates.push({ name, km, large: capital || population >= 250000 })
    }
    if (!country) return
    const [closest] = candidates.sort((a, b) => a.km - b.km)
    // Preserve a close town centre. Otherwise favour an established city within
    // four additional kilometres over an obscure nearby settlement.
    const city = closest.km <= 2 ? closest : candidates.find(c => c.large && c.km <= closest.km + 4) ?? closest
    const region = new Intl.DisplayNames(['en'], { type: 'region', fallback: 'none' }).of(country)
    if (region) return city.name + ', ' + region
  } catch { /* A missing label must never block forecasts. */ }
}
