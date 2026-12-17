<script setup>
// v2.81.0 — Profil Saya: tiap user (semua role & cabang) mengganti nama
// tampilan dan PIN sendiri tanpa perlu Admin. Username/role/cabang tetap
// diatur Admin lewat Manajemen User.
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import { useStepupStore } from '../stores/stepup'
import PageHeader from '../components/PageHeader.vue'
import Modal from '../components/Modal.vue'
import SectionCard from '../components/SectionCard.vue'
import FormField from '../components/FormField.vue'
import StatusBadge from '../components/StatusBadge.vue'
import LoadingState from '../components/LoadingState.vue'
import ErrorState from '../components/ErrorState.vue'
import ConfirmDialog from '../components/ConfirmDialog.vue'
import Icon from '../components/Icon.vue'

const auth = useAuthStore()
const stepup = useStepupStore()
const loading = ref(true)
const savingName = ref(false)
const savingPin = ref(false)
const err = ref('')
const msg = ref('')
const profile = ref(null)

const nameForm = reactive({ full_name: '' })
const pinForm = reactive({ current_pin: '', new_pin: '', confirm_pin: '' })

// v2.112.0 — MFA TOTP self-service
const mfa = ref(null)
const mfaBusy = ref(false)
const mfaErr = ref('')
const mfaMsg = ref('')
const mfaModal = ref(null)   // { type: 'enable'|'disable'|'regen'|'codes', ... }
const mfaCopied = ref(false)
const lastRecoveryCodes = ref([])
const confirmRef = ref(null)

function fmtDT(value) {
  if (!value) return '—'
  const dt = new Date(String(value).replace(' ', 'T'))
  if (Number.isNaN(dt.getTime())) return String(value)
  return dt.toLocaleString('id-ID', {
    day: '2-digit', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit',
  })
}

function applyUser(user) {
  profile.value = user
  nameForm.full_name = user.full_name || ''
  if (auth.user) auth.user.full_name = user.full_name
}

async function load() {
  loading.value = true
  err.value = ''
  try {
    const data = await api('/api/profile')
    applyUser(data.user)
  } catch (e) {
    err.value = e.message || 'Gagal memuat profil.'
  } finally {
    loading.value = false
  }
}

async function saveName() {
  err.value = ''
  msg.value = ''
  const fullName = nameForm.full_name.trim().replace(/\s+/g, ' ')
  if (fullName.length < 2) {
    err.value = 'Nama minimal 2 karakter.'
    return
  }
  savingName.value = true
  try {
    const data = await api('/api/profile', { method: 'PATCH', body: { full_name: fullName } })
    applyUser(data.user)
    msg.value = data.msg || 'Nama tersimpan.'
  } catch (e) {
    err.value = e.message || 'Gagal menyimpan nama.'
  } finally {
    savingName.value = false
  }
}

async function savePin() {
  err.value = ''
  msg.value = ''
  const { current_pin: currentPin, new_pin: newPin, confirm_pin: confirmPin } = pinForm
  if (!currentPin.trim()) {
    err.value = 'Masukkan PIN saat ini.'
    return
  }
  if (!/^\d{6}$/.test(newPin)) {
    err.value = 'PIN baru harus 6 digit angka.'
    return
  }
  if (newPin !== confirmPin) {
    err.value = 'Ulangi PIN baru tidak sama.'
    return
  }
  if (newPin === currentPin.trim()) {
    err.value = 'PIN baru harus berbeda dari PIN saat ini.'
    return
  }
  savingPin.value = true
  try {
    const data = await api('/api/profile', {
      method: 'PATCH',
      body: { current_pin: currentPin.trim(), new_pin: newPin },
    })
    msg.value = data.msg || 'PIN berhasil diganti.'
    pinForm.current_pin = ''
    pinForm.new_pin = ''
    pinForm.confirm_pin = ''
  } catch (e) {
    err.value = e.message || 'Gagal mengganti PIN.'
  } finally {
    savingPin.value = false
  }
}

