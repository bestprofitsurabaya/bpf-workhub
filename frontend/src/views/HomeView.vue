<script setup>
// Guard router sudah mengarahkan '/' ke beranda per peran; komponen ini hanya
// fallback defensif bila guard dilewati (mis. tes atau render langsung).
import LoadingState from '../components/LoadingState.vue'
</script>

<template>
  <main role="status">
    <LoadingState label="Membuka beranda…" />
  </main>
</template>
