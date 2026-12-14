<script>
const TS_RE = /(\d{4})-(\d{2})-(\d{2})[ T](\d{1,2}):(\d{2})(?::(\d{2}))?/

/** "2026-12-11 13:20:00" → detik absolut (UTC-naif, tanpa zona). */
export function parseTs(value) {
  const m = TS_RE.exec(String(value ?? ''))
  if (!m) return NaN
  return Date.UTC(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +(m[6] || 0)) / 1000
}

/** Detik absolut → "HH:MM". */
export function hhmm(seconds) {
  const d = new Date(seconds * 1000)
  return `${String(d.getUTCHours()).padStart(2, '0')}:${String(d.getUTCMinutes()).padStart(2, '0')}`
}

const clamp = (n, lo, hi) => Math.min(hi, Math.max(lo, n))

/**
 * Memetakan segmen arsip ke posisi persen di jendela [windowStart, windowEnd].
 * Segmen di luar jendela dipotong ke batas; segmen tanpa irisan dibuang.
 * `gapAfter` adalah celah ke segmen berikutnya dalam detik (0 untuk segmen
 * terakhir).
 */
export function segmentsInWindow(segments, windowStart, windowEnd) {
  const ws = parseTs(windowStart)
  const we = parseTs(windowEnd)
  if (!Number.isFinite(ws) || !Number.isFinite(we) || we <= ws) return []
  const span = we - ws
  const clipped = (segments || [])
    .map((seg) => {
      const begin = Math.max(ws, parseTs(seg.begin))
      const end = Math.min(we, parseTs(seg.end))
      return { begin, end, tag: seg.tag || '' }
    })
    .filter((seg) => Number.isFinite(seg.begin) && Number.isFinite(seg.end) && seg.end > seg.begin)
    .sort((a, b) => a.begin - b.begin)

  return clipped.map((seg, i) => {
    const next = clipped[i + 1]
    return {
      left: ((seg.begin - ws) / span) * 100,
      width: ((seg.end - seg.begin) / span) * 100,
      start: hhmm(seg.begin),
      end: hhmm(seg.end),
      label: `${hhmm(seg.begin)}–${hhmm(seg.end)}`,
      gapAfter: next ? next.begin - seg.end : 0,
      seconds: seg.end - seg.begin,
    }
  })
}

/** Rentang jendela yang tidak tertutup rekaman, termasuk awal dan akhir. */
export function gapsInWindow(mapped, windowStart, windowEnd) {
  const ws = parseTs(windowStart)
  const we = parseTs(windowEnd)
  if (!Number.isFinite(ws) || !Number.isFinite(we) || we <= ws) return []
  const span = we - ws
  const out = []
  let cursor = ws
  for (const seg of mapped) {
    const begin = ws + (seg.left / 100) * span
    if (begin > cursor) {
      out.push({ left: ((cursor - ws) / span) * 100, width: ((begin - cursor) / span) * 100, seconds: Math.round(begin - cursor) })
    }
    cursor = Math.max(cursor, begin + (seg.width / 100) * span)
  }
  if (cursor < we) {
    out.push({ left: ((cursor - ws) / span) * 100, width: ((we - cursor) / span) * 100, seconds: Math.round(we - cursor) })
  }
  return out
}

/** "13:20–13:27" untuk label jendela. */
export function windowLabel(windowStart, windowEnd) {
  const ws = parseTs(windowStart)
  const we = parseTs(windowEnd)
  if (!Number.isFinite(ws) || !Number.isFinite(we)) return ''
  return `${hhmm(ws)}–${hhmm(we)}`
}
</script>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  segments: { type: Array, default: () => [] },
  windowStart: { type: String, required: true },
  windowEnd: { type: String, required: true },
  modelValue: { type: Object, default: () => ({ start: '', end: '' }) },
  gaps: { type: Array, default: () => [] },
  now: { type: String, default: '' },
})

const emit = defineEmits(['update:modelValue'])

const mapped = computed(() => segmentsInWindow(props.segments, props.windowStart, props.windowEnd))
const holes = computed(() => gapsInWindow(mapped.value, props.windowStart, props.windowEnd))

const ws = computed(() => parseTs(props.windowStart))
const we = computed(() => parseTs(props.windowEnd))

/** "13:20" milik jendela → detik absolut (menyeberang tengah malam → hari berikutnya). */
function clockToSeconds(clock) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(clock || ''))
  if (!m || !Number.isFinite(ws.value)) return NaN
  const dayStart = Math.floor(ws.value / 86400) * 86400
  return dayStart + (+m[1]) * 3600 + (+m[2]) * 60
}

