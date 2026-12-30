<script setup>
import { useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
const router = useRouter()
</script>

<template>
  <div class="mini-center">
    <Icon name="map" :size="52" />
    <h1>404 — Halaman Tidak Ditemukan</h1>
    <p class="muted">Alamat yang Anda tuju tidak tersedia.</p>
    <div class="row" style="justify-content:center;margin-top:16px;">
      <button class="btn" @click="router.push('/')">← Ke Beranda</button>
    </div>
  </div>
</template>

<style scoped>
.mini-center { min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 20px; }
h1 { font-size: 22px; margin: 8px 0; }
</style>
