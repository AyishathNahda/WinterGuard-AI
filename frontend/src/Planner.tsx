import { Icon, type SymbolName } from './Icon'

import { activities, preferences, type Selection, type Preference } from './plans'
import type { Planning } from './usePlan'
import type { Place } from './useLocation'

type Option = [SymbolName | Selection['duration_minutes'], string]

function selection(form: HTMLFormElement): Selection | null {
  const data = new FormData(form)
  const activity = Object.keys(activities).find((key): key is Selection['activity'] => key === data.get('activity'))
  const duration = Number(data.get('duration'))
  const period = data.get('period')
  if (!activity || (duration !== 30 && duration !== 60 && duration !== 120)
    || (period !== 'anytime' && period !== 'morning' && period !== 'afternoon' && period !== 'evening')) return null
  return { activity, duration_minutes: duration, period,
    preferences: data.getAll('preferences').filter((key): key is Preference =>
      typeof key === 'string' && Object.hasOwn(preferences, key)) }
}

function Choices({ label, name, options, multiple = false }: {
  label: string, name: string, options: Option[], multiple?: boolean
}) {
  return <fieldset className={name}>
    <legend>{label}{multiple && <span>Optional</span>}</legend>
    {multiple && <p>Which conditions matter most to you? Select any that apply.</p>}
    <div className="choices">
      {options.map(([value, text], i) => <label key={value}>
        <input type={multiple ? 'checkbox' : 'radio'} name={name} value={value}
          defaultChecked={!multiple && i === 0} />
        {typeof value === 'string' && <Icon name={value} size={name === 'activity' ? 31 : 20}/>}
        {text}
        <span className="tick"><Icon name="check" size={13}/></span>
      </label>)}
    </div>
  </fieldset>
}

export function Planner({ place, planning }: { place?: Place, planning: Planning }) {
  const { outcome, clear, submit } = planning
  const pending = outcome.kind === 'loading'
  const retry = outcome.kind === 'error' || (outcome.kind === 'result' && outcome.plan.status === 'provider_unavailable')
  return <form className="panel planner" id="planner" onReset={clear} onChange={clear} onSubmit={event => {
    event.preventDefault()
    const choices = selection(event.currentTarget)
    if (place && choices && !pending) void submit(place, choices)
  }}>
    <div className="flex items-center justify-between gap-2">
      <h2><Icon name="calendar" size={26}/>Activity planner</h2>
      <button type="reset" className="textButton"><Icon name="reset" size={17}/>Reset</button>
    </div>
    <Choices label="Activity" name="activity" options={[
      ['walking', 'Walking'], ['outdoor_exercise', 'Outdoor exercise'], ['errands', 'Errands'],
      ['commuting', 'Commuting'], ['other', 'Other'],
    ]}/>
    <Choices label="Duration" name="duration" options={[[30, '30 min'], [60, '1 hour'], [120, '2 hours']]}/>
    <Choices label="Preferred time" name="period" options={[
      ['anytime', 'Anytime'], ['morning', 'Morning'], ['afternoon', 'Afternoon'], ['evening', 'Evening'],
    ]}/>
    <Choices label="Environmental preferences" name="preferences" multiple options={[
      ['air_quality', 'Air quality'], ['cold', 'Cold'], ['wind', 'Wind'], ['precipitation', 'Precipitation'],
    ]}/>
    <button type="submit" disabled={!place || pending} className="generate" aria-describedby="plan-hint">
      {pending ? 'Comparing forecasts…' : retry ? 'Retry my plan' : 'Generate my plan'} <Icon name="arrow"/>
    </button>
    <p id="plan-hint">{place ? 'Hourly forecasts · ' + place.label : 'Choose a location to generate your plan.'}</p>
  </form>
}