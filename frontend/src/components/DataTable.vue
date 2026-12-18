<script setup>
/**
 * DataTable — tabel standar dengan loading, error, empty, slot sel, dan
 * paginasi. Pemotongan data tetap dilakukan pemanggil agar filter bekerja
 * pada dataset penuh (lihat Pager).
 */
import LoadingState from './LoadingState.vue'
import ErrorState from './ErrorState.vue'
import Pager from './Pager.vue'

const props = defineProps({
  columns: { type: Array, default: () => [] },
  rows: { type: Array, default: () => [] },
  rowKey: { type: [String, Function], default: 'id' },
  loading: { type: Boolean, default: false },
  error: { type: String, default: '' },
  loadingLabel: { type: String, default: 'Memuat data…' },
  emptyText: { type: String, default: 'Tidak ada data.' },
  caption: { type: String, default: '' },
  tableClass: { type: String, default: 'tbl' },
  rowClass: { type: Function, default: null },
  page: { type: Number, default: 1 },
  pageCount: { type: Number, default: 1 },
  total: { type: Number, default: 0 },
  unit: { type: String, default: 'data' },
})
defineEmits(['update:page', 'retry'])

function keyFor(row, index) {
  if (typeof props.rowKey === 'function') return props.rowKey(row)
  return row?.[props.rowKey] ?? index
}
</script>

<template>
  <div class="data-table">
    <div v-if="loading"><LoadingState :label="loadingLabel" /></div>
    <div v-else-if="error"><ErrorState :message="error" @retry="$emit('retry')" /></div>
    <template v-else>
      <div class="table-wrap">
        <table :class="[tableClass, { 'is-empty': !rows.length }]">
          <caption v-if="caption" class="sr-only">{{ caption }}</caption>
          <thead>
            <tr>
              <th v-for="col in columns" :key="col.key"
                  :style="{ width: col.width, textAlign: col.align || 'left' }"
                  :scope="'col'"><slot :name="`header-${col.key}`" :column="col">{{ col.label }}</slot></th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, i) in rows" :key="keyFor(row, i)" :class="rowClass ? rowClass(row) : undefined">
              <td v-for="col in columns" :key="col.key" :style="{ textAlign: col.align || 'left' }">
                <slot :name="`cell-${col.key}`" :row="row" :value="row[col.key]" :index="i">
                  {{ row[col.key] }}
                </slot>
              </td>
            </tr>
            <tr v-if="!rows.length">
              <td :colspan="columns.length" class="empty">
                <template v-if="total > 0">
                  <div>Halaman ini kosong.</div>
                  <button type="button" class="btn btn-sm" @click="$emit('update:page', 1)">
                    ← Kembali ke halaman 1
                  </button>
                </template>
                <slot v-else name="empty">{{ emptyText }}</slot>
              </td>
            </tr>
          </tbody>
          <tfoot v-if="$slots['table-footer']">
            <slot name="table-footer" />
          </tfoot>
        </table>
      </div>
      <slot name="footer" :total="total" />
      <Pager :page="page" :page-count="pageCount" :total="total" :unit="unit"
             @update:page="$emit('update:page', $event)" />
    </template>
  </div>
</template>