// ---------------------------------------------------------------------------
// MFA TOTP (v2.112.0)
// ---------------------------------------------------------------------------
const mfaDisabledByAdmin = computed(() => mfa.value?.override === 'disabled')

async function loadMfa() {
  mfaErr.value = ''
  try {
    mfa.value = await api('/api/auth/mfa/status')
  } catch (e) {
    mfaErr.value = e.message || 'Gagal memuat status MFA.'
  }
}

function mfaDigits(value) {
  return String(value || '').replace(/\D/g, '').slice(0, 6)
}

function mfaCodeInput(e, target) {
  target.code = mfaDigits(e.target.value)
  e.target.value = target.code
}

async function confirmDisableMfa() {
  const ok = await (confirmRef.value?.open(
    'Nonaktifkan verifikasi dua langkah? Anda hanya akan masuk dengan PIN.',
    { title: 'Nonaktifkan MFA', confirmText: 'Nonaktifkan', danger: true },
  ) ?? Promise.resolve(false))
  if (!ok) return
  openMfaAction('disable')
}

async function openEnableMfa() {
  mfaErr.value = ''
  mfaMsg.value = ''
  mfaBusy.value = true
  try {
    const d = await stepup.require(
      () => api('/api/auth/mfa/setup/start', { method: 'POST' }),
      'Aktifkan MFA',
    )
    if (!d) return
    mfaModal.value = { type: 'enable', qr: d.qr, secret: d.secret, code: '', codes: [] }
  } catch (e) {
    mfaErr.value = e.message || 'Gagal memulai pendaftaran MFA.'
  } finally {
    mfaBusy.value = false
  }
}

// v2.136.3 — rotasi authenticator: buktikan TOTP lama dulu. Step-up PIN
// saja tidak cukup karena PIN adalah faktor yang sama dengan login.
function openRotateMfa() {
  mfaErr.value = ''
  mfaMsg.value = ''
  mfaModal.value = { type: 'rotate', code: '', codes: [] }
}

async function startRotateMfa() {
  const code = mfaModal.value?.code || ''
  if (code.length !== 6) {
    mfaErr.value = 'Masukkan 6 digit kode dari authenticator lama.'
    return
  }
  mfaErr.value = ''
  mfaBusy.value = true
  try {
    const d = await stepup.require(
      () => api('/api/auth/mfa/setup/start', { method: 'POST', body: { code } }),
      'Ganti perangkat MFA',
    )
    if (!d) return
    mfaModal.value = { type: 'enable', qr: d.qr, secret: d.secret, code: '', codes: [] }
  } catch (e) {
    mfaErr.value = e.message || 'Kode authenticator lama salah atau sudah dipakai.'
    if (mfaModal.value) mfaModal.value.code = ''
  } finally {
    mfaBusy.value = false
  }
}

async function confirmEnableMfa() {
  const code = mfaModal.value?.code || ''
  if (code.length !== 6) { mfaErr.value = 'Masukkan 6 digit kode dari aplikasi.'; return }
  mfaErr.value = ''
  mfaBusy.value = true
  try {
    const d = await stepup.require(
      () => api('/api/auth/mfa/setup/confirm', { method: 'POST', body: { code } }),
      'Aktifkan MFA',
    )
    if (!d) return
    lastRecoveryCodes.value = d.recovery_codes || []
    mfaModal.value = { type: 'codes', codes: lastRecoveryCodes.value }
    mfaMsg.value = 'MFA berhasil diaktifkan.'
    await loadMfa()
    await auth.bootstrap?.()
  } catch (e) {
    mfaErr.value = e.message || 'Kode salah atau pendaftaran gagal.'
    if (mfaModal.value) mfaModal.value.code = ''
  } finally {
    mfaBusy.value = false
  }
}

function openReenableMfa() {
  mfaErr.value = ''
  mfaMsg.value = ''
  mfaModal.value = { type: 'reenable', code: '', codes: [] }
}

