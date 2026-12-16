<script setup>
/**
 * KPI meja kerja BBM (v2.104.0 — Fase 3, poin "angka → baris").
 *
 * Empat angka yang selama ini hanya informatif kini bisa diklik: setiap kartu
 * membuka daftar baris yang terfilter di tab operasional. Angkanya datang
 * dari `/api/bbm/workspace/summary` — definisi tunggal yang sama dengan
 * Rekap/Realisasi/Analisis (modules/bbm_scope.py), bukan angka terpisah.
 *
 * Kartu TIDAK menjalankan aksi uang; hanya memindahkan pengguna ke daftar
 * baris sumber. Aksi uang tetap lewat endpoint + step-up yang sudah ada.
 */
import { computed, onMounted, ref, watch } from 'vue'
import { api } from '../api'
import SectionCard from './SectionCard.vue'
import StatCard from './StatCard.vue'
import StatusBadge from './StatusBadge.vue'

const props = defineProps({
  scope: { type: Object, default: null },
})
const emit = defineEmits(['open'])

const data = ref(null)
const loading = ref(true)
const err = ref('')

const fmt = (n) => 'Rp ' + Number(n || 0).toLocaleString('id-ID')

const CARDS = [
  {
    key: 'klaim_dibayar',
    label: 'Klaim dibayar',
    icon: 'wallet',
    color: '#2563eb',
    tab: 'bbm',
    filters: { bbmTab: 'history', bbmType: 'CLAIM' },
    pick: (d) => d?.claims?.dibayar,
    hint: 'Klaim BBM sudah dibayar / diarsipkan',
  },
  {
    key: 'lpj_sah',
    label: 'LPJ sah',
    icon: 'receipt',
    color: '#059669',
    tab: 'bbm',
    filters: { bbmTab: 'history', bbmType: 'CASH_LPJ' },
    pick: (d) => d?.claims?.lpj_sah,
    hint: 'LPJ kasbon yang sah (verified_ga/archived)',
  },
  {
    key: 'voucher_sah',
    label: 'Voucher rekanan',
    icon: 'credit-card',
    color: '#0d9488',
    tab: 'voucher',
    filters: {},
    pick: (d) => d?.claims?.voucher_sah,
    hint: 'Voucher terverifikasi GA (dihitung sekali)',
  },
  {
    key: 'kasbon_cair',
    label: 'Kasbon cair',
    icon: 'wallet',
    color: '#7c3aed',
    tab: 'kasbon',
    filters: { kasbon: 'cair' },
    pick: (d) => d?.kasbon?.cair,
    hint: 'Dana sudah diserahkan ke driver',
  },
  {
    key: 'outstanding',
    label: 'Dana di driver',
    icon: 'car',
    color: '#d97706',
    tab: 'kasbon',
    filters: { kasbon: 'outstanding' },
    pick: (d) => d?.kasbon?.outstanding,
    hint: 'Kasbon belum ada LPJ — perlu ditagih',
  },
]

const cards = computed(() =>
  CARDS.map((c) => {
    const m = c.pick(data.value) || {}
    return { ...c, amount: m.amount ?? 0, count: m.count ?? 0 }
  })
)

const periodLabel = computed(() => {
  const s = data.value?.period?.start
  const e = data.value?.period?.end
  return s && e ? `${s} s/d ${e}` : ''
})

// Cakupan KPI = cabang sesi (server mengembalikan meta.branch). Angka ini
// ditampilkan bersama label cabang supaya tidak pernah tertukar dengan
// laporan lintas-cabang (Realisasi bisa "Semua Cabang" untuk HO/Admin Pusat).
const branchLabel = computed(() => {
  const b = data.value?.meta?.branch
  return b ? String(b).toUpperCase() : '-'
})

async function load() {
  loading.value = true
  err.value = ''
  try {
    const p = { start_date: props.scope?.start, end_date: props.scope?.end }
    data.value = await api('/api/bbm/workspace/summary', { params: p })
  } catch (e) {
    data.value = null
    err.value = e?.data?.error || e?.message || 'Gagal memuat ringkasan'
  } finally {
    loading.value = false
  }
}

function openCard(card) {
  emit('open', { tab: card.tab, filters: card.filters, label: card.label })
}

watch(() => props.scope, load)
onMounted(load)
</script>

<template>
  <SectionCard data-testid="bbm-kpi" title="KPI Periode Ini" icon="chart"
              description="Klik angka untuk membuka daftar baris sumbernya.">
    <template #actions>
      <span v-if="periodLabel" class="muted" style="font-size:11px;">{{ periodLabel }}</span>
      <StatusBadge tone="neutral" :label="`Cabang: ${branchLabel}`" data-testid="kpi-branch" />
    </template>

    <div v-if="loading" class="muted" style="font-size:12px;">Memuat ringkasan…</div>
    <div v-else-if="err" class="alert alert-error" role="status">{{ err }}</div>
    <div v-else class="kpi-strip">
      <button v-for="c in cards" :key="c.key" type="button" class="kpi-link"
              :data-testid="'kpi-' + c.key"
              :aria-label="c.label + ' — buka daftar baris'"
              @click="openCard(c)">
        <StatCard :icon="c.icon" :label="c.label" :value="fmt(c.amount)" :color="c.color"
                  :sub="`${c.count} baris · ${c.hint}`" />
      </button>
    </div>
  </SectionCard>
</template>

<style scoped>
.kpi-strip { display: flex; gap: 10px; flex-wrap: wrap; }
.kpi-link {
  flex: 1 1 190px; min-width: 190px; padding: 0; border: none; background: none;
  text-align: left; font: inherit; color: inherit; cursor: pointer; border-radius: 10px;
}
.kpi-link:hover { transform: translateY(-1px); }
.kpi-link:focus-visible { outline: 2px solid var(--primary, #2563eb); outline-offset: 2px; }
</style>