const selection = computed(() => {
  const a = clockToSeconds(props.modelValue?.start)
  let b = clockToSeconds(props.modelValue?.end)
  if (!Number.isFinite(a) || !Number.isFinite(b)) return null
  if (b < a) b += 86400
  const span = we.value - ws.value
  if (!(span > 0)) return null
  const left = ((Math.max(a, ws.value) - ws.value) / span) * 100
  const right = ((Math.min(b, we.value) - ws.value) / span) * 100
  if (right <= left) return null
  return { left: clamp(left, 0, 100), width: clamp(right - left, 0, 100) }
})

const playhead = computed(() => {
  const at = parseTs(props.now)
  const span = we.value - ws.value
  if (!Number.isFinite(at) || !(span > 0)) return null
  if (at < ws.value || at > we.value) return null
  return ((at - ws.value) / span) * 100
})

const axisMid = computed(() => {
  const span = we.value - ws.value
  if (!Number.isFinite(span) || span <= 0) return ''
  return hhmm(ws.value + span / 2)
})

const totalSeconds = computed(() => mapped.value.reduce((sum, seg) => sum + seg.seconds, 0))
const gapCount = computed(() => holes.value.length)

const ariaLabel = computed(() => {
  const label = windowLabel(props.windowStart, props.windowEnd)
  if (!mapped.value.length) return `Tidak ada rekaman pada jendela ${label}.`
  const segs = mapped.value.map((s) => s.label).join(', ')
  const gaps = gapCount.value
    ? `${gapCount.value} celah tanpa rekaman`
    : 'tanpa celah'
  return `Jendela ${label}: ${mapped.value.length} segmen (${segs}), ${totalSeconds.value} detik rekaman, ${gaps}.`
})

const track = ref(null)
const drag = ref(null)

function secondsAt(clientX) {
  const box = track.value?.getBoundingClientRect()
  const span = we.value - ws.value
  if (!box || !(span > 0) || !box.width) return NaN
  const ratio = clamp((clientX - box.left) / box.width, 0, 1)
  return Math.round(ws.value + ratio * span)
}

function emitRange(a, b) {
  const lo = Math.min(a, b)
  const hi = Math.max(a, b)
  if (hi <= lo) return
  emit('update:modelValue', { start: hhmm(lo), end: hhmm(hi) })
}

function onPointerDown(event) {
  if (event.button !== 0 || !track.value) return
  const at = secondsAt(event.clientX)
  if (!Number.isFinite(at)) return
  drag.value = { anchor: at, current: at, x: event.clientX }
  track.value.setPointerCapture?.(event.pointerId)
}

function onPointerMove(event) {
  if (!drag.value) return
  const at = secondsAt(event.clientX)
  if (Number.isFinite(at)) drag.value = { ...drag.value, current: at }
}

function onPointerUp(event) {
  if (!drag.value) return
  const { anchor, x } = drag.value
  const moved = Math.abs(event.clientX - x) > 3
  const at = Number.isFinite(secondsAt(event.clientX)) ? secondsAt(event.clientX) : drag.value.current
  drag.value = null
  if (moved) {
    emitRange(anchor, at)
    return
  }
  // Klik tanpa geser: pointer capture membuat target klik menjadi track,
  // jadi segmen dicari dari waktu di bawah kursor.
  const span = we.value - ws.value
  if (!(span > 0) || !Number.isFinite(at)) return
  const hit = mapped.value.find((seg) => {
    const begin = ws.value + (seg.left / 100) * span
    const finish = begin + (seg.width / 100) * span
    return at >= Math.floor(begin) && at <= Math.ceil(finish)
  })
  if (hit) emit('update:modelValue', { start: hit.start, end: hit.end })
}

function onPointerCancel() {
  drag.value = null
}

function pickSegment(seg) {
  emit('update:modelValue', { start: seg.start, end: seg.end })
}

const live = computed(() => {
  if (!drag.value) return null
  const span = we.value - ws.value
  if (!(span > 0)) return null
  const lo = Math.min(drag.value.anchor, drag.value.current)
  const hi = Math.max(drag.value.anchor, drag.value.current)
  return { left: ((lo - ws.value) / span) * 100, width: ((hi - lo) / span) * 100 }
})
</script>

