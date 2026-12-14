# CCTV UI Redesign — Implementation Plan (Pilot Batch 0)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mengganti tampilan CCTV Surabaya dengan konsol dua kolom (monitor + kontrol), timeline rekaman yang menunjukkan segmen dan celah, serta panel job/riwayat yang informatif — tanpa mengubah API atau logika backend.

**Architecture:** Satu view (`CctvView.vue`) dipecah menjadi komponen presentasional baru (`ArchiveTimeline`, `JobProgress`) yang menyusun ulang data yang sudah disediakan API CCTV. Semua primitif tampilan memakai komponen global (`PageHeader`, `SectionCard`, `StatusBadge`, `DataTable`, `EmptyState`, `LoadingState`, `ErrorState`) dan token `main.css`; deklarasi lokal `.card/.btn/.badge` dihapus.

**Tech Stack:** Vue 3 `<script setup>`, Vite 8, Vitest + happy-dom, Playwright (screenshot), Python Flask (backend, tidak diubah).

**Spec:** `docs/internal/UI_REDESIGN.md`

## Global Constraints

- Tidak mengubah endpoint, parameter, atau bentuk respons API. Hanya `frontend/src/`.
- Tidak menambah dependensi npm.
- `CCTV_MAX_WINDOW_MIN` default **60** → timeline menggambarkan jendela terpilih (maks. 60 menit), bukan 24 jam.
- Data uji bersifat produksi-anonim: DVR1/DVR2, kanal SECRETARY, dua segmen 120 dtk + celah 300 dtk.
- Semua aksi destruktif berlabel teks + konfirmasi; semua tombol ikon punya `aria-label` dan `title`.
- Layout wajib utuh pada 1440, 768, 390 px dan mode gelap.
- Versi rilis pilot: **v2.146.0**; rilis ini harus lolos `scripts/check_version_stamps.py`.
- Deploy memakai alur yang sudah terbukti: bundle → NAS → `git merge --ff-only` → `docker compose build web && up -d web` → health check.

## Review Focus

- **Jendela tanpa rekaman sama sekali** → timeline kosong harus menjelaskan "tidak ada rekaman pada jendela ini", bukan pita kosong tanpa arti.
- **Rentang melewati tengah malam** (23:50 → 00:10) → jam mulai/selesai tetap benar dan segmen hari berikutnya tidak jatuh negatif.
- **Celah di awal atau akhir jendela** (rekaman tidak menutup jendela) → timeline tidak boleh menggambar segmen melewati batas jendela.
- **Pemilihan lewat tengah malam di timeline** (drag dari 23:50 ke 00:10) → pilihan dibatalkan dengan pesan, bukan menghasilkan rentang negatif.
- **DVR/kanal diganti saat snapshot masih dimuat** → hasil lama tidak boleh menimpa kanal baru.

---

### Task 1: Harness screenshot + baseline "sebelum"

**Files:**
- Create: `frontend/e2e/fixtures/cctv.ts`
- Create: `frontend/e2e/cctv-visual.spec.ts`
- Create: `docs/internal/ui/` (hasil PNG + `sample.jpg`)

**Interfaces:**
- Consumes: `api()` dari `frontend/src/api.js` (endpoint yang dipanggil view).
- Produces: `installCctvStubs(page)` yang mencegat `**/api/**` dan mengembalikan fixture CCTV; dipakai ulang Task 5.

- [ ] **Step 1: Pasang dependensi frontend** — `cd frontend && npm ci`.
- [ ] **Step 2: Tulis fixture + stub.** `installCctvStubs` melayani `/api/auth/me`, `/api/branches/current`, `/api/nav/badges`, `/api/cctv/status`, `/channels`, `/zones`, `/jobs`, `/search`, `/snapshot`, plus catch-all. Bentuk respons mengikuti produksi; **zona memakai `box: [x,y,w,h]`** karena `zones.save` menormalkan ke list.
- [ ] **Step 3: Tulis spec screenshot** `/app/cctv` → `before-cctv-{1440,768,390}.png` + dark 1440.
- [ ] **Step 4: Jalankan** `E2E_BASE_URL=http://127.0.0.1:5173 E2E_CHROMIUM_PATH=/usr/bin/chromium npx playwright test e2e/cctv-visual.spec.ts` → 2 passed, 4 PNG.
- [ ] **Step 5: Commit** `test(ui): harness screenshot CCTV dengan fixture API`.

---

### Task 2: Alternatif desain Stitch

**Files:** `docs/internal/ui/stitch-brief.md`, `stitch-A.png`, `stitch-B.png`, `DECISION.md`

