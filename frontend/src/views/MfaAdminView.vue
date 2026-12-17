<script setup>
import PageHeader from '../components/PageHeader.vue'
import MfaAdminPanel from '../components/MfaAdminPanel.vue'
</script>

<template>
  <div>
    <PageHeader icon="shield" title="Keamanan MFA"
                subtitle="Kontrol kewajiban verifikasi dua langkah per user." />
    <MfaAdminPanel />
  </div>
</template>
