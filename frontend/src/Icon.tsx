const paths = {
  shield: 'M12 2 3 6v5q0 7 9 11 9-4 9-11V6Z M8 12l3 3 5-6',
  pin: 'M12 22s8-8 8-13a8 8 0 1 0-16 0c0 5 8 13 8 13Z M15 9a3 3 0 1 0-6 0 3 3 0 0 0 6 0',
  help: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9a3 3 0 1 1 5 2.2Q12 12.5 12 14 M12 17h.01',
  close: 'M6 6l12 12M6 18 18 6',
  calendar: 'M6 5h12q3 0 3 3v10q0 3-3 3H6q-3 0-3-3V8q0-3 3-3ZM3 10h18M8 3v4m8-4v4m-8 8 3 3 5-5',
  reset: 'M3 4v6h6M3 10a9 9 0 1 1 1.1 7',
  walking: 'M15 4a1.75 1.75 0 1 1-3.5 0A1.75 1.75 0 1 1 15 4ZM5 13l2-4 5-2 4 5 4 1M12 8l-2 6 5 3 2 5M10 14l-2 5-4 3',
  outdoor_exercise: 'M18 4a1.7 1.7 0 1 1-3.4 0A1.7 1.7 0 1 1 18 4ZM5 10l3-4 6 2 3 4 4-2M14 8l-4 6 6 2 1 6M10 14l-3 4-5-1',
  errands: 'M5 8h14l2 13H3ZM8 11V7a4 4 0 1 1 8 0v4',
  commuting: 'M4 17V6q0-4 8-4t8 4v11q0 2-2 2H6q-2 0-2-2ZM4 7h16M4 13h16M8 16h.3M16 16h.3M6 19v3m12-3v3',
  other: 'M5 10a2 2 0 1 0 0 4 2 2 0 1 0 0-4Zm7 0a2 2 0 1 0 0 4 2 2 0 1 0 0-4Zm7 0a2 2 0 1 0 0 4 2 2 0 1 0 0-4Z',
  anytime: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2',
  morning: 'M2 17h20M5 21h14M6 17a6 6 0 0 1 12 0M12 7V2m-3 3 3-3 3 3M3 9l2 2m14 0 2-2',
  afternoon: 'M17 12a5 5 0 1 0-10 0 5 5 0 1 0 10 0ZM12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5',
  evening: 'M20.8 14A9 9 0 0 1 10 3.2 9.4 9.4 0 1 0 20.8 14ZM17 3v6m-3-3h6',
  air_quality: 'M2 8h9a3 3 0 1 0-3-3M2 12h17a3 3 0 1 0-3-3M3 16h10a3 3 0 1 1-3 3',
  wind: 'M5 22V3m0 2 16 3v6L5 17m6-11v10m5-9v8',
  cold: 'M12 2v20M9 4l3 3 3-3M9 20l3-3 3 3M3 7l18 10M3 17 21 7M3 10l4-1-1-4m12 14-1-4 4-1M3 14l4 1-1 4M18 5l-1 4 4 1',
  precipitation: 'M6 15a5 5 0 0 1 0-10 6 6 0 0 1 11 3 4 4 0 1 1 1 8M9 14l-2 5m6-5-3 8m6-4-1 3',
  humidity: 'M12 2S5 11 5 15a7 7 0 1 0 14 0c0-4-7-13-7-13ZM9 15q0 2 2 3',
  visibility: 'M2 12q10-16 20 0-10 16-20 0ZM15 12a3 3 0 1 0-6 0 3 3 0 1 0 6 0',
  temperature: 'M9 13V5a3 3 0 0 1 6 0v8a5 5 0 1 1-6 0ZM12 10v8m6-13h3m-3 4h2',
  weather: 'M7 20a5 5 0 1 1 1-10 6 6 0 0 1 11 2 4 4 0 0 1-1 8ZM5 10a5 5 0 0 1 9-4M9 2v1M2 5l1 1m13-3-1 1',
  check: 'M4 12l5 5L20 6',
  arrow: 'M4 12h16m-7-7 7 7-7 7',
  lock: 'M6 10h12q2 0 2 2v7q0 2-2 2H6q-2 0-2-2v-7q0-2 2-2Zm1 0V7a5 5 0 1 1 10 0v3m-5 4v3',
}

export type SymbolName = keyof typeof paths

export function Icon({ name, size = 21 }: { name: SymbolName, size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor"
    strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d={paths[name]} />
  </svg>
}