- [ ] **Step 1:** Project `projects/15257528390691883594`, design system `assets/8241255816511172669` (Inter, primary `#2563eb`, radius 12, light).
- [ ] **Step 2:** Brief berisi data anonim, komponen wajib, dan larangan (emoji, gradient, ALL-CAPS, monospace).
- [ ] **Step 3:** Dua alternatif: A konsol dua kolom, B satu kolom berlangkah.
- [ ] **Step 4:** Unduh screenshot ke `docs/internal/ui/`.
- [ ] **Step 5:** Pilih **A — Konsol**, catat revisi wajib di `DECISION.md`.

---

### Task 3: `ArchiveTimeline.vue`

**Files:**
- Create: `frontend/src/components/ArchiveTimeline.vue`
- Create: `frontend/src/components/ArchiveTimeline.test.js`

**Interfaces:**
- Props: `segments: Array<{begin:string,end:string,tag?:string}>`, `windowStart: string`, `windowEnd: string` (`YYYY-MM-DD HH:MM:SS`), `modelValue: {start:string,end:string}` (`HH:MM`), `gaps: number[]`, `now: string`.
- Emits: `update:modelValue({start,end})`.
- Produces: `segmentsInWindow(segments, windowStart, windowEnd)` → `Array<{left,width,label,gapAfter}>` persen 0–100; diekspor untuk tes. Juga `windowLabel(windowStart, windowEnd)`.

- [ ] **Step 1: Tulis tes yang gagal**

```js
import { mount } from '@vue/test-utils'
import ArchiveTimeline, { segmentsInWindow } from './ArchiveTimeline.vue'

const W = { start: '2026-12-11 13:20:00', end: '2026-12-11 13:27:00' }

test('segmen dipetakan proporsional dan celah dihitung', () => {
  const out = segmentsInWindow([
    { begin: '2026-12-11 13:20:00', end: '2026-12-11 13:21:00' },
    { begin: '2026-12-11 13:26:00', end: '2026-12-11 13:27:00' },
  ], W.start, W.end)
  expect(out.map(s => [Math.round(s.left), Math.round(s.width), s.gapAfter]))
    .toEqual([[0, 14, 300], [86, 14, 0]])
})

test('segmen di luar jendela dipotong ke batas', () => {
  const out = segmentsInWindow([
    { begin: '2026-12-11 13:00:00', end: '2026-12-11 13:22:00' },
  ], W.start, W.end)
  expect(Math.round(out[0].left)).toBe(0)
  expect(Math.round(out[0].width)).toBe(29)
})

test('klik segmen mengisi rentang tepat segmen itu', async () => {
  const w = mount(ArchiveTimeline, { props: { windowStart: W.start, windowEnd: W.end,
    segments: [{ begin: '2026-12-11 13:20:00', end: '2026-12-11 13:21:00' }],
    modelValue: { start: '13:20', end: '13:27' }, gaps: [], now: W.end } })
  await w.find('[data-seg="0"]').trigger('click')
  expect(w.emitted('update:modelValue')[0][0]).toEqual({ start: '13:20', end: '13:21' })
})

test('render menyebut jumlah segmen dan celah untuk pembaca layar', () => {
  const w = mount(ArchiveTimeline, { props: { windowStart: W.start, windowEnd: W.end,
    segments: [], modelValue: { start: '13:20', end: '13:27' }, gaps: [], now: W.end } })
  expect(w.get('[role="img"]').attributes('aria-label')).toContain('Tidak ada rekaman')
})
```

- [ ] **Step 2: Jalankan, pastikan gagal** — `cd frontend && npx vitest run src/components/ArchiveTimeline.test.js` → module not found.
- [ ] **Step 3: Implementasikan** track 44 px di `--footage-bg`; segmen `--footage-seg`; celah hatch `--footage-gap`; playhead `--footage-now`; klik segmen mengisi rentang; drag memilih rentang; `pointercancel` membatalkan; `role="img"` + `aria-label` merangkum segmen, celah, durasi. Batas jendela: segmen dipotong ke `[windowStart, windowEnd]`.
- [ ] **Step 4: Tes lulus** — 4 passed.
- [ ] **Step 5: Commit** `feat(ui): komponen ArchiveTimeline dengan segmen dan celah`.

---

### Task 4: `JobProgress.vue`

**Files:** `frontend/src/components/JobProgress.vue`, `frontend/src/components/JobProgress.test.js`

**Interfaces:**
- Props: `job: {status,stage,progress,message,created_at,updated_at,mode}`.
- Produces: `etaSeconds(job, nowMs)` → `number | null`; `stageLabel(stage)` → string.
- Emits: `cancel`.

- [ ] **Step 1: Tulis tes yang gagal**