async function submitReenableMfa() {
  const code = mfaModal.value?.code || ''
  if (code.length !== 6) { mfaErr.value = 'Masukkan 6 digit kode dari aplikasi.'; return }
  mfaErr.value = ''
  mfaBusy.value = true
  try {
    const d = await stepup.require(
      () => api('/api/auth/mfa/reenable', { method: 'POST', body: { code } }),
      'Aktifkan kembali MFA',
    )
    if (!d) return
    mfaModal.value = null
    mfaMsg.value = d.msg || 'Verifikasi dua langkah diaktifkan kembali.'
    await loadMfa()
    await auth.bootstrap?.()
  } catch (e) {
    mfaErr.value = e.message || 'Kode salah atau reaktivasi gagal.'
    if (mfaModal.value) mfaModal.value.code = ''
  } finally {
    mfaBusy.value = false
  }
}

function openMfaAction(type) {
  mfaErr.value = ''
  mfaMsg.value = ''
  mfaModal.value = { type, code: '', codes: [] }
}

async function submitMfaAction() {
  const type = mfaModal.value?.type
  const code = mfaModal.value?.code || ''
  if (code.length !== 6) { mfaErr.value = 'Masukkan 6 digit kode dari aplikasi.'; return }
  mfaErr.value = ''
  mfaBusy.value = true
  try {
    if (type === 'disable') {
      const d = await stepup.require(
        () => api('/api/auth/mfa/disable', { method: 'POST', body: { code } }),
        'Nonaktifkan MFA',
      )
      if (!d) return
      mfaModal.value = null
      mfaMsg.value = d.msg || 'MFA dinonaktifkan.'
      await loadMfa()
    } else if (type === 'regen') {
      const d = await stepup.require(
        () => api('/api/auth/mfa/recovery/regenerate', { method: 'POST', body: { code } }),
        'Buat kode pemulihan baru',
      )
      if (!d) return
      lastRecoveryCodes.value = d.recovery_codes || []
      mfaModal.value = { type: 'codes', codes: lastRecoveryCodes.value }
      await loadMfa()
    }
  } catch (e) {
    mfaErr.value = e.message || 'Aksi MFA gagal.'
    if (mfaModal.value) mfaModal.value.code = ''
  } finally {
    mfaBusy.value = false
  }
}

async function copyRecoveryCodes() {
  const codes = mfaModal.value?.codes || []
  try {
    await navigator.clipboard.writeText(codes.join('\n'))
    mfaCopied.value = true
    setTimeout(() => { mfaCopied.value = false }, 2500)
  } catch {
    mfaErr.value = 'Tidak bisa menyalin otomatis. Salin manual.'
  }
}

