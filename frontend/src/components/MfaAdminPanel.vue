<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { api } from '../api'
import SectionCard from './SectionCard.vue'
import StatusBadge from './StatusBadge.vue'
import FormField from './FormField.vue'
import Icon from './Icon.vue'
import DataTable from './DataTable.vue'
import EmptyState from './EmptyState.vue'
import ConfirmDialog from './ConfirmDialog.vue'
import Modal from './Modal.vue'
import { useAuthStore } from '../stores/auth'
import { useStepupStore } from '../stores/stepup'

const auth = useAuthStore()
const stepup = useStepupStore()

const NOTICE = reactive({})
function noticeClass(name) {
  if (NOTICE[name] === 'success') return 'alert-success'
  if (NOTICE[name] === 'warning') return 'alert-warning'
  return 'alert-error'
}

const MFA_COLUMNS = [
  { key: 'username', label: 'Username' },
  { key: 'full_name', label: 'Nama' },
  { key: 'role', label: 'Role' },
  { key: 'branch_code', label: 'Cabang' },
  { key: 'mfa', label: 'MFA' },
  { key: 'enrolled_at', label: 'Terdaftar' },
  { key: 'actions', label: 'Aksi' },
]

const mfaCfg = ref({ policy: 'required_roles', required_roles: [], grace_days: 7 })
const mfaData = ref(null)
const mfaBusy = ref(false)
const mfaMsg = ref('')
const mfaErr = ref('')
const mfaLoading = ref(false)
const mfaSearch = ref('')
const confirmRef = ref(null)
const qrModal = ref(null)
const ask = (message, opts) => confirmRef.value?.open(message, opts) ?? Promise.resolve(false)

async function runAction(fn, label, fallbackMsg) {
  mfaBusy.value = true
  mfaMsg.value = ''
  mfaErr.value = ''
  try {
    const d = await stepup.require(fn, label)
    if (!d) return
    mfaMsg.value = d.msg || fallbackMsg; NOTICE['mfaMsg'] = 'success'
    await loadMfaSettings()
  } catch (e) {
    mfaMsg.value = e.message || 'Aksi MFA gagal.'; NOTICE['mfaMsg'] = 'error'
  } finally {
    mfaBusy.value = false
  }
}

async function disableUser(username) {
  const ok = await ask(
    `Nonaktifkan MFA untuk ${username}?\n\nUser tidak akan diminta kode authenticator saat login. ` +
    'Rahasia TOTP & kode pemulihan tetap tersimpan. Tindakan ini memerlukan PIN ulang ' +
    '(step-up) dan tercatat di Audit Log.',
    { title: 'Nonaktifkan MFA', confirmText: 'Ya, lanjutkan', danger: true },
  )
  if (!ok) return
  await runAction(
    () => api(`/api/security/mfa/users/${encodeURIComponent(username)}/disable`, { method: 'POST' }),
    `Nonaktifkan MFA ${username}`,
    'MFA dinonaktifkan.',
  )
}

async function enableUser(username) {
  await runAction(
    () => api(`/api/security/mfa/users/${encodeURIComponent(username)}/enable`, { method: 'POST' }),
    `Aktifkan MFA ${username}`,
    'MFA diaktifkan.',
  )
}

async function revealUser(username) {
  mfaBusy.value = true
  mfaMsg.value = ''
  mfaErr.value = ''
  try {
    const d = await stepup.require(
      () => api(`/api/security/mfa/users/${encodeURIComponent(username)}/reveal`, { method: 'POST' }),
      `Lihat QR MFA ${username}`,
    )
    if (!d) return
    qrModal.value = {
      username,
      qr: d.qr || '',
      secret: d.secret || '',
      otpauth_uri: d.otpauth_uri || '',
      account: d.account || username,
      issuer: d.issuer || '',
    }
    await loadMfaSettings()
  } catch (e) {
    mfaMsg.value = e.message || 'Gagal mengambil QR MFA.'; NOTICE['mfaMsg'] = 'error'
  } finally {
    mfaBusy.value = false
  }
}

function closeQr() {
  qrModal.value = null
}

async function resetUser(username) {
  const ok = await ask(
    `Reset MFA untuk ${username}?\n\nRahasia TOTP & kode pemulihan dihapus. ` +
    'User akan mendaftar ulang saat login berikutnya (bila role-nya wajib MFA).',
    { confirmText: 'Ya, reset', danger: true },
  )
  if (!ok) return
  await runAction(
    () => api(`/api/security/mfa/users/${encodeURIComponent(username)}/reset`, { method: 'POST' }),
    `Reset MFA ${username}`,
    'MFA direset.',
  )
}

async function loadMfaSettings() {
  mfaLoading.value = true
  mfaErr.value = ''
  try {
    const d = await api('/api/security/mfa/settings')
    mfaData.value = d
    mfaCfg.value = {
      policy: d.policy,
      required_roles: [...(d.required_roles || [])],
      grace_days: d.grace_days,
    }
  } catch (e) {
    mfaErr.value = e.message || 'Gagal memuat pengaturan MFA.'
  } finally { mfaLoading.value = false }
}

