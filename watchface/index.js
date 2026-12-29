import { align, createWidget, data_type, prop, show_level, widget } from '@zos/ui'
import { Battery, Sleep, Step, Time, Weather } from '@zos/sensor'
import { CELL, DATE, HOUR, HOUR_NEXT, LEAD, MINUTE, MINUTE_NEXT, SPLIT, STEP } from './size.js'

const DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
const TONES = ['morning', 'day', 'dusk', 'night']
const LOW = 15
const NORMAL = show_level.ONLY_NORMAL
const REST = show_level.ONAL_AOD
const DATE_GAP = 8

const list = (count, name) => Array.from({ length: count }, (_, i) => name(i))
const digits = folder => list(10, i => `${folder}/${i}.png`)
const image = (src, x, y, show = NORMAL, size = {}) => createWidget(widget.IMG, { x, y, src, ...size, show_level: show })
const level = (type, image_array, x, y, w, h) =>
  createWidget(widget.IMG_LEVEL, { x, y, w, h, image_array, image_length: image_array.length, type, show_level: NORMAL })
const attempt = (work, other) => {
  try {
    const result = work()
    return result === undefined || result === null ? other : result
  } catch (e) {
    return other
  }
}
const visible = (w, on) => w.setProperty(prop.VISIBLE, on)

// Values are drawn by the watch itself, so they stay current without this code running.
const value = (type, folder, x, y, w, align_h, more = {}) => createWidget(widget.TEXT_IMG, {
  x, y, w, h: 40, type, align_h, h_space: 0,
  font_array: digits(folder),
  show_level: NORMAL,
  ...more
})
const unit = src => ({ unit_sc: src, unit_tc: src, unit_en: src })
const temperature = (folder, x, show) => value(data_type.WEATHER_CURRENT, folder, x, 48, 80, align.CENTER_H, {
  ...unit(`${folder}/degree.png`),
  imperial_unit_sc: `${folder}/degree.png`, imperial_unit_tc: `${folder}/degree.png`, imperial_unit_en: `${folder}/degree.png`,
  negative_image: `${folder}/minus.png`, invalid_image: `${folder}/none.png`, show_level: show
})

// A centred row of pictures: the date, or the step count with its comma. A number is an empty gap.
function line(folder, sizes, y, count, show) {
  const parts = list(count, () => image('blank.png', 0, y, show, { w: 56, h: 40 }))
  const width = w => typeof w === 'number' ? w : sizes[w]
  let shown = ''
  return words => {
    if (words.join() === shown) return
    shown = words.join()
    let x = 240 - words.reduce((sum, w) => sum + width(w), 0) / 2
    let i = 0
    words.forEach(w => {
      if (typeof w === 'string') parts[i++].setProperty(prop.MORE, { x: Math.round(x), y, w: 56, h: 40, src: `${folder}/${w}.png` })
      x += width(w)
    })
    for (; i < count; i++) parts[i].setProperty(prop.MORE, { x: 0, y, w: 56, h: 40, src: 'blank.png' })
  }
}

function clock(hours, minutes, show) {
  const options = {
    hour_zero: 0,
    hour_startX: 60,
    hour_startY: 124,
    hour_array: digits(hours),
    hour_space: 0,
    hour_align: align.LEFT,
    minute_zero: 1,
    minute_follow: 0,
    minute_startX: 250,
    minute_startY: 124,
    minute_array: digits(minutes),
    minute_space: 0,
    minute_align: align.LEFT,
    show_level: show
  }
  const w = createWidget(widget.IMG_TIME, options)
  w.place = spot => w.setProperty(prop.MORE, { ...options, ...spot })
  return w
}

const NIGHT = { 0: 26, 1: 27, 3: 28 }
const WET = [1, 5, 7, 10, 12, 15, 18, 19, 20, 21, 24, 27]

function today() {
  return attempt(() => {
    const sensor = new Weather()
    const all = sensor.getForecast ? sensor.getForecast() : sensor.getForecastWeather()
    return { day: all.forecastData.data[0], sun: all.tideData.data[0] }
  }, {})
}

// Weather, temperature and UV share one row. A wet day adds a droplet and moves the rest over.
function sky(night, wet) {
  let x = wet ? 142 : 152
  const parts = [level(data_type.WEATHER_CURRENT, list(29, i => `weather/${(night && NIGHT[i]) || i}.png`), x, 44, 48, 40)]
  if (wet) {
    parts.push(image('drop.png', x + 42, 45))
    x += 20
  }
  parts.push(
    temperature('temp', x + 44, NORMAL),
    image('uv/label.png', x + 120, 54),
    level(data_type.UVI, list(5, i => `uv/level${i + 1}.png`), x + 120, 54, 31, 32),
    value(data_type.UVI, 'uv', x + 156, 50, 60, align.LEFT, { invalid_image: 'uv/none.png' })
  )
  return parts
}

function gauge(folder, icon, x, type) {
  image(`${icon}.png`, x - 20, 336)
  if (type === undefined) {
    return {
      arc: image('blank.png', x - 48, 271, NORMAL, { w: 96, h: 96 }),
      text: createWidget(widget.TEXT_IMG, {
        x: x - 45, y: 300, w: 90, h: 40, font_array: digits('value'), h_space: 0, align_h: align.CENTER_H,
        negative_image: 'value/none.png', text: '-', show_level: NORMAL
      })
    }
  }
  level(type, list(25, i => `${folder}/${i + 1}.png`), x - 48, 271, 96, 96)
  value(type, 'value', x - 45, 300, 90, align.CENTER_H, { invalid_image: 'value/none.png' })
}