function downloadRecoveryCodes(codesArg) {
  const codes = codesArg || lastRecoveryCodes.value || mfaModal.value?.codes || []
  if (!codes.length) {
    mfaErr.value = 'Belum ada kode pemulihan untuk diunduh. Buat kode baru dulu.'
    return
  }
  const text = [
    `Kode pemulihan MFA — ${profile.value?.username || ''}`,
    `Dibuat: ${new Date().toLocaleString('id-ID')}`,
    '',
    ...codes,
    '',
    'Setiap kode hanya bisa dipakai satu kali. Simpan di tempat aman.',
  ].join('\n')
  const blob = new Blob([text], { type: 'text/plain;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `kode-pemulihan-mfa-${profile.value?.username || 'akun'}.txt`
  a.click()
  URL.revokeObjectURL(url)
}

onMounted(() => {
  load()
  loadMfa()
})
</script>

<template>
  <div class="profile-view">
    <PageHeader icon="user" title="Profil Saya"
                subtitle="Ganti nama tampilan dan PIN Anda sendiri — berlaku untuk semua cabang" />

    <div v-if="err" class="alert alert-error" role="alert">
      <Icon name="alert-triangle" :size="16" /> {{ err }}
    </div>
    <div v-if="msg" class="alert alert-success" role="status">
      <Icon name="check-circle" :size="16" /> {{ msg }}
    </div>
    <LoadingState v-if="loading" label="Memuat profil…" />

    <template v-else-if="profile">
      <SectionCard icon="user" title="Identitas" description="Data akun dan nama yang tampil di seluruh sistem.">
        <div class="pf-grid">
          <div><span class="pf-label">Username</span><b class="tnum">{{ profile.username }}</b></div>
          <div><span class="pf-label">Peran</span><b>{{ auth.meta?.label || profile.role }}</b></div>
          <div><span class="pf-label">Cabang</span><b>{{ profile.branch_name || profile.branch_code || '—' }}</b></div>
          <div><span class="pf-label">Login terakhir</span><b class="tnum">{{ fmtDT(profile.last_login) }}</b></div>
        </div>
        <p class="pf-note">Username, peran, dan cabang hanya bisa diubah Admin.</p>
        <form class="pf-form" @submit.prevent="saveName">
          <FormField label="Nama tampilan" field-id="profile-name" class="pf-name-field">
            <template #default="{ id }">
              <input :id="id" v-model="nameForm.full_name" class="input" maxlength="100"
                     placeholder="Nama lengkap" />
            </template>
          </FormField>
          <button class="btn btn-primary" type="submit" :disabled="savingName" :aria-busy="savingName">
            <Icon name="save" :size="16" /> Simpan nama
          </button>
        </form>
      </SectionCard>

      <SectionCard icon="key" title="PIN" description="PIN adalah tanda tangan digital Anda.">
        <form class="pf-form pf-pin" @submit.prevent="savePin">
          <FormField label="PIN saat ini" field-id="profile-pin-old">
            <template #default="{ id }">
              <input :id="id" v-model="pinForm.current_pin" class="input" type="password"
                     inputmode="numeric" maxlength="6" autocomplete="current-password" placeholder="PIN lama" />
            </template>
          </FormField>
          <FormField label="PIN baru" field-id="profile-pin-new" hint="6 digit angka, tidak mudah ditebak.">
            <template #default="{ id, describedby }">
              <input :id="id" :aria-describedby="describedby" v-model="pinForm.new_pin" class="input"
                     type="password" inputmode="numeric" maxlength="6" autocomplete="new-password" placeholder="6 digit" />
            </template>
          </FormField>
          <FormField label="Ulangi PIN baru" field-id="profile-pin-repeat">
            <template #default="{ id }">
              <input :id="id" v-model="pinForm.confirm_pin" class="input" type="password"
                     inputmode="numeric" maxlength="6" autocomplete="new-password" placeholder="ulangi 6 digit" />
            </template>
          </FormField>
          <button class="btn btn-primary" type="submit" :disabled="savingPin" :aria-busy="savingPin">
            <Icon name="key" :size="16" /> Ubah PIN
          </button>
        </form>
        <p class="pf-note">Jangan bagikan PIN ke siapa pun, termasuk sesama staf.</p>
      </SectionCard>

      <!-- v2.112.0 — MFA TOTP (self-service) -->
      <SectionCard icon="shield" title="Autentikasi dua langkah" description="Lapisan keamanan tambahan saat login.">
        <div v-if="mfaMsg" class="alert alert-success" role="status">
          <Icon name="check-circle" :size="16" /> {{ mfaMsg }}
        </div>
        <ErrorState v-if="mfaErr" :message="mfaErr" @retry="loadMfa" />
        <LoadingState v-if="!mfa && !mfaErr" :rows="2" label="Memuat status MFA…" />
        <template v-else-if="mfa">
          <div class="pf-grid">
            <div>
              <span class="pf-label">Status</span>
              <StatusBadge :tone="mfaDisabledByAdmin ? 'warning' : (mfa.enabled ? 'success' : 'neutral')" dot
                           :label="mfaDisabledByAdmin ? 'Dinonaktifkan Admin' : (mfa.enabled ? 'Aktif' : 'Nonaktif')" />
            </div>
            <div><span class="pf-label">Kebijakan</span><b>{{ mfa.policy_label }}</b></div>
            <div><span class="pf-label">Kode pemulihan</span><b class="tnum">{{ mfa.recovery_left }} tersisa</b></div>
            <div><span class="pf-label">Terdaftar sejak</span><b class="tnum">{{ fmtDT(mfa.enrolled_at) }}</b></div>
            <div v-if="mfaDisabledByAdmin && mfa.disabled_by">
              <span class="pf-label">Oleh Admin</span><b>{{ mfa.disabled_by }}</b>
            </div>
            <div v-if="mfaDisabledByAdmin && mfa.disabled_at">
              <span class="pf-label">Sejak</span><b class="tnum">{{ fmtDT(mfa.disabled_at) }}</b>
            </div>
          </div>

          <div v-if="mfa.required_for_me && !mfa.enabled" class="alert alert-warning pf-warn" role="status">
            <Icon name="alert-triangle" :size="16" />
            <span>
              Role Anda diwajibkan MFA oleh Admin.
              <template v-if="mfa.grace_days_left > 0">
                Sisa masa tenggang {{ Math.ceil(mfa.grace_days_left) }} hari —
                segera aktifkan sebelum tenggang berakhir.
              </template>
              <template v-else>Pendaftaran akan diminta saat login berikutnya.</template>
            </span>
          </div>

          <div class="pf-actions">
            <template v-if="mfaDisabledByAdmin">
              <button v-if="mfa.enabled" class="btn btn-primary" type="button"
                      :disabled="mfaBusy" @click="openReenableMfa">
                <Icon name="shield" :size="16" /> Aktifkan kembali MFA
              </button>
              <button v-else class="btn btn-primary" type="button"
                      :disabled="mfaBusy" @click="openEnableMfa">
                <Icon name="shield" :size="16" /> Daftarkan MFA
              </button>
            </template>
            <template v-else>
              <button v-if="!mfa.enabled" class="btn btn-primary" type="button"
                      :disabled="mfaBusy" @click="openEnableMfa">
                <Icon name="shield" :size="16" /> Aktifkan MFA
              </button>
              <template v-else>
                <button class="btn btn-primary" type="button" :disabled="mfaBusy" @click="openRotateMfa">
                  <Icon name="refresh" :size="16" /> Ganti perangkat
                </button>
                <button class="btn btn-danger" type="button"
                        :disabled="mfaBusy || !mfa.can_disable" @click="confirmDisableMfa">
                  <Icon name="power" :size="16" /> Nonaktifkan MFA
                </button>
              </template>
            </template>
          </div>
          <p v-if="mfaDisabledByAdmin" class="pf-note">
            MFA sedang dinonaktifkan oleh Admin. Aktifkan kembali sendiri untuk
            mengembalikan kewajiban verifikasi dua langkah.
          </p>
          <p v-else-if="mfa.enabled && !mfa.can_disable" class="pf-note">
            MFA tidak dapat dimatikan sendiri karena diwajibkan untuk role Anda.
            Hubungi Admin bila perlu reset.
          </p>
        </template>
      </SectionCard>

      <SectionCard icon="refresh" title="Kode pemulihan"
                   description="Kode sekali pakai bila ponsel authenticator hilang.">
        <p class="pf-note">
          Kode hanya ditampilkan sekali saat dibuat. Simpan di tempat aman dan jangan
          dibagikan. Setiap kode hanya bisa dipakai satu kali.
        </p>
        <p v-if="mfa" class="pf-note tnum">Tersisa {{ mfa.recovery_left }} kode.</p>
        <div class="pf-actions">
          <button v-if="!mfaDisabledByAdmin" class="btn" type="button" :disabled="mfaBusy" @click="openMfaAction('regen')">
            <Icon name="refresh" :size="16" /> Buat ulang kode
          </button>
          <button class="btn" type="button" :disabled="!lastRecoveryCodes.length"
                  @click="downloadRecoveryCodes()">
            <Icon name="download" :size="16" /> Unduh kode
          </button>
        </div>
        <p v-if="mfaDisabledByAdmin" class="pf-note">
          MFA sedang dinonaktifkan Admin; kode pemulihan dikelola oleh Admin.
        </p>
      </SectionCard>
    </template>

    <!-- Modal MFA -->
    <Modal v-if="mfaModal" :title="mfaModal.type === 'codes' ? 'Kode Pemulihan MFA'
      : mfaModal.type === 'enable' ? 'Aktifkan MFA'
      : mfaModal.type === 'rotate' ? 'Verifikasi Authenticator Lama'
      : mfaModal.type === 'reenable' ? 'Aktifkan Kembali MFA'
      : mfaModal.type === 'disable' ? 'Nonaktifkan MFA' : 'Kode Pemulihan Baru'"
      @close="mfaModal = null">
      <div v-if="mfaErr" class="alert alert-error" role="alert">
        <Icon name="alert-triangle" :size="16" /> {{ mfaErr }}
      </div>

      <!-- Pendaftaran -->
      <div v-if="mfaModal.type === 'enable'">
        <p class="pf-note">
          Buka <strong>Microsoft Authenticator</strong> → ketuk <strong>+</strong> →
          <strong>Akun lain</strong> → pindai QR di bawah. Bila kamera bermasalah,
          pilih <strong>Masukkan kode secara manual</strong>.
        </p>
        <div style="text-align:center">
          <img v-if="mfaModal.qr" :src="mfaModal.qr" alt="QR MFA"
               style="width:210px;height:210px;border:1px solid var(--border);border-radius:12px;padding:6px" />
          <p v-else class="alert alert-warning">QR tidak tersedia — gunakan kunci manual.</p>
        </div>
        <details style="margin:8px 0">
          <summary style="cursor:pointer;font-size:12px;color:var(--primary)">Kunci manual</summary>
          <code class="pf-code">{{ mfaModal.secret }}</code>
        </details>
        <FormField label="Kode 6 digit dari aplikasi" field-id="mfa-code">
          <template #default="{ id }">
            <input :id="id" class="input pf-otp" inputmode="numeric" maxlength="6" placeholder="000000"
                   :value="mfaModal.code" @input="mfaCodeInput($event, mfaModal)" />
          </template>
        </FormField>
        <button class="btn btn-primary" type="button" style="width:100%;margin-top:10px"
                :disabled="mfaBusy || mfaModal.code.length !== 6" @click="confirmEnableMfa">
          {{ mfaBusy ? 'Menyimpan…' : 'Aktifkan MFA' }}
        </button>
      </div>

      <!-- Kode pemulihan -->
      <div v-else-if="mfaModal.type === 'codes'">
        <p class="pf-note">
          Simpan kode berikut di tempat aman. Kode hanya ditampilkan sekali dan
          masing-masing bisa dipakai satu kali bila ponsel hilang.
        </p>
        <div class="pf-codes">
          <code v-for="c in mfaModal.codes" :key="c" class="pf-code tnum">{{ c }}</code>
        </div>
        <div class="pf-actions">
          <button class="btn" type="button" @click="copyRecoveryCodes">
            <Icon name="save" :size="16" /> {{ mfaCopied ? 'Tersalin' : 'Salin semua' }}
          </button>
          <button class="btn" type="button" @click="downloadRecoveryCodes(mfaModal.codes)">
            <Icon name="download" :size="16" /> Unduh .txt
          </button>
        </div>
      </div>

      <!-- Rotasi authenticator: verifikasi kode lama dulu -->
      <div v-else-if="mfaModal.type === 'rotate'">
        <p class="pf-note">
          Masukkan kode 6 digit dari authenticator <strong>yang sedang aktif</strong>.
          Setelah terverifikasi, Anda akan memindai QR baru dan perangkat lama tidak
          berlaku lagi.
        </p>
        <FormField label="Kode 6 digit dari authenticator lama" field-id="mfa-code">
          <template #default="{ id }">
            <input :id="id" class="input pf-otp" inputmode="numeric" maxlength="6" placeholder="000000"
                   :value="mfaModal.code" @input="mfaCodeInput($event, mfaModal)" />
          </template>
        </FormField>
        <button class="btn btn-primary" type="button" style="width:100%;margin-top:10px"
                :disabled="mfaBusy || mfaModal.code.length !== 6" @click="startRotateMfa">
          {{ mfaBusy ? 'Memverifikasi…' : 'Lanjut Ganti Perangkat' }}
        </button>
      </div>

      <!-- Reaktivasi setelah dinonaktifkan Admin -->
      <div v-else-if="mfaModal.type === 'reenable'">
        <p class="pf-note">
          Masukkan kode 6 digit dari aplikasi authenticator untuk mengaktifkan
          kembali verifikasi dua langkah. Tindakan ini memerlukan PIN ulang (step-up).
        </p>
        <FormField label="Kode 6 digit dari aplikasi" field-id="mfa-code">
          <template #default="{ id }">
            <input :id="id" class="input pf-otp" inputmode="numeric" maxlength="6" placeholder="000000"
                   :value="mfaModal.code" @input="mfaCodeInput($event, mfaModal)" />
          </template>
        </FormField>
        <button class="btn btn-primary" type="button" style="width:100%;margin-top:10px"
                :disabled="mfaBusy || mfaModal.code.length !== 6" @click="submitReenableMfa">
          {{ mfaBusy ? 'Memproses…' : 'Aktifkan Kembali MFA' }}
        </button>
      </div>

      <!-- Konfirmasi kode (nonaktifkan / kode baru) -->
      <div v-else>
        <p class="pf-note">
          Masukkan kode 6 digit dari aplikasi authenticator untuk memastikan
          tindakan ini benar-benar Anda.
        </p>
        <FormField label="Kode 6 digit dari aplikasi" field-id="mfa-code">
          <template #default="{ id }">
            <input :id="id" class="input pf-otp" inputmode="numeric" maxlength="6" placeholder="000000"
                   :value="mfaModal.code" @input="mfaCodeInput($event, mfaModal)" />
          </template>
        </FormField>
        <button class="btn" :class="mfaModal.type === 'disable' ? 'btn-danger' : 'btn-primary'"
                type="button" style="width:100%;margin-top:10px"
                :disabled="mfaBusy || mfaModal.code.length !== 6" @click="submitMfaAction">
          {{ mfaBusy ? 'Memproses…' : (mfaModal.type === 'disable' ? 'Nonaktifkan MFA' : 'Buat Kode Baru') }}
        </button>
      </div>
    </Modal>
    <ConfirmDialog ref="confirmRef" />
  </div>
</template>

<style scoped>
.profile-view { display: grid; gap: 14px; }
.pf-grid { display: grid; gap: 10px; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); }
.pf-grid .pf-label { display: block; font-size: 11px; color: var(--text-3); margin-bottom: 3px; }
.pf-grid b { font-size: 13px; word-break: break-word; }
.pf-note { font-size: 11px; color: var(--text-3); margin: 10px 0 0; }
.pf-warn { margin: 10px 0 0; line-height: 1.5; }
.pf-form { display: flex; flex-wrap: wrap; gap: 8px; align-items: flex-end; margin-top: 10px; }
.pf-name-field { flex: 1 1 240px; }
.pf-form .input { width: 100%; }
.pf-pin { align-items: flex-start; }
.pf-pin .form-field { flex: 1 1 160px; }
.pf-pin .btn { align-self: flex-end; }
.pf-actions { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.pf-code {
  display: block; background: var(--surface-2); color: var(--text);
  padding: 8px; border-radius: 8px; margin-top: 6px;
  word-break: break-all; font-family: inherit; font-size: 12px;
}
.pf-codes { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin: 10px 0; }
.pf-codes .pf-code {
  margin: 0; text-align: center; background: var(--text); color: var(--surface);
  font-size: 13px; letter-spacing: .04em;
}
.pf-otp { width: 100%; text-align: center; font-size: 20px; letter-spacing: 6px; }
@media (max-width: 480px) {
  .pf-codes { grid-template-columns: 1fr; }
  .pf-pin .btn { width: 100%; }
}
</style>
