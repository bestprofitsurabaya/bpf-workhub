<script setup>
import { computed, ref } from 'vue'
import PageHeader from '../components/PageHeader.vue'
import SectionCard from '../components/SectionCard.vue'
import FilterBar from '../components/FilterBar.vue'
import DataTable from '../components/DataTable.vue'
import StatusBadge from '../components/StatusBadge.vue'
import Icon from '../components/Icon.vue'
import EmptyState from '../components/EmptyState.vue'
import { useRealtimeStore } from '../stores/realtime'
import { ACCESS_MATRIX, MATRIX_ROLE_ORDER } from '../config/accessMatrix'
import { ROLE_META } from '../stores/auth'
import { csvLine, csvMeta, downloadCsv } from '../utils/csv.js'

const rt = useRealtimeStore()

const search = ref('')
const filterRole = ref('')
const filterScope = ref('')

const COLUMNS = [
  { key: 'menu', label: 'Menu' },
  { key: 'group', label: 'Grup' },
  { key: 'scope', label: 'Lingkup' },
  { key: 'roles', label: 'Peran yang diizinkan' },
  { key: 'actions', label: 'Tindakan (ringkasan)' },
]

const roleLabel = (role) => ROLE_META[role]?.label || role

const rows = computed(() => {
  const q = search.value.trim().toLowerCase()
  return ACCESS_MATRIX.filter((r) => {
    if (filterScope.value && r.scope !== filterScope.value) return false
    if (filterRole.value && !r.roles.includes(filterRole.value)) return false
    if (!q) return true
    return [r.label, r.group, r.path, ...r.actions]
      .join(' ').toLowerCase().includes(q)
  })
})

const hasActiveFilter = computed(() => !!search.value || !!filterRole.value || !!filterScope.value)
function resetFilters() {
  search.value = ''
  filterRole.value = ''
  filterScope.value = ''
}

const hoCount = computed(() => ACCESS_MATRIX.filter((r) => r.scope === 'HO').length)
const branchCount = computed(() => ACCESS_MATRIX.length - hoCount.value)

function stamp() {
  const d = new Date()
  const pad = (n) => String(n).padStart(2, '0')
  return {
    file: `${d.getFullYear()}${pad(d.getMonth() + 1)}${pad(d.getDate())}_${pad(d.getHours())}${pad(d.getMinutes())}`,
    label: `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`,
  }
}

function exportCsv() {
  const { file, label } = stamp()
  const lines = [
    csvMeta('Matriks Akses — bukti dokumentasi, bukan mesin otorisasi kedua', 6),
    csvMeta(`Dibuat: ${label} · Sumber: konfigurasi eksplisit + meta rute frontend`, 6),
    csvMeta('Backend tetap penentu izin; matriks ini untuk audit, bukan penegak akses.', 6),
    csvMeta(`Filter: role=${filterRole.value || 'semua'}, lingkup=${filterScope.value || 'semua'}, cari=${search.value || '-'}`, 6),
    csvLine(['Grup', 'Menu', 'Path', 'Lingkup', 'Peran', 'Tindakan']),
    ...rows.value.map((r) => csvLine([
      r.group, r.label, r.path, r.scope,
      r.roles.map(roleLabel).join('; '), r.actions.join('; '),
    ])),
  ]
  downloadCsv(`matriks_akses_${file}.csv`, lines)
  rt.push('CSV ekspor diunduh', 'success')
}
</script>