```js
import { mount } from '@vue/test-utils'
import JobProgress, { etaSeconds, stageLabel } from './JobProgress.vue'

test('label tahap berbahasa Indonesia', () => {
  expect(stageLabel('unduh')).toBe('Mengunduh rekaman')
  expect(stageLabel('susun')).toBe('Menyusun MP4')
  expect(stageLabel('analisis')).toBe('Menganalisis objek')
})

test('ETA null saat progress belum cukup', () => {
  expect(etaSeconds({ status: 'jalan', progress: 2, created_at: '2026-12-11T13:00:00+07:00' }, 0)).toBe(null)
})

test('ETA dihitung dari laju progress', () => {
  const job = { status: 'jalan', progress: 50, created_at: '2026-12-11T13:00:00+07:00' }
  const now = Date.parse('2026-12-11T13:02:00+07:00')
  expect(etaSeconds(job, now)).toBe(120)
})

test('job selesai tidak menampilkan tombol batal', () => {
  const w = mount(JobProgress, { props: { job: { status: 'selesai', progress: 100 } } })
  expect(w.find('[data-testid=job-cancel]').exists()).toBe(false)
})
```

- [ ] **Step 2: Jalankan, pastikan gagal.**
- [ ] **Step 3: Implementasikan** dengan `StatusBadge`, bar progres, ETA `mm:ss`, tombol "Batalkan job" ber-`aria-label`.
- [ ] **Step 4: Tes lulus** — 4 passed.
- [ ] **Step 5: Commit** `feat(ui): JobProgress dengan ETA dan aksi berlabel`.

---

### Task 5: Tulis ulang `CctvView.vue`

**Files:** Modify `frontend/src/views/CctvView.vue`; Modify `frontend/e2e/cctv-visual.spec.ts`.

**Interfaces:**
- Consumes: `ArchiveTimeline`, `JobProgress`, `PageHeader`, `SectionCard`, `StatusBadge`, `EmptyState`, `DataTable`.
- Produces: `data-testid="cctv-ready"`, `cctv-monitor`, `cctv-timeline`, `cctv-summary`.

- [ ] **Step 1: Ganti kerangka tampilan** menjadi konsol dua kolom: `PageHeader` + status DVR/retensi; grid `minmax(0,3fr) minmax(320px,2fr)`; kartu kiri monitor berisi snapshot + zona + `ArchiveTimeline` + legenda + ringkasan; kartu kanan kontrol; `JobProgress`; riwayat `DataTable`. Hapus style lokal `.card/.btn*/.badge/.chip`.
- [ ] **Step 2: Perilaku** — default 15 menit terakhir; preset 5/15/30/60; `cekArsip` memanggil `/api/cctv/search` yang sama lalu timeline memakai `segments` + `plan.gaps`; `submitJob` tidak berubah; ringkasan "N segmen · X dtk · Y celah"; snapshot state idle/loading/ok/error + coba lagi; riwayat filter status; peringatan retensi 7 hari tanpa memblokir.
- [ ] **Step 3: Aksesibilitas** — `aria-label`/`title` pada tombol ikon; `snap-wrap` fokusabel; heading tidak melompat.
- [ ] **Step 4:** `cd frontend && npx vitest run` → semua lulus.
- [ ] **Step 5:** Screenshot "sesudah" + bandingkan dengan `stitch-A.png`.
- [ ] **Step 6: Commit** `feat(ui): konsol CCTV dengan timeline arsip dan panel job`.

---

### Task 6: Verifikasi visual dan regresi

- [ ] Screenshot 1440/768/390 + dark: default, hasil cari bercelah, job berjalan, job selesai bermomen, riwayat kosong.
- [ ] Tidak ada scroll horizontal di 390 px; fokus keyboard terlihat; kontras peringatan ≥ 4.5:1.
- [ ] `npm run lint` tanpa error baru.
- [ ] `npx vitest run` dan `python3 -m pytest tests/test_cctv_*.py -q` lulus.
- [ ] Commit perbaikan review.

---

### Task 7: Rilis v2.146.0

- [ ] Bump `modules/company_identity.py`, `modules/pdf_generator.py`, `frontend/src/stores/identity.js`, `frontend/public/sw.js` (`bpf-spa-20261214-v2.146.0`), `docs/internal/USER_LIST.md`, `guides/USER_GUIDE.md`, `CHANGELOG.md`.
- [ ] `python3 scripts/check_version_stamps.py` → semua OK.
- [ ] Commit, bundle `844e08d..main`, salin ke NAS, `git fetch` + `git merge --ff-only`.
- [ ] NAS: `docker tag bpf-workhub-web:latest bpf-workhub-web:pre-v2.146.0`, build, `up -d web`.
- [ ] Verifikasi `/api/health` (`running_version`, `stale:false`, `database:ok`), halaman `/cctv` 200, aset baru.
- [ ] Push GitHub dari NAS; catat rollback + hasil di `UI_REDESIGN.md`.

---

### Task 8: Gate batch berikutnya

- [ ] Tunjukkan hasil pilot, minta persetujuan, pecah Batch 1 menjadi rencana terpisah.
