<script setup>
/**
 * Tombol pasang PWA — memakai beforeinstallprompt (Chromium/Android) dan
 * petunjuk manual Safari untuk iOS/iPadOS. Tersembunyi bila aplikasi sudah
 * berjalan dalam mode standalone atau browser tidak mendukung.
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import Icon from './Icon.vue'
import Modal from './Modal.vue'

const deferred = ref(null)
const installed = ref(false)
const showHelp = ref(false)
const ua = typeof navigator !== 'undefined' ? (navigator.userAgent || '') : ''
const isIos = /iPad|iPhone|iPod/.test(ua) || (/Macintosh/.test(ua) && (navigator.maxTouchPoints || 0) > 1)

const visible = computed(() => !installed.value && (!!deferred.value || isIos))

function isStandalone() {
  return window.matchMedia?.('(display-mode: standalone)')?.matches === true ||
    window.navigator.standalone === true
}
function onBeforeInstall(e) {
  e.preventDefault()
  deferred.value = e
}
function onInstalled() {
  installed.value = true
  deferred.value = null
  showHelp.value = false
}
async function install() {
  if (deferred.value) {
    const promptEvent = deferred.value
    deferred.value = null
    promptEvent.prompt()
    try { await promptEvent.userChoice } catch { /* pengguna menutup prompt */ }
    return
  }
  if (isIos) showHelp.value = true
}

onMounted(() => {
  if (isStandalone()) installed.value = true
  window.addEventListener('beforeinstallprompt', onBeforeInstall)
  window.addEventListener('appinstalled', onInstalled)
})
onBeforeUnmount(() => {
  window.removeEventListener('beforeinstallprompt', onBeforeInstall)
  window.removeEventListener('appinstalled', onInstalled)
})
</script>

<template>
  <button
    v-if="visible"
    class="btn-icon pwa-install"
    type="button"
    title="Pasang aplikasi WorkHub"
    aria-label="Pasang aplikasi WorkHub"
    @click="install"
  >
    <Icon name="download" :size="18" />
  </button>
  <Modal v-if="showHelp" title="Pasang BPF WorkHub" @close="showHelp = false">
    <p style="margin-top:0;font-size:13px;color:var(--text-2);line-height:1.6;">
      Tambahkan BPF WorkHub ke Layar Utama agar terbuka seperti aplikasi dan
      notifikasi pengingat tetap tersedia.
    </p>
    <ol style="padding-left:18px;font-size:13px;line-height:1.8;margin:0 0 14px;">
      <li>Buka halaman ini di <b>Safari</b>.</li>
      <li>Ketuk tombol <b>Bagikan</b> (ikon kotak dengan panah ke atas).</li>
      <li>Pilih <b>Tambah ke Layar Utama</b>, lalu ketuk <b>Tambah</b>.</li>
    </ol>
    <div class="row" style="justify-content:flex-end;">
      <button class="btn btn-primary" type="button" @click="showHelp = false">Mengerti</button>
    </div>
  </Modal>
</template>

<style scoped>
.pwa-install { color: var(--primary); }
</style>