function mfaRoleChecked(role) {
  return mfaCfg.value.required_roles.includes(role)
}

function toggleMfaRole(role) {
  const list = mfaCfg.value.required_roles
  const i = list.indexOf(role)
  if (i >= 0) list.splice(i, 1)
  else list.push(role)
}

async function saveMfaSettings() {
  mfaBusy.value = true
  mfaMsg.value = ''
  try {
    const d = await stepup.require(
      () => api('/api/security/mfa/settings', {
        method: 'PUT',
        body: {
          policy: mfaCfg.value.policy,
          required_roles: mfaCfg.value.required_roles,
          grace_days: Number(mfaCfg.value.grace_days) || 0,
        },
      }),
      'Simpan kebijakan MFA',
    )
    if (!d) return
    mfaMsg.value = (d.msg || 'Kebijakan MFA disimpan.'); NOTICE['mfaMsg'] = 'success'
    await loadMfaSettings()
  } catch (e) {
    mfaMsg.value = e.message; NOTICE['mfaMsg'] = 'error'
  } finally {
    mfaBusy.value = false
  }
}

function mfaStatus(u) {
  const override = u.mfa_override || 'inherit'
  if (override === 'disabled' && !u.mfa_enabled) {
    return { tone: 'warning', label: 'Dinonaktifkan Admin — belum terdaftar' }
  }
  if (override === 'disabled') return { tone: 'danger', label: 'Dinonaktifkan Admin' }
  if (override === 'required') return { tone: 'info', label: 'Wajib (Admin)' }
  if (u.mfa_enabled) return { tone: 'success', label: 'Aktif' }
  return { tone: 'neutral', label: 'Belum aktif' }
}

function fmtDT(s) {
  if (!s) return '—'
  const t = s.includes('T') ? s : s.replace(' ', 'T')
  return new Date(t).toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' })
}

const mfaUsersFiltered = computed(() => {
  const q = mfaSearch.value.trim().toLowerCase()
  const rows = mfaData.value?.users || []
  if (!q) return rows.slice(0, 60)
  return rows.filter((u) =>
    (u.username || '').toLowerCase().includes(q) ||
    (u.full_name || '').toLowerCase().includes(q) ||
    (u.role || '').toLowerCase().includes(q)
  ).slice(0, 200)
})

onMounted(() => {
  loadMfaSettings()
})
</script>