<template>
  <div class="tl">
    <div
      ref="track"
      class="tl-track"
      role="img"
      :aria-label="ariaLabel"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerCancel"
    >
      <div
        v-for="(gap, i) in holes"
        :key="`gap-${i}`"
        class="tl-gap"
        :style="{ left: `${gap.left}%`, width: `${gap.width}%` }"
      />
      <div
        v-for="(seg, i) in mapped"
        :key="`seg-${i}`"
        class="tl-seg"
        :data-seg="i"
        :title="`${seg.label} · pilih segmen ini`"
        :style="{ left: `${seg.left}%`, width: `${seg.width}%` }"
        @click.stop="pickSegment(seg)"
      />
      <div
        v-if="selection"
        class="tl-sel"
        :style="{ left: `${selection.left}%`, width: `${selection.width}%` }"
      />
      <div v-if="live" class="tl-live" :style="{ left: `${live.left}%`, width: `${live.width}%` }" />
      <div v-if="playhead !== null" class="tl-now" :style="{ left: `${playhead}%` }" />
    </div>

    <div class="tl-axis" aria-hidden="true">
      <span>{{ windowLabel(windowStart, windowEnd).split('–')[0] }}</span>
      <span class="tl-axis-mid">{{ axisMid }}</span>
      <span>{{ windowLabel(windowStart, windowEnd).split('–')[1] }}</span>
    </div>

    <ul class="tl-legend" aria-hidden="true">
      <li><i class="swatch seg" />Rekaman</li>
      <li><i class="swatch gap" />Celah</li>
      <li><i class="swatch now" />Sekarang</li>
      <li class="tl-total">{{ segments.length }} segmen · {{ totalSeconds }} dtk</li>
    </ul>
  </div>
</template>

<style scoped>
.tl {
  --footage-bg: #0b1220;
  --footage-grid: #1e293b;
  --footage-seg: #38bdf8;
  --footage-gap: #f59e0b;
  --footage-now: #fb7185;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.tl-track {
  position: relative;
  height: 44px;
  border-radius: 8px;
  background:
    repeating-linear-gradient(
      to right,
      var(--footage-grid) 0 1px,
      transparent 1px 12.5%
    ),
    var(--footage-bg);
  border: 1px solid var(--footage-grid);
  overflow: hidden;
  cursor: crosshair;
  touch-action: none;
}

.tl-seg {
  position: absolute;
  top: 0;
  bottom: 0;
  min-width: 2px;
  background: var(--footage-seg);
  opacity: 0.85;
  cursor: pointer;
}

.tl-seg:hover {
  opacity: 1;
}

.tl-gap {
  position: absolute;
  top: 0;
  bottom: 0;
  background:
    repeating-linear-gradient(
      45deg,
      rgba(245, 158, 11, 0.2) 0 7px,
      transparent 7px 14px
    ),
    rgba(245, 158, 11, 0.08);
  border-left: 1px solid rgba(245, 158, 11, 0.4);
  border-right: 1px solid rgba(245, 158, 11, 0.4);
}

.tl-sel,
.tl-live {
  position: absolute;
  top: 0;
  bottom: 0;
  background: rgba(226, 232, 240, 0.16);
  border-left: 1px solid rgba(226, 232, 240, 0.55);
  border-right: 1px solid rgba(226, 232, 240, 0.55);
  pointer-events: none;
}

.tl-now {
  position: absolute;
  top: -2px;
  bottom: -2px;
  width: 2px;
  background: var(--footage-now);
  pointer-events: none;
}

.tl-axis {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: #94a3b8;
}

.tl-axis-mid {
  color: #64748b;
}

.tl-legend {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4px 14px;
  margin: 0;
  padding: 0;
  list-style: none;
  font-size: 11.5px;
  color: #94a3b8;
}

.tl-legend li {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.tl-total {
  margin-left: auto;
  font-variant-numeric: tabular-nums;
  color: #cbd5e1;
}

.swatch {
  width: 10px;
  height: 10px;
  border-radius: 2px;
}

.swatch.seg {
  background: var(--footage-seg);
}

.swatch.gap {
  background: repeating-linear-gradient(
    45deg,
    rgba(245, 158, 11, 0.75) 0 3px,
    transparent 3px 6px
  );
  border: 1px solid rgba(245, 158, 11, 0.5);
}

.swatch.now {
  width: 2px;
  height: 12px;
  border-radius: 1px;
  background: var(--footage-now);
}
</style>