WatchFace({
  build() {
    const time = new Time()
    const battery = new Battery()
    const step = attempt(() => {
      const sensor = new Step()
      return typeof sensor.getCurrent() === 'number' ? sensor : null
    }, null)
    const sleep = attempt(() => new Sleep(), null)

    createWidget(widget.FILL_RECT, { x: 0, y: 0, w: 480, h: 480, color: 0x000000 })
    const dial = image('dial/day.png', 0, 0)

    // The full ring lies underneath; a black cover hides what has not been walked yet.
    const ring = image('ring/day.png', 0, 0)
    const cover = step ? image('cover/0.png', 0, 0) : level(data_type.STEP, list(51, i => `cover/${i}.png`), 0, 0, 480, 480)
    const counts = step
      ? [line('step', STEP, 436, 6, NORMAL), line('step/rest', STEP, 436, 6, REST)]
      : [value(data_type.STEP, 'step', 180, 436, 120, align.CENTER_H), value(data_type.STEP, 'step/rest', 180, 436, 120, align.CENTER_H, { show_level: REST })]

    // The watch can miss the night icons, so there is a second set for after sunset.
    const skies = [sky(false, false), sky(false, true), sky(true, false), sky(true, true)]
    temperature('temp/rest', 203, REST)

    const clocks = TONES.map(tone => clock('hour', `min/${tone}`, NORMAL))
    const rest = clock('hour/rest', 'min/rest', REST)
    const dates = [line('date', DATE, 89, 4, NORMAL), line('date/rest', DATE, 89, 4, REST)]

    const night = gauge('sleep', 'bed', 122)
    gauge('pulse', 'heart', 240, data_type.HEART)
    const charge = data_type.BIO_CHARGE
    if (charge === undefined || !attempt(() => { gauge('charge', 'bolt', 358, charge); return true }, false)) gauge('charge', 'bolt', 358)

    level(data_type.BATTERY, list(20, i => `battery/${i + 1}.png`), 200, 408, 80, 16)
    const cells = ['cell', 'cell/low'].map(folder =>
      value(data_type.BATTERY, folder, 180, 379, 120, align.CENTER_H, unit(`${folder}/percent.png`)))

    let placed = ''
    let look = ''
    let sun = {}

    const paint = () => {
      const now = time.getHours() * 60 + time.getMinutes()
      const at = (moment, other) => moment && moment.hour >= 0 ? moment.hour * 60 + moment.minute : other
      const rise = at(sun.sun && sun.sun.sunrise, 390)
      const set = at(sun.sun && sun.sun.sunset, 1110)
      const tone = now < rise - 30 || now >= set + 60 ? 3 : now < rise + 150 ? 0 : now < set - 75 ? 1 : 2
      const dark = now < rise || now >= set
      const wet = !!sun.day && WET.includes(sun.day.index)
      const next = [tone, dark, wet].join()
      if (next === look) return
      look = next
      dial.setProperty(prop.SRC, `dial/${TONES[tone]}.png`)
      ring.setProperty(prop.SRC, `ring/${TONES[tone]}.png`)
      clocks.forEach((c, i) => visible(c, i === tone))
      skies.forEach((parts, i) => parts.forEach(w => visible(w, i === (dark ? 2 : 0) + (wet ? 1 : 0))))
    }
    const tick = () => {
      // The watch gives every digit the same slot, so each pair gets its own gap and the row is centred again.
      const hour = String(time.getFormatHour())
      const minute = String(time.getMinutes()).padStart(2, '0')
      if (hour + minute !== placed) {
        placed = hour + minute
        const [a, b] = hour
        const [c, d] = minute
        const hours = b ? HOUR_NEXT[a][b] + HOUR[b] : HOUR[a]
        const minutes = MINUTE_NEXT[c][d] + MINUTE[d]
        const x = Math.round(240 - (hours + SPLIT + minutes) / 2)
        const spot = {
          hour_startX: x - LEAD,
          hour_space: b ? HOUR_NEXT[a][b] - CELL : 0,
          minute_startX: x + hours + SPLIT - LEAD,
          minute_space: MINUTE_NEXT[c][d] - CELL
        }
        ;[...clocks, rest].forEach(w => w.place(spot))
      }
      const words = [DAYS[time.getDay() - 1], DATE_GAP, ...String(time.getDate()), DATE_GAP, MONTHS[time.getMonth() - 1]]
      dates.forEach(show => show(words))
      paint()
    }
    const walk = () => {
      if (!step) return
      const count = step.getCurrent()
      const part = Math.min(1, count / (attempt(() => step.getTarget(), 0) || 10000))
      cover.setProperty(prop.SRC, `cover/${count > 0 ? Math.max(1, Math.floor(part * 50)) : 0}.png`)
      const text = [...String(count)]
      if (text.length > 3) text.splice(-3, 0, 'comma')
      counts.forEach(show => show(text))
    }
    const rested = () => {
      const score = attempt(() => {
        if (sleep.updateInfo) sleep.updateInfo()
        return sleep.getInfo().score
      }, 0)
      const known = score > 0 && score <= 100
      night.arc.setProperty(prop.SRC, known ? `sleep/${Math.max(1, Math.round(score / 4))}.png` : 'blank.png')
      night.text.setProperty(prop.TEXT, known ? String(Math.round(score)) : '-')
    }
    const power = () => cells.forEach((w, i) => visible(w, (battery.getCurrent() <= LOW) === (i === 1)))
    const refresh = () => {
      sun = today()
      tick()
      walk()
      rested()
      power()
    }

    time.onPerMinute(tick)
    battery.onChange(power)
    if (step) step.onChange(walk)
    createWidget(widget.WIDGET_DELEGATE, { resume_call: refresh })
    refresh()
  }
})
