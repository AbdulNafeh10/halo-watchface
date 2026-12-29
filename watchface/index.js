import { align, createWidget, data_type, prop, show_level, widget } from '@zos/ui'
import { Battery, Sleep, Step, Time, TIME_HOUR_FORMAT_12, Weather } from '@zos/sensor'
import { CELL, DATE, HALF, HOUR, HOUR_NEXT, LEAD, MINUTE, MINUTE_NEXT, RING, SPLIT, STEP } from './size.js'

const DAYS = ['MON', 'TUE', 'WED', 'THU', 'FRI', 'SAT', 'SUN']
const MONTHS = ['JAN', 'FEB', 'MAR', 'APR', 'MAY', 'JUN', 'JUL', 'AUG', 'SEP', 'OCT', 'NOV', 'DEC']
const TONES = ['morning', 'day', 'dusk', 'night']
const LOW = 15
const NORMAL = show_level.ONLY_NORMAL
const REST = show_level.ONAL_AOD
const DATE_GAP = 8
const SHADES = 24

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

// Zero is twelve o'clock and the watch only draws whole degrees.
const arc = (color, radius, line_width, show, more = {}) => {
  const options = { center_x: 240, center_y: 240, radius, line_width, start_angle: 0, end_angle: 1, color, level: 100, corner_flag: 3, show_level: show, ...more }
  const w = createWidget(widget.ARC_PROGRESS, options)
  w.draw = change => w.setProperty(prop.MORE, Object.assign(options, change))
  return w
}
// A colour part of the way from one to another.
const mix = (from, to, part) => [16, 8, 0].reduce((sum, bit) => {
  const a = (from >> bit) & 255
  return sum + (Math.round(a + (((to >> bit) & 255) - a) * part) << bit)
}, 0)

// Where the clock's digits go. The watch gives every digit the same slot, so each pair gets its own gap.
function fitted([a, b], [c, d]) {
  const hours = b ? HOUR_NEXT[a][b] + HOUR[b] : HOUR[a]
  const x = Math.round(240 - (hours + SPLIT + MINUTE_NEXT[c][d] + MINUTE[d]) / 2)
  return {
    hour_startX: x - LEAD,
    hour_space: b ? HOUR_NEXT[a][b] - CELL : 0,
    minute_startX: x + hours + SPLIT - LEAD,
    minute_space: MINUTE_NEXT[c][d] - CELL
  }
}
// Room for two times at once, for the moment one turns into the other.
function between(from, to) {
  const a = fitted(...from)
  const b = fitted(...to)
  const spaces = [[from, a], [to, b]].filter(([time]) => time[0].length > 1).map(([, spot]) => spot.hour_space)
  return {
    hour_startX: b.hour_startX,
    hour_space: spaces.length ? Math.max(...spaces) : 0,
    minute_startX: b.hour_startX + Math.max(a.minute_startX - a.hour_startX, b.minute_startX - b.hour_startX),
    minute_space: Math.max(a.minute_space, b.minute_space)
  }
}
// Always-on keeps one fixed gap, because the digits can change there before this code gets to run.
const steady = hour => {
  const x = 138 - 48 * hour.length
  return { hour_startX: x, hour_space: -4, minute_startX: x + 96 * hour.length + 8, minute_space: -4 }
}

