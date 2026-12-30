// Lives through days on a pretend watch: sleeping, waking, late or missing calls and broken sensors.
// After every event it checks what is on screen against the truth.
import { readFileSync, readdirSync } from 'node:fs'
const code = ['watchface/size.js', 'watchface/index.js'].map(f => readFileSync(process.argv[2] && f.endsWith('index.js') ? process.argv[2] : f, 'utf8')).join('\n').replace(/^import .*$/gm, '').replace(/^export /gm, '')
const size = new Function(readFileSync('watchface/size.js', 'utf8').replace(/^export /gm, '') + '; return { CELL, SPLIT }')()
const assets = new Set(readdirSync('assets/xt', { recursive: true }).map(f => f.replaceAll('\\', '/')))
const strict = (kind, names) => new Proxy(Object.fromEntries(names.split(' ').map(n => [n, n])), { get: (o, k) => { if (k in o) return o[k]; throw Error(`${kind}.${String(k)} does not exist`) } })
const random = seed => () => (seed = (seed * 48271) % 2147483647) / 2147483647
const DAY = 86400000
function live({ days = 1, twelve, seed = 1, broken = {}, early = 0, noMinute, noTimer, noResume, frozen, lag = 300, steps = 0, from = Date.UTC(2026, 11, 29, 0, 0, 5) }) {
  const rnd = random(seed), faults = new Map(); let now = from, awake = true, timers = [], id = 0, minuteCall, delegate, stepCall, count = steps, checks = 0, made = 0
  const fault = what => faults.set(what, (faults.get(what) || 0) + 1)
  const widgets = []
  const check = o => { for (const [k, v] of Object.entries(o)) {
    if (v === undefined || v === null || typeof v === 'number' && !Number.isInteger(v)) fault(`bad value ${k}=${v}`)
    for (const f of [v].flat()) if (/\.png$/.test(f) && !assets.has(f)) fault('missing ' + f)
  } }
  const createWidget = (kind, o) => { made++; check(o); const w = { ...o, kind, on: true, setProperty(k, v) { if (k === 'MORE') { check(v); Object.assign(w, v) } else { check({ [k]: v }); if (k === 'VISIBLE') w.on = v; else w[k.toLowerCase()] = v } } }; widgets.push(w); return w }
  const T = () => new Date(now), sensor = (name, methods) => class { constructor() { made++; if (broken[name] === 'new') throw Error('no ' + name); for (const [k, f] of Object.entries(methods)) this[k] = (...a) => { if (broken[name] === 'throw') throw Error(name); if (broken[name] !== undefined && broken[name] !== 'new' && !k.startsWith('on')) return broken[name].value; return f(...a) } } }
  const args = {
    align: strict('align', 'LEFT CENTER_H'), prop: strict('prop', 'MORE VISIBLE SRC TEXT'), show_level: strict('show_level', 'ONLY_NORMAL ONAL_AOD'),
    widget: strict('widget', 'IMG IMG_LEVEL IMG_TIME TEXT_IMG ARC_PROGRESS FILL_RECT WIDGET_DELEGATE'),
    data_type: broken.charge ? { HEART: 'HEART', STEP: 'STEP', BATTERY: 'BATTERY', UVI: 'UVI', WEATHER_CURRENT: 'WEATHER_CURRENT' } : strict('data_type', 'HEART STEP BATTERY UVI WEATHER_CURRENT BIO_CHARGE'),
    createWidget: (k, o) => { if (k === 'WIDGET_DELEGATE') delegate = o; else return createWidget(k, o) }, Date: { now: () => now },
    Time: class { getHours() { return T().getUTCHours() } getMinutes() { return T().getUTCMinutes() } getSeconds() { return T().getUTCSeconds() } getDay() { return T().getUTCDay() || 7 } getDate() { return T().getUTCDate() } getMonth() { return T().getUTCMonth() + 1 } getHourFormat() { if (broken.format) throw Error('format'); return twelve ? 0 : 1 } getFormatHour() { const h = this.getHours(); return twelve ? h % 12 || 12 : h } onPerMinute(f) { minuteCall = f } },
    Battery: sensor('battery', { getCurrent: () => 50, onChange() {} }),
    Step: sensor('step', { getCurrent: () => count, getTarget: () => 8000, onChange: f => { stepCall = f } }),
    Sleep: sensor('sleep', { updateInfo() {}, getInfo: () => ({ score: 75 }) }),
    Weather: sensor('weather', { getForecast: () => ({ forecastData: { data: [{ index: 7 }] }, tideData: { data: [{ sunrise: { hour: 7, minute: 58 }, sunset: { hour: 16, minute: 40 } }] } }) }),
    setInterval: (f, ms) => { timers.push({ id: ++id, f, ms, at: now + ms }); return id }, WatchFace: f => f.build()
  }
  if (noTimer) delete args.setInterval
  const guard = (name, f) => { try { f && f() } catch (e) { fault(`crash in ${name}: ${e.message}`) } }
  guard('build', () => new Function(...Object.keys(args), noTimer ? 'const setInterval = undefined;\n' + code : code)(...Object.values(args)))
  const look = (when, settled) => {   // the watch itself always draws the right digits; the face decides where
    checks++
    const h = twelve ? T().getUTCHours() % 12 || 12 : T().getUTCHours(), hh = String(h), mm = String(T().getUTCMinutes()).padStart(2, '0')
    const faces = widgets.filter(w => w.kind === 'IMG_TIME' && w.show_level === 'ONLY_NORMAL' && w.on)
    if (faces.length !== 1) return fault(`${faces.length} clocks`)
    for (const w of widgets.filter(w => w.kind === 'IMG_TIME')) {
      if (w.hour_space || w.minute_space || !w.minute_follow || w.minute_startX !== undefined) fault('the code touched the gaps')
      if (settled && w.hour_startX !== Math.round(240 - ((hh.length + 2) * size.CELL + size.SPLIT) / 2) - (hh[0] === '1' ? 10 : 0)) fault('off centre')
    }
    if (settled) {
      const date = ['SUN', 'MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT'][T().getUTCDay()] + T().getUTCDate()
      for (const kind of ['date/', 'date/rest/']) { const shown = widgets.filter(w => w.kind === 'IMG' && w.src.startsWith(kind) && w.src.split('/').length === kind.split('/').length).map(w => w.src.split('/').pop().slice(0, -4)); if (!shown.join('').startsWith(date)) fault('wrong date') }
      if (!broken.step && widgets.filter(w => w.kind === 'IMG' && /^step\/\w+\.png$/.test(w.src)).map(w => w.src.slice(5, -4)).filter(c => c !== 'comma').join('') !== String(Math.min(99999, count))) fault('wrong steps')
      if (!broken.sleep && !widgets.some(w => w.src === 'sleep/19.png')) fault('sleep score missing')
    }
  }
  look('at start', true)
  const end = from + days * DAY; let nextMinute = Math.ceil(now / 60000) * 60000, toggle = now + 20000, woke = now, called = false, today = T().getUTCDate()
  while (now < end) {
    const announce = nextMinute - early, due = awake ? Math.min(...timers.map(t => t.at), Infinity) : Infinity
    now = Math.min(due, called ? nextMinute : announce, toggle)
    if (now === toggle) {
      if (awake) { awake = false; guard('pause', delegate?.pause_call); toggle = now + 1000 + Math.floor(rnd() ** 4 * 5400000); if (rnd() < .3) toggle += 60000 - toggle % 60000 - Math.floor(rnd() * 400) } else {
        look('on waking', false); now += 40; awake = true; woke = now; timers.forEach(t => { t.at = Math.max(t.at, now) }); if (frozen) { minuteCall = stepCall = undefined; timers = [] } else if (!noResume) guard('resume', delegate?.resume_call); look('after waking', !noResume && !frozen); toggle = now + 4000 + Math.floor(rnd() * 200000)
      }
      while (nextMinute <= now) { nextMinute += 60000; called = false }
    } else if (now === due) {
      const t = timers.reduce((a, b) => a.at <= b.at ? a : b); t.at = now + t.ms; guard('timer', t.f); if (now < nextMinute) look('between updates', false)
    } else if (!called && now === announce) { called = true; if (awake && !noMinute) { guard('minute', minuteCall); if (now < nextMinute) look('when announced', false) } }
    if (called && now >= nextMinute) { nextMinute += 60000; called = false; if (awake) { look('as the minute changed', false); if (noTimer) continue } }
    else if (awake && !frozen && now - woke > 5500 && now % 60000 > lag + 5500 && now % 60000 < 59000) look('while on', true)
    if (awake && rnd() < .2) { count = Math.max(0, count + Math.floor(rnd() * 9)); guard('steps', stepCall) }
    if (T().getUTCDate() !== today) { today = T().getUTCDate(); count = steps; if (awake) guard('steps', stepCall) }
  }
  return { faults: [...faults].map(([k, n]) => `${k} x${n}`), checks, made }
}
const cases = {
  'normal, 24 hour': { days: 6 }, 'normal, 12 hour': { days: 6, twelve: true, seed: 7 },
  'minute announced 200 ms early': { days: 3, early: 200, twelve: true, seed: 3 }, 'minute never announced': { days: 3, noMinute: true, seed: 4 },
  'over new year': { days: 3, from: Date.UTC(2026, 11, 30, 12, 0, 1), seed: 5 }, 'leap day': { days: 3, from: Date.UTC(2028, 1, 28, 12, 0, 1), seed: 6 },
  'around 100,000 steps': { days: 2, steps: 99950, seed: 8 }, 'hour format unknown': { days: 6, twelve: true, broken: { format: true }, seed: 12 }, 'hour format unknown, 24 hour': { days: 6, broken: { format: true }, seed: 13 }, 'waking never announced': { days: 6, noResume: true, seed: 21 }, 'waking never announced, 12 hour': { days: 6, noResume: true, twelve: true, seed: 22 }, 'code never runs again': { days: 6, frozen: true, seed: 23 }, 'code never runs again, 12 hour': { days: 6, frozen: true, twelve: true, seed: 24 }, 'no timers': { days: 2, noTimer: true, seed: 11 }, 'no BioCharge': { broken: { charge: true } }
}
for (const name of ['step', 'sleep', 'weather', 'battery']) for (const [how, b] of [['refused', 'new'], ['failing', 'throw'], ['empty', { value: undefined }], ['zero', { value: 0 }]]) if (name !== 'battery' || how !== 'refused') cases[`${name} ${how}`] = { twelve: true, seed: 9, broken: { [name]: b } }
for (let i = 0; i < 40; i++) cases[`random week ${i + 1}`] = { days: 7, seed: 1000 + i * 77 + 9999 * (Number(process.argv[3]) || 0), twelve: i % 2 === 0, early: [0, 40, 200, 900][i % 4], from: Date.UTC(2026, i % 12, 1 + i % 28, i % 24, 7, 3), noMinute: i % 5 === 4 }
let bad = 0, total = 0
for (const [name, c] of Object.entries(cases)) { const r = live(c); total += r.checks; if (r.faults.length) { bad++; console.log('FAIL', name + ':', r.faults.slice(0, 5).join(' | ')) } }
console.log(`${Object.keys(cases).length - bad} of ${Object.keys(cases).length} situations fine, ${total} looks at the screen`)
process.exitCode = bad ? 1 : 0
