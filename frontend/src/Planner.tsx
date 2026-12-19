import { Icon, type SymbolName } from './Icon'

type Option = [SymbolName | number, string]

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

export function Planner() {
  return <form className="panel planner" onSubmit={event => event.preventDefault()}>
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
    <button type="button" disabled className="generate" aria-describedby="preview">Generate my plan <Icon name="arrow"/></button>
    <p id="preview">Preview only. You can adjust your choices, but live planning isn’t connected yet.</p>
  </form>
}