// While the screen is off the digits move on alone, so every slot gets room for the widest one until the next wake.
const roomy = hour => {
  const long = hour.length > 1 || hour >= 7
  const x = long ? 47 : 96
  return { hour_startX: x - LEAD, hour_space: -2, minute_startX: x + (long ? 98 : 0) + 84 + SPLIT - LEAD, minute_space: -4 }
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

function today(sensor) {
  return attempt(() => {
    const all = sensor.getForecast ? sensor.getForecast() : sensor.getForecastWeather()
    return { day: all.forecastData.data[0], sun: all.tideData.data[0] }
  }, {})
}

// Weather, temperature and UV share one row. A wet day ends with a droplet and moves the rest over.
function sky(night, wet) {
  const x = wet ? 0 : 15
  const parts = [level(data_type.WEATHER_CURRENT, list(29, i => `weather/${(night && NIGHT[i]) || i}.png`), x + 128, 44, 48, 40)]
  if (wet) parts.push(image('drop.png', 308, 45))
  parts.push(
    temperature('temp', x + 175, NORMAL),
    image('uv/label.png', x + 250, 54),
    level(data_type.UVI, list(5, i => `uv/level${i + 1}.png`), x + 250, 54, 31, 32),
    value(data_type.UVI, 'uv', x + 286, 50, 60, align.LEFT, { invalid_image: 'uv/none.png' })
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
    const weather = attempt(() => new Weather(), null)

    createWidget(widget.FILL_RECT, { x: 0, y: 0, w: 480, h: 480, color: 0x000000 })
    const dial = image('dial/day.png', 0, 0)

    // Short arcs laid end to end blend from one colour to the other. The watch cuts them off flat, so dots round the ends.
    const channel = image('channel/5.png', 0, 0)
    const ring = step ? list(SHADES, () => arc(0, 230, 9, NORMAL)) : []
    const caps = step ? ['first', 'last'].map(() => image('blank.png', 0, 0, NORMAL, { w: 12, h: 12 })) : []
    const cap = (w, name, angle) => {
      const [x, y] = [Math.sin, a => -Math.cos(a)].map(f => Math.round((240 + 230 * f(angle * Math.PI / 180)) * 2))
      w.setProperty(prop.MORE, { x: (x >> 1) - 6, y: (y >> 1) - 6, w: 12, h: 12, src: `cap/${TONES[shade]}/${name}${x & 1}${y & 1}.png` })
    }
    const quiet = [arc(0x26262b, 232, 1, REST), arc(0x6e6e76, 232, 1, REST)]
    if (!step) {
      const all = { start_angle: HALF[4] - 180, end_angle: 180 - HALF[4], type: data_type.STEP }
      attempt(() => arc(RING[1][0], 230, 9, NORMAL, all))
      quiet[0].draw({ start_angle: all.start_angle, end_angle: all.end_angle })
      visible(quiet[1], false)
    }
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
    let shade = 1
    let drawn = ''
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
      shade = tone
      clocks.forEach((c, i) => visible(c, i === tone))
      skies.forEach((parts, i) => parts.forEach(w => visible(w, i === (dark ? 2 : 0) + (wet ? 1 : 0))))
    }
    // The watch swaps the digits by itself. Just before it does, the gaps open up enough for both times.
    const place = ahead => {
      const now = time.getHours() * 60 + time.getMinutes()
      const reads = time.getFormatHour()
      const twelve = reads !== time.getHours() || attempt(() => time.getHourFormat() === TIME_HOUR_FORMAT_12, false)
      const text = at => {
        const h = Math.floor(at / 60) % 24
        return [String(twelve ? h % 12 || 12 : h), String(at % 60).padStart(2, '0')]
      }
      const shown = [String(reads), text(now)[1]]
      const next = [...shown, ahead].join()
      if (next === placed) return
      placed = next
      const spot = ahead ? between(shown, text(now + 1)) : fitted(...shown)
      clocks.forEach(w => w.place(spot))
      rest.place(steady(ahead ? text(now + 1)[0] : shown[0]))
    }
    let timer = 0
    const follow = () => {
      clearTimeout(timer)
      const left = 60000 - Date.now() % 60000
      if (left <= 120) place(true)
      else tick(false)
      timer = setTimeout(follow, left <= 120 ? left + 50 : Math.min(5000, left - 80))
    }
    const tick = ahead => {
      place(ahead)
      const words = [DAYS[time.getDay() - 1], DATE_GAP, ...String(time.getDate()), DATE_GAP, MONTHS[time.getMonth() - 1]]
      dates.forEach(show => show(words))
      attempt(paint)
      attempt(walk)
    }
    const walk = () => {
      if (!step) return
      const count = Math.min(99999, step.getCurrent())
      if (!(count >= 0)) return
      const part = Math.min(1, count / (attempt(() => step.getTarget(), 0) || 10000))
      const text = [...String(count)]
      const digits = Math.min(5, text.length)
      const start = HALF[digits - 1] - 180
      const sweep = count > 0 ? Math.max(1, Math.round(-2 * start * part)) : 0
      const next = [digits, sweep, shade].join()
      if (next !== drawn) {
        drawn = next
        const [first, last] = RING[shade]
        channel.setProperty(prop.SRC, `channel/${digits}.png`)
        const used = Math.min(SHADES, sweep)
        ring.forEach((w, i) => {
          visible(w, i < used)
          if (i >= used) return
          const at = n => start + Math.round(sweep * n / used)
          w.draw({ start_angle: Math.max(start, at(used - i - 1) - 1), end_angle: at(used - i), color: mix(first, last, 1 - (i + .5) / used) })
        })
        caps.forEach(w => visible(w, sweep > 0))
        if (sweep > 0) {
          cap(caps[0], 'first', start)
          cap(caps[1], 'last', start + sweep)
        }
        quiet[0].draw({ start_angle: start, end_angle: -start })
        visible(quiet[1], sweep > 0)
        if (sweep > 0) quiet[1].draw({ start_angle: start, end_angle: start + sweep })
      }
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
    const power = () => {
      const low = attempt(() => battery.getCurrent(), 100) <= LOW
      cells.forEach((w, i) => visible(w, low === (i === 1)))
    }
    const refresh = () => {
      attempt(follow)
      tick(Date.now() % 60000 >= 59880)
      attempt(() => { sun = today(weather) })
      attempt(paint)
      attempt(walk)
      attempt(rested)
      attempt(power)
    }

    const off = () => {
      attempt(() => clearTimeout(timer))
      placed = ''
      const spot = roomy(String(attempt(() => time.getFormatHour(), 12)))
      clocks.forEach(w => w.place(spot))
    }

    // The end of a minute can be announced while the clock still reads the old one.
    time.onPerMinute(() => tick(time.getSeconds() >= 59))
    attempt(() => battery.onChange(power))
    if (step) step.onChange(walk)
    createWidget(widget.WIDGET_DELEGATE, { resume_call: refresh, pause_call: off })
    refresh()
  }
})