<template>
  <div>
  <SectionCard id="sec-mfa" icon="shield" title="Verifikasi Dua Langkah (MFA)"
               description="Selain PIN, user memasukkan kode 6 digit dari aplikasi authenticator (Microsoft Authenticator, Google Authenticator, Authy, dsb.). Default: wajib untuk semua role kecuali marketing, ob, driver. Masa tenggang mencegah lockout massal saat kebijakan baru diaktifkan.">
    <template #actions>
      <StatusBadge v-if="auth.isHoAdmin" tone="warning" label="HO-only" />
      <StatusBadge tone="info"
                   :label="`Terdaftar ${mfaData?.stats?.enrolled || 0} / ${mfaData?.stats?.total || 0} user aktif`" />
      <button v-if="auth.isHoAdmin" class="btn btn-primary btn-sm" :disabled="mfaBusy"
              @click="saveMfaSettings"><Icon name="save" :size="14" /> Simpan kebijakan MFA</button>
    </template>

    <p v-if="auth.isHoAdmin" class="muted mfa-last-change" style="font-size:11px;margin:0 0 10px;">
      Perubahan terakhir:
      <template v-if="mfaData?.last_change">
        <b>{{ mfaData.last_change.by }}</b> · {{ mfaData.last_change.at }}
      </template>
      <template v-else>Belum ada perubahan tercatat.</template>
    </p>
    <p v-else class="muted" style="font-size:11px;margin:0 0 10px;">
      Kebijakan global dikelola Admin Pusat.
    </p>

    <div v-if="mfaMsg" class="alert" role="status" aria-live="polite"
         :class="noticeClass('mfaMsg')"
         style="margin:0 0 10px;">{{ mfaMsg }}</div>

    <template v-if="auth.isHoAdmin">
      <div class="form-grid">
        <FormField label="Kebijakan MFA" field-id="mfa-policy">
          <template #default="{ id }">
            <select :id="id" class="select" v-model="mfaCfg.policy">
              <option value="off">Nonaktif — kill switch (tidak ada yang diminta)</option>
              <option value="optional">Opsional — user boleh mendaftar sendiri</option>
              <option value="required_roles">Wajib untuk role terpilih</option>
            </select>
          </template>
        </FormField>
        <FormField label="Masa tenggang (hari)" field-id="mfa-grace"
                   hint="Hanya berlaku untuk kebijakan Wajib: user yang belum mendaftar masih bisa login sampai tenggang habis. Set 0 untuk menegakkan segera.">
          <template #default="{ id, describedby }">
            <input :id="id" :aria-describedby="describedby" class="input" type="number" min="0" max="365"
                   v-model.number="mfaCfg.grace_days" />
          </template>
        </FormField>
      </div>
      <p v-if="mfaData?.grace_days_left > 0" class="muted" style="font-size:11px;margin:6px 0 0;">
        Sisa masa tenggang: <b>{{ Math.ceil(mfaData.grace_days_left) }} hari</b>.
      </p>

      <div v-if="mfaCfg.policy === 'required_roles'" style="margin-top:10px;">
        <b style="font-size:12px;">Role yang wajib MFA</b>
        <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:8px;">
          <label v-for="r in (mfaData?.roles || [])" :key="r.role"
                 style="display:flex;align-items:center;gap:6px;border:1px solid var(--border);border-radius:8px;padding:5px 9px;font-size:12px;cursor:pointer;">
            <input type="checkbox" :checked="mfaRoleChecked(r.role)"
                   @change="toggleMfaRole(r.role)" />
            {{ r.role }}
            <span class="muted" style="font-size:10px;">{{ r.enrolled }}/{{ r.total }}</span>
          </label>
        </div>
        <p class="muted" style="font-size:10px;margin-top:6px;">
          Angka = sudah mendaftar / total user aktif pada role tersebut.
          Role <b>marketing, ob, driver</b> default tidak dicentang.
        </p>
      </div>
    </template>

    <div style="margin-top:16px;border-top:1px solid var(--border);padding-top:12px;">
      <div class="row" style="justify-content:space-between;gap:8px;flex-wrap:wrap;">
        <b style="font-size:12px;">Status per user</b>
        <FormField label="Cari user" field-id="mfa-search" class="mfa-search-field">
          <template #default="{ id }">
            <input :id="id" class="input" style="max-width:240px;" v-model="mfaSearch"
                   placeholder="Cari username / nama / role…" />
          </template>
        </FormField>
      </div>
      <DataTable :columns="MFA_COLUMNS" :rows="mfaUsersFiltered" row-key="username"
                 table-class="tbl mfa-table" caption="Status MFA per user"
                 :loading="mfaLoading" loading-label="Memuat status MFA…"
                 :error="mfaErr" @retry="loadMfaSettings">
        <template #cell-username="{ row: u }"><code>{{ u.username }}</code></template>
        <template #cell-branch_code="{ row: u }">{{ u.branch_code || '—' }}</template>
        <template #cell-mfa="{ row: u }">
          <StatusBadge :tone="mfaStatus(u).tone" :label="mfaStatus(u).label" />
        </template>
        <template #cell-enrolled_at="{ row: u }">
          <span class="muted">{{ u.mfa_enrolled_at ? fmtDT(u.mfa_enrolled_at) : '—' }}</span>
        </template>
        <template #cell-actions="{ row: u }">
          <div class="row mfa-actions" style="gap:6px;flex-wrap:wrap;">
            <button v-if="u.mfa_override !== 'disabled'" class="btn btn-sm"
                    :disabled="mfaBusy || u.username === auth.user?.user_name"
                    :title="u.username === auth.user?.user_name ? 'Akun sendiri tidak dapat dinonaktifkan' : undefined"
                    @click="disableUser(u.username)">Nonaktifkan MFA</button>
            <button v-else class="btn btn-sm" :disabled="mfaBusy"
                    @click="enableUser(u.username)">Aktifkan MFA</button>
            <button v-if="u.mfa_enabled" class="btn btn-sm" :disabled="mfaBusy"
                    @click="revealUser(u.username)">Lihat QR</button>
            <button v-if="auth.isHoAdmin && u.mfa_enabled" class="btn btn-sm" :disabled="mfaBusy"
                    @click="resetUser(u.username)">Reset</button>
          </div>
        </template>
        <template #empty>
          <EmptyState icon="users" message="Tidak ada user yang cocok"
                      hint="Ubah kata pencarian atau muat ulang data MFA." />
        </template>
      </DataTable>
      <p class="muted" style="font-size:10px;margin-top:6px;">
        Nonaktifkan MFA melepas kewajiban verifikasi tanpa menghapus rahasia TOTP.
        Semua aksi admin memerlukan PIN ulang (step-up) dan tercatat di Audit Log.
      </p>
    </div>
  </SectionCard>

  <ConfirmDialog ref="confirmRef" />

  <Modal v-if="qrModal" :title="`QR MFA — ${qrModal.username}`" @close="closeQr">
    <p style="font-size:12px;margin-top:0;">
      <Icon name="alert-triangle" :size="14" />
      Kunci manual dapat dipakai menyambungkan perangkat authenticator kedua.
      Jangan bagikan kunci ini kepada siapa pun.
    </p>
    <div v-if="qrModal.qr" style="margin:10px 0;text-align:center;">
      <img :src="qrModal.qr" alt="QR MFA" style="max-width:220px;width:100%;height:auto;" />
    </div>
    <p v-else class="muted" style="font-size:12px;">
      QR tidak tersedia — gunakan kunci manual.
    </p>
    <div style="margin:10px 0;">
      <span class="muted" style="font-size:11px;">Kunci manual</span>
      <div><code class="mfa-secret">{{ qrModal.secret }}</code></div>
    </div>
    <div class="row" style="justify-content:flex-end;">
      <button class="btn" @click="closeQr">Tutup</button>
    </div>
  </Modal>
  </div>
</template>