<template>
  <div>
    <PageHeader icon="lock" title="Matriks Akses"
                subtitle="Peran × menu/tindakan × lingkup — bukti tata kelola, bukan mesin otorisasi kedua.">
      <button class="btn" @click="exportCsv" title="Unduh bukti matriks akses (CSV)">
        <Icon name="download" :size="16" /> Ekspor CSV
      </button>
    </PageHeader>

    <SectionCard icon="shield" title="Bukti dokumentasi akses"
                 description="Matriks ini menjelaskan siapa boleh membuka menu dan tindakan apa yang tersedia. Sumbernya konfigurasi eksplisit yang diuji terhadap meta rute frontend; backend (role_required + scoping cabang) tetap penentu izin.">
      <div class="row" style="gap:8px;flex-wrap:wrap;">
        <StatusBadge tone="info" :label="`${ACCESS_MATRIX.length} menu`" />
        <StatusBadge tone="neutral" :label="`${MATRIX_ROLE_ORDER.length} peran`" />
        <StatusBadge tone="warning" :label="`${hoCount} menu HO`" />
        <StatusBadge tone="success" :label="`${branchCount} menu cabang`" />
      </div>
    </SectionCard>

    <FilterBar :result-count="rows.length" unit="menu" :show-reset="hasActiveFilter" @reset="resetFilters">
      <div class="filter-field" style="min-width:220px;flex:1;">
        <label class="filter-label" for="matrix-search">Cari menu</label>
        <input id="matrix-search" class="input" v-model="search"
               placeholder="Menu, path, atau tindakan…" aria-label="Cari menu atau tindakan" />
      </div>
      <div class="filter-field" style="min-width:170px;">
        <label class="filter-label" for="matrix-role">Peran</label>
        <select id="matrix-role" class="select" v-model="filterRole" aria-label="Filter peran">
          <option value="">Semua peran</option>
          <option v-for="r in MATRIX_ROLE_ORDER" :key="r" :value="r">{{ roleLabel(r) }}</option>
        </select>
      </div>
      <div class="filter-field" style="min-width:150px;">
        <label class="filter-label" for="matrix-scope">Lingkup</label>
        <select id="matrix-scope" class="select" v-model="filterScope" aria-label="Filter lingkup">
          <option value="">Semua lingkup</option>
          <option value="HO">HO / Pusat</option>
          <option value="Cabang">Cabang</option>
        </select>
      </div>
    </FilterBar>

    <SectionCard title="Daftar menu & hak akses"
                 description="Klik Ekspor CSV untuk menyimpan bukti yang sedang tampil (mengikuti filter).">
      <DataTable :columns="COLUMNS" :rows="rows" row-key="path" caption="Matriks akses per menu">
        <template #cell-menu="{ row: r }">
          <b><Icon :name="r.icon" :size="15" /> {{ r.label }}</b>
          <div class="muted" style="font-size:11px;"><code>{{ r.path }}</code></div>
        </template>
        <template #cell-group="{ row: r }"><span class="muted">{{ r.group }}</span></template>
        <template #cell-scope="{ row: r }">
          <StatusBadge :tone="r.scope === 'HO' ? 'warning' : 'neutral'"
                       :label="r.scope === 'HO' ? 'HO / Pusat' : 'Cabang'" />
        </template>
        <template #cell-roles="{ row: r }">
          <span style="display:inline-flex;flex-wrap:wrap;gap:3px;">
            <StatusBadge v-for="role in r.roles" :key="role" tone="info" :label="roleLabel(role)" />
          </span>
        </template>
        <template #cell-actions="{ row: r }">
          <span class="muted" style="font-size:11px;">{{ r.actions.join(' · ') }}</span>
        </template>
        <template #empty>
          <EmptyState icon="search" message="Tidak ada menu yang cocok"
                      hint="Ubah kata pencarian atau reset filter peran dan lingkup." />
        </template>
        <template #footer>
          <Icon name="info" :size="14" />
          Matriks adalah bukti/dokumentasi. Perubahan izin tetap dilakukan di backend
          dan diuji lewat guard rute/endpoint — bukan dari halaman ini.
        </template>
      </DataTable>
    </SectionCard>
  </div>
</template>

<style scoped>
.filter-field { display: flex; flex-direction: column; gap: 3px; }
.filter-label { font-size: 10.5px; font-weight: 600; color: var(--text-3); }
</style>
