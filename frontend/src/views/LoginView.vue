<script setup>
import { computed, ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore, homePath } from '../stores/auth'
import { identity } from '../stores/identity'
import Icon from '../components/Icon.vue'
import FormField from '../components/FormField.vue'

const auth = useAuthStore()
const router = useRouter()
const route = useRoute()

const brandIcon = '/static/icon-192.png'
// v2.129.0 — motto bisa diubah Admin di /app/settings (Pengaturan → Identitas).
// Nilai dari server (system_config) dipakai lebih dulu; konstanta ini hanya
// cadangan bila API identitas belum termuat / DB tidak tersedia.
const BRAND_MOTTO = 'Satu Platform, Semua Operasional'
const brandMotto = computed(() => (identity.company_motto || '').trim() || BRAND_MOTTO)
const username = ref('')
const pin = ref('')
const showPin = ref(false)
const capsOn = ref(false)
const error = ref('')
const loading = ref(false)

function checkCaps(e) {
  capsOn.value = e.getModifierState && e.getModifierState('CapsLock')
}

async function submit() {
  error.value = ''
  if (!username.value.trim() || !pin.value) { error.value = 'Username dan PIN wajib diisi.'; return }
  loading.value = true
  try {
    const d = await auth.login(username.value.trim(), pin.value)
    // v2.112.0 — PIN benar, lanjut ke langkah kedua (kode authenticator).
    if (d?.status === 'mfa_required') {
      router.push({ name: 'mfa' })
      return
    }
    const target = route.query.next && route.query.next.startsWith('/app/')
      ? route.query.next
      : homePath(d.user.role)
    router.push(target)
  } catch (e) {
    error.value = e.message || 'Login gagal'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-page">
    <div class="login-card">
      <section class="login-brand" aria-labelledby="login-brand-title">
        <div class="brand-head">
          <img :src="brandIcon" alt="" width="40" height="40" />
          <span>PT BESTPROFIT FUTURES</span>
        </div>
        <div class="brand-body">
          <h1 id="login-brand-title">{{ identity.system_name }}</h1>
          <p class="brand-motto">{{ brandMotto }}</p>
        </div>
        <div class="brand-note">
          <p>
            <Icon name="shield" :size="16" />
            Hak akses mengikuti peran yang diberikan Admin.
          </p>
          <p class="brand-secure">Sesuai ISO 27001 · Least Privilege</p>
        </div>
      </section>

      <section class="login-panel" aria-labelledby="login-heading">
        <header class="login-panel-head">
          <h2 id="login-heading">Masuk ke akun Anda</h2>
          <p>Gunakan username dan PIN 6 digit.</p>
        </header>

        <div v-if="error" id="login-error" class="alert alert-error" role="alert">
          <Icon name="alert-triangle" :size="16" />
          <span>{{ error }}</span>
        </div>

        <form class="login-form" @submit.prevent="submit">
          <FormField label="Username" field-id="login-username" required>
            <template #default="{ id, describedby }">
              <div class="input-icon-wrap">
                <Icon name="user" :size="16" class="input-icon" />
                <input
                  :id="id"
                  v-model="username"
                  class="input input-icon-field"
                  :aria-describedby="error ? 'login-error' : describedby"
                  placeholder="Masukkan username"
                  autocomplete="username"
                  required
                  autofocus
                />
              </div>
            </template>
          </FormField>

          <FormField label="PIN" field-id="login-pin" required>
            <template #default="{ id, describedby }">
              <div class="input-icon-wrap">
                <Icon name="key" :size="16" class="input-icon" />
                <input
                  :id="id"
                  v-model="pin"
                  class="input input-icon-field pin-field"
                  :type="showPin ? 'text' : 'password'"
                  :aria-describedby="error ? 'login-error' : describedby"
                  maxlength="6"
                  inputmode="numeric"
                  placeholder="••••••"
                  autocomplete="current-password"
                  @keyup="checkCaps"
                  required
                />
                <button
                  type="button"
                  class="btn-icon pin-eye"
                  :title="showPin ? 'Sembunyikan PIN' : 'Lihat PIN'"
                  :aria-label="showPin ? 'Sembunyikan PIN' : 'Lihat PIN'"
                  @click="showPin = !showPin"
                >
                  <Icon :name="showPin ? 'eye-off' : 'eye'" :size="16" />
                </button>
              </div>
            </template>
          </FormField>

          <p v-if="capsOn" class="caps-hint" role="status" aria-live="polite">
            <Icon name="alert-triangle" :size="14" /> Caps Lock aktif
          </p>

          <button class="btn btn-primary login-btn" :disabled="loading" :aria-busy="loading">
            <span v-if="loading" class="spinner" aria-hidden="true"></span>
            <Icon v-else name="lock" :size="16" />
            {{ loading ? 'Memproses…' : 'Masuk' }}
          </button>
        </form>

        <p class="login-help">Lupa PIN? Hubungi Admin cabang.</p>
      </section>
    </div>
  </div>
</template>

<style scoped>
.login-page {
  min-height: 100dvh; display: flex; align-items: center; justify-content: center;
  padding: 24px; background: var(--bg);
}
.login-card {
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  width: 100%; max-width: 920px; overflow: hidden;
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); box-shadow: var(--shadow);
  animation: popIn .25s ease;
}

/* Panel merek — navy polos, tanpa gradient atau orb. */
.login-brand {
  background: #0f172a; color: #e2e8f0;
  padding: 40px 36px; display: flex; flex-direction: column; gap: 28px;
}
.brand-head { display: flex; align-items: center; gap: 10px; }
.brand-head img { width: 40px; height: 40px; border-radius: 10px; background: #fff; padding: 3px; }
.brand-head span { font-size: 11px; font-weight: 600; letter-spacing: .04em; color: #cbd5e1; }
.brand-body h1 { margin: 0; font-size: 26px; font-weight: 800; color: #fff; letter-spacing: -.4px; }
.brand-motto { margin: 10px 0 0; font-size: 13px; color: #cbd5e1; }
.brand-note { margin-top: auto; display: flex; flex-direction: column; gap: 8px; }
.brand-note p { margin: 0; display: flex; align-items: center; gap: 8px; font-size: 11.5px; color: #94a3b8; }
.brand-secure { font-weight: 600; color: #cbd5e1 !important; }

.login-panel { padding: 40px 36px; display: flex; flex-direction: column; justify-content: center; }
.login-panel-head { margin-bottom: 20px; }
.login-panel-head h2 { margin: 0; font-size: 20px; font-weight: 700; }
.login-panel-head p { margin: 4px 0 0; font-size: 12px; color: var(--text-3); }

.login-form { display: flex; flex-direction: column; gap: 16px; }
.input-icon-wrap { position: relative; display: flex; align-items: center; }
.input-icon { position: absolute; left: 12px; color: var(--text-3); pointer-events: none; z-index: 1; }
.input-icon-field { padding-left: 36px; width: 100%; }
.pin-field { padding-right: 44px; }
.pin-eye {
  position: absolute; right: 4px; top: 50%; transform: translateY(-50%);
  width: 34px; height: 34px; border-radius: 8px; z-index: 2;
}

.caps-hint {
  display: flex; align-items: center; gap: 6px; margin: -4px 0 0;
  font-size: 11px; color: var(--warning); font-weight: 600;
}
.login-btn {
  width: 100%; justify-content: center; padding: 11px; font-size: 14px;
  font-weight: 700; border-radius: 9px; margin-top: 4px; gap: 8px;
}
.spinner {
  width: 16px; height: 16px; border: 2px solid rgba(255, 255, 255, .35);
  border-top-color: #fff; border-radius: 50%; animation: spin .6s linear infinite;
}
@keyframes spin { to { transform: rotate(360deg); } }
.login-help { margin: 18px 0 0; text-align: center; font-size: 11px; color: var(--text-3); }

@media (max-width: 899px) {
  .login-card { grid-template-columns: 1fr; max-width: 420px; }
  .login-brand { padding: 24px; gap: 14px; }
  .brand-body h1 { font-size: 20px; }
  .brand-note { margin-top: 4px; }
  .login-panel { padding: 26px 24px; }
}
@media (max-width: 390px) {
  .login-page { padding: 12px; }
  .login-panel { padding: 22px 18px; }
}
</style>
