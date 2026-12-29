// Runs the real face against stand-ins for the watch and saves what it draws, for shots.py.
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs'

const source = ['watchface/size.js', 'watchface/index.js'].map(f => readFileSync(f, 'utf8')).join('\n')
  .replace(/^import .*$/gm, '').replace(/^export /gm, '')

const assets = new Set(readdirSync('assets/xt', { recursive: true }).map(f => f.replaceAll('\\', '/')))

function run(live) {
  const s = { hour: 10, minute: 42, day: 1, date: 28, month: 12, battery: 80, steps: 6540, goal: 10000, heart: 72, temp: 18, uv: 3, sky: 0, forecast: 0, sleep: 84, charge: 78, ...live }
  const names = new Proxy({}, { get: (_, k) => s.old && k === 'BIO_CHARGE' ? undefined : k })
  const drawn = []
  const check = o => { for (const v of Object.values(o).flat()) if (/\.(png|ttf)$/.test(v) && !assets.has(v)) throw Error('Missing ' + v) }
  const createWidget = (kind, o) => {
    check(o)
    const w = { ...o, kind, visible: true, setProperty(k, v) { if (k === 'MORE') { check(v); Object.assign(w, v) } else { check({ v }); w[k.toLowerCase()] = v } } }
    drawn.push(w)
    return w
  }
  class Time { getHours() { return s.hour } getMinutes() { return s.minute } getSeconds() { return Math.floor((s.ms || 0) / 1000) } getHourFormat() { return s.twelve ? 0 : 1 } getFormatHour() { return s.twelve ? s.hour % 12 || 12 : s.hour } getDay() { return s.day } getDate() { return s.date } getMonth() { return s.month } onPerMinute(f) { s.minuteCall = f } }
  class Battery { getCurrent() { return s.battery } onChange() {} }
  class Step { constructor() { if (s.old) throw Error('no permission') } getCurrent() { return s.steps } getTarget() { return s.goal } onChange() {} }
  class Sleep { updateInfo() {} getInfo() { if (s.old) throw Error('no permission'); return { score: s.sleep } } }
  class Weather {
    getForecast() {
      if (s.offline) return undefined
      return { forecastData: { data: [{ index: s.forecast }] }, tideData: { data: [{ sunrise: { hour: 7, minute: 5 }, sunset: { hour: 17, minute: 10 } }] } }
    }
  }
  const args = { align: names, prop: names, show_level: names, widget: names, data_type: names, createWidget, Time, TIME_HOUR_FORMAT_12: 0, Date: { now: () => s.ms || 0 }, setTimeout: (f, ms) => { s.timer = f; s.wait = ms; return 1 }, clearTimeout() {}, Battery, Weather, Step, Sleep, WatchFace: f => f.build() }
  new Function(...Object.keys(args), source)(...Object.values(args))
  if (s.next) { Object.assign(s, s.next); s.minuteCall() }   // a minute later, without a fresh start
  if (s.flip) {   // play a whole minute; the watch changes the digits exactly on the minute, before any of the face's code
    while (s.ms + s.wait < 60000) { s.ms += s.wait; s.timer() }
    s.atFlip = drawn.filter(w => w.kind === 'IMG_TIME').map(w => ({ ...w }))
    s.late = 60000 - s.ms
    s.minuteCall()   // announced early, while the clock still reads the old minute
    s.atCall = drawn.filter(w => w.kind === 'IMG_TIME').map(w => ({ ...w }))
  }
  return { ...s, drawn }
}
mkdirSync('dist', { recursive: true })
const looks = [
  run({}),
  run({ hour: 17, minute: 36, day: 3, date: 30, steps: 9720, heart: 96, temp: 11, uv: 1, sky: 7, forecast: 7, battery: 12, sleep: 67, charge: 41 }),
  run({ hour: 9, minute: 5, day: 6, date: 2, month: 1, steps: 1180, heart: 58, temp: 9, uv: 0, sky: 3, forecast: 3, battery: 100, sleep: 91, charge: 96 }),
  run({ hour: 22, minute: 18, day: 5, date: 1, month: 1, steps: 8030, heart: 61, temp: 6, uv: 0, sky: 3, forecast: 3, battery: 46, sleep: 78, charge: 35 }),
  run({ hour: 20, minute: 44, day: 3, date: 24, month: 5, steps: 28888, heart: 188, temp: -12, uv: 11, sky: 1, forecast: 1, battery: 100, sleep: 100, charge: 100 }),
  run({ hour: 13, minute: 11, twelve: true, date: 11, month: 7, steps: 640, temp: 41, uv: 11, sky: 3, forecast: 3, heart: 131, sleep: 9, charge: 5, battery: 5 }),
  run({ hour: 0, minute: 0, day: 7, date: 1, steps: 0, sleep: 0, heart: null, temp: null, uv: null, sky: null, charge: null, offline: true, battery: 16 }),
  run({ old: true, charge: null }),
  run({ hour: 19, minute: 14, twelve: true, steps: 1600, goal: 8000, heart: 82, temp: 46, uv: 0, sky: 7, forecast: 7, battery: 54, sleep: 76, charge: 57 }),
  run({ hour: 11, minute: 11, steps: 11111, heart: 111, temp: 11, sleep: 71, charge: 11, battery: 11 }),
  run({ hour: 13, minute: 20, twelve: true, day: 2, date: 29, steps: 122, goal: 8000, heart: 79, temp: 48, uv: 0, sky: 4, forecast: 7, battery: 49, sleep: 75, charge: 80 }),
  run({ rest: true }),
  run({ rest: true, hour: 20, minute: 8, steps: 28888 }),
  run({ rest: true, hour: 21, minute: 59, next: { hour: 22, minute: 0 }, steps: 28888, temp: -12 })
]
// Every minute of the day, in 12 and 24 hour time, shows one clock and one weather row. shots.py measures the clocks.
const clocks = []
for (let m = 0; m < 2880; m++) {
  const { drawn, hour, minute, twelve, atFlip, atCall, late } = run({ flip: true, ms: 1234, hour: Math.floor(m / 60) % 24, minute: m % 60, twelve: m >= 1440 })
  const all = drawn.filter(w => w.kind === 'IMG_TIME'), shown = all.filter(w => w.visible && w.show_level === 'ONLY_NORMAL')
  const where = list => list.map(w => [w.hour_startX, w.hour_space, w.minute_startX, w.minute_space])
  const next = run({ hour: Math.floor((m + 1) / 60) % 24, minute: (m + 1) % 60, twelve })
  const right = String(where(next.drawn.filter(w => w.kind === 'IMG_TIME')))
  if (String(where(atFlip)) !== right || String(where(atCall)) !== right || late > 120) throw Error(`Late spacing after ${hour}:${minute}`)
  const start = run({ hour, minute, twelve }).drawn.filter(w => w.kind === 'IMG_TIME'), spots = where(start.filter(w => w.show_level === 'ONLY_NORMAL')), calm = where(start.filter(w => w.show_level !== 'ONLY_NORMAL'))[0]
  if (shown.length !== 1 || new Set(spots.map(String)).size !== 1) throw Error(`Clocks disagree at ${hour}:${minute}`)
  if (drawn.filter(w => w.type === 'WEATHER_CURRENT' && w.kind === 'IMG_LEVEL' && w.visible).length !== 1) throw Error(`Weather rows at ${hour}:${minute}`)
  clocks.push([String(twelve ? hour % 12 || 12 : hour), String(minute).padStart(2, '0'), ...spots[0], ...calm])
}
writeFileSync('dist/clocks.json', JSON.stringify(clocks))
writeFileSync('dist/shots.json', JSON.stringify(looks))
