export const demo = import.meta.env.MODE === 'demo'
export const scenarios = {
  winter: 'Cold morning, clearing skies',
  smog: 'Persistent air pollution',
  snow: 'Heavy snow and low visibility',
}
export type Scenario = keyof typeof scenarios

export function demoPlace(scenario: Scenario) {
  return { label: 'Toronto, Canada', latitude: 43.65, longitude: -79.38, scenario }
}

export function scenarioQuery(scenario?: Scenario) {
  return demo ? '?scenario=' + (scenario ?? 'winter') : ''
}
