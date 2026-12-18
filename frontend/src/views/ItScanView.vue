<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '../api'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import StatusBadge from '../components/StatusBadge.vue'
import Icon from '../components/Icon.vue'
import LoadingState from '../components/LoadingState.vue'
import { formatDateTime } from '../utils/format'
import {
  STATUS_LABEL, COND_META, assetTitle, categoryLabel, statusTone, condTone,
} from '../utils/itAssets'

const route = useRoute()
const router = useRouter()

const manualTag = ref('')
const asset = ref(null)
const loading = ref(false)
const busy = ref(false)
const msg = ref('')
const msgType = ref('success')
const note = ref('')
const sessionId = ref(route.query.session ? Number(route.query.session) : null)

const cameraOn = ref(false)
const cameraSupported = ref(false)
const cameraError = ref('')
const videoRef = ref(null)
let stream = null
let detector = null
let rafId = null
let lastCode = ''
let lastCodeAt = 0

function flash(text, type = 'success') {
  msg.value = text
  msgType.value = type
  window.clearTimeout(flash._t)
  flash._t = window.setTimeout(() => { msg.value = '' }, 6000)
}

// --------------------------------------------------------------- pencarian tag
function normalizeCode(raw) {
  const s = String(raw || '').trim().toUpperCase()
  // QR berisi URL → ambil segmen terakhir setelah '/it/assets/'
  const m = s.match(/\/IT\/ASSETS\/([^/?#]+)/) || s.match(/BPFIT:([^\s]+)/)
  return m ? decodeURIComponent(m[1]).toUpperCase() : s
}

async function lookup(raw) {
  const tag = normalizeCode(raw)
  if (!tag) return
  loading.value = true
  asset.value = null
  try {
    const res = await api('/api/it/assets/lookup', { params: { tag } })
    asset.value = res.data
    manualTag.value = tag
    if (sessionId.value) await markStocktake(tag)
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function markStocktake(tag) {
  try {
    const res = await api(`/api/it/stocktake/${sessionId.value}/scan`, { method: 'POST', body: { tag } })
    flash(res.msg)
  } catch (e) {
    flash('Stok opname: ' + e.message, 'error')
  }
}

// ------------------------------------------------------------------- kamera
async function startCamera() {
  cameraError.value = ''
  if (!('BarcodeDetector' in window)) {
    cameraSupported.value = false
    cameraError.value = 'Browser ini belum mendukung pemindai QR bawaan. Gunakan input tag manual di bawah, atau buka dengan Chrome Android.'
    return
  }
  cameraSupported.value = true
  try {
    detector = new window.BarcodeDetector({ formats: ['qr_code'] })
    stream = await navigator.mediaDevices.getUserMedia({
      video: { facingMode: 'environment' }, audio: false,
    })
    if (videoRef.value) {
      videoRef.value.srcObject = stream
      await videoRef.value.play()
    }
    cameraOn.value = true
    scanLoop()
  } catch (e) {
    cameraError.value = 'Tidak bisa membuka kamera: ' + (e.message || e.name)
    await stopCamera()
  }
}

async function scanLoop() {
  if (!cameraOn.value || !detector || !videoRef.value) return
  try {
    const codes = await detector.detect(videoRef.value)
    const value = codes?.[0]?.rawValue
    if (value) {
      const now = Date.now()
      if (value !== lastCode || now - lastCodeAt > 4000) {
        lastCode = value
        lastCodeAt = now
        if (navigator.vibrate) navigator.vibrate(60)
        await stopCamera()
        await lookup(value)
        return
      }
    }
  } catch { /* frame belum siap — lanjut */ }
  rafId = window.setTimeout(scanLoop, 350)
}

async function stopCamera() {
  cameraOn.value = false
  if (rafId) { window.clearTimeout(rafId); rafId = null }
  if (stream) {
    stream.getTracks().forEach((t) => t.stop())
    stream = null
  }
  if (videoRef.value) videoRef.value.srcObject = null
}

// -------------------------------------------------------------- ubah kondisi
async function setCondition(cond) {
  if (!asset.value) return
  busy.value = true
  try {
    const body = { cond, note: note.value }
    if (cond === 'rusak_berat' && asset.value.status === 'aktif') body.status = 'service'
    const res = await api(`/api/it/assets/${encodeURIComponent(asset.value.asset_tag)}/condition`, {
      method: 'POST', body,
    })
    asset.value = res.data
    note.value = ''
    flash(res.msg)
  } catch (e) {
    flash(e.message, 'error')
  } finally {
    busy.value = false
  }
}

const condKeys = computed(() => Object.keys(COND_META))

onMounted(() => {
  cameraSupported.value = 'BarcodeDetector' in window
  if (route.query.tag) lookup(route.query.tag)
})
onBeforeUnmount(stopCamera)
</script>

<template>
  <div class="it-scan">
    <PageHeader icon="camera" title="Scan Aset" subtitle="Scan QR pada label lalu ubah kondisi dalam tiga ketukan.">
      <button class="btn" @click="router.push('/it/inventory')">
        <Icon name="arrow-left" :size="16" /> Inventaris
      </button>
    </PageHeader>

    <div v-if="sessionId" class="alert alert-info scan-alert">
      <Icon name="info" :size="16" />
      Mode stok opname sesi #{{ sessionId }} — aset yang discan otomatis ditandai ditemukan.
    </div>

    <div v-if="msg" class="alert" :class="msgType === 'error' ? 'alert-error' : 'alert-success'"
         role="status">{{ msg }}</div>

    <div class="scan-grid">
      <!-- kamera -->
      <SectionCard title="Kamera QR" icon="camera">
        <div class="cam-box">
          <video v-show="cameraOn" ref="videoRef" playsinline muted aria-label="Pratinjau kamera untuk memindai QR"></video>
          <div v-if="!cameraOn" class="cam-placeholder">
            <Icon name="camera" :size="44" />
            <p>Arahkan kamera ke QR pada label aset.</p>
          </div>
        </div>
        <div class="row scan-actions">
          <button v-if="!cameraOn" class="btn btn-primary" @click="startCamera">
            <Icon name="camera" :size="16" /> Buka Kamera
          </button>
          <button v-else class="btn" @click="stopCamera">
            <Icon name="x" :size="16" /> Hentikan
          </button>
        </div>
        <p v-if="cameraError" class="alert alert-warning camera-alert" role="alert">
          <Icon name="alert-triangle" :size="16" /> {{ cameraError }}
        </p>
      </SectionCard>

      <!-- input manual -->
      <SectionCard title="Input Tag Manual" icon="search">
        <p class="muted tiny">Dipakai bila kamera tidak tersedia atau label rusak.</p>
        <div class="field">
          <label for="scan-manual-tag">Tag aset</label>
          <input id="scan-manual-tag" class="input scan-tag-input" v-model="manualTag"
                 placeholder="SBY-IT-PC-0001" autocapitalize="characters" autocomplete="off"
                 @keyup.enter="lookup(manualTag)" />
        </div>
        <button class="btn btn-primary" :disabled="loading" @click="lookup(manualTag)">
          <Icon name="search" :size="16" /> {{ loading ? 'Mencari…' : 'Cari Aset' }}
        </button>
      </SectionCard>
    </div>

    <LoadingState v-if="loading" label="Mencari aset…" />

    <!-- hasil -->
    <SectionCard v-if="asset" class="scan-result" :title="asset.asset_tag"
                 :description="`${assetTitle(asset)} · ${categoryLabel(asset.category)}`"
                 icon="box">
      <template #actions>
        <StatusBadge :tone="statusTone(asset.status)"
                     :label="STATUS_LABEL[asset.status] || asset.status" />
        <StatusBadge :tone="condTone(asset.cond)"
                     :icon="COND_META[asset.cond]?.icon || 'info'"
                     :label="COND_META[asset.cond]?.label || asset.cond" />
      </template>
      <div class="muted tiny scan-location">
        {{ [asset.location_room, asset.location_detail].filter(Boolean).join(' · ') || 'Lokasi belum diisi' }}
        <span v-if="asset.assigned_to"> · PIC {{ asset.assigned_to }}</span>
      </div>

      <h3 class="scan-subhead">Kondisi Sekarang</h3>
      <div class="cond-row">
        <button v-for="k in condKeys" :key="k" type="button"
                class="cond-btn" :class="{ on: asset.cond === k }"
                :style="{ '--c': COND_META[k].color }" :disabled="busy"
                :aria-pressed="asset.cond === k"
                @click="setCondition(k)">
          <Icon :name="COND_META[k].icon" :size="24" />
          <span>{{ COND_META[k].label }}</span>
        </button>
      </div>
      <div class="field" style="margin-top:10px;">
        <label for="scan-note">Catatan (opsional)</label>
        <input id="scan-note" class="input" v-model="note" placeholder="cth: keyboard tidak berfungsi" />
      </div>
      <div class="row scan-footer">
        <router-link class="btn" :to="`/it/assets/${asset.asset_tag}`">
          Lihat detail lengkap <Icon name="arrow-right" :size="16" />
        </router-link>
        <span class="muted tiny tnum">Terakhir diperbarui {{ formatDateTime(asset.updated_at) }}</span>
      </div>
    </SectionCard>
  </div>
</template>

<style scoped>
.scan-alert, .camera-alert { display: flex; align-items: center; gap: 6px; }
.scan-alert { margin-bottom: 14px; }
.scan-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 14px; align-items: start; }
.cam-box {
  position: relative; width: 100%; aspect-ratio: 4 / 3; border-radius: 14px;
  background: #0f172a; overflow: hidden; display: grid; place-items: center;
}
.cam-box video { width: 100%; height: 100%; object-fit: cover; }
.cam-placeholder { text-align: center; color: #cbd5e1; padding: 20px; }
.cam-placeholder p { margin: 6px 0 0; }
.cam-placeholder .icon { color: #94a3b8; }
.scan-actions { margin-top: 10px; }
.camera-alert { margin: 10px 0 0; padding: 8px 10px; }
.scan-tag-input { font-size: 16px; letter-spacing: .04em; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; }
.strong { font-weight: 700; }
.tiny { font-size: 11px; }
.scan-result { margin-top: 16px; }
.scan-location { margin-top: 6px; }
.scan-subhead { margin-top: 16px; }
.cond-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.cond-btn {
  display: flex; flex-direction: column; align-items: center; gap: 6px;
  padding: 16px 10px; border: 2px solid var(--border); border-radius: 14px;
  background: var(--surface); color: var(--text); font: inherit; font-weight: 700; font-size: 13px;
  cursor: pointer; transition: border-color .15s, background .15s;
}
.cond-btn:hover { border-color: var(--c); background: color-mix(in srgb, var(--c) 7%, var(--surface)); }
.cond-btn.on { border-color: var(--c); background: color-mix(in srgb, var(--c) 12%, var(--surface)); color: var(--c); }
.cond-btn:focus-visible { outline: 2px solid var(--c); outline-offset: 2px; }
.scan-footer { justify-content: space-between; margin-top: 8px; }
@media (max-width: 480px) {
  .scan-grid { grid-template-columns: 1fr; }
}
</style>
