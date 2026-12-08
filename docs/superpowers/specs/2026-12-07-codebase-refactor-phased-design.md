# Desain: Perapian Codebase & CI Bertahap (BPF WorkHub)

Tanggal: 2026-12-07
Status: menunggu persetujuan
Pendekatan terpilih: **C — bertahap** (CI-first, lalu lint baseline, lalu pecah monolith)

## 1. Intent dan alasan

Codebase BPF WorkHub tumbuh cepat dan sehat secara fungsional, tetapi ada tiga
gesekan yang memperlambat pengembangan:

1. **CI GitHub merah 6 dari 6 run terakhir**, semuanya gagal di langkah
   `Seed master DB from init.sql` (`ERROR 2026: SSL is required`). Frontend,
   E2E, dan Trivy lulus.
2. **CI tidak memvalidasi kode yang benar-benar dipakai.** GitHub `main` masih
   di `v2.135.13` (`23745e866b`), sedangkan branch kerja lokal
   `feat/cctv-sby` sudah `v2.141.0` (`a6f897a`) — 61 commit lebih maju.
3. **Toil rilis tinggi**: 7 titik stamp versi di-update manual; tiga file stamp
   paling sering berubah (55/54/53 kali dari 150 commit terakhir).

Tujuan akhirnya bukan "refactor demi refactor", melainkan **membuat pekerjaan
berikutnya lebih cepat, aman, dan terbukti**. Karena itu urutannya: pasang
jaring pengaman (CI hijau + sinkron), baru rapikan.

## 2. Goals

- CI GitHub hijau pada branch kerja dan pada `main`.
- CI menjalankan pipeline pada kode yang benar-benar dipakai (bukan `main`
  tertinggal 61 commit).
- Bump versi 7 titik menjadi satu perintah, bukan edit manual.
- Baseline lint ringan yang menangkap error umum (nama tidak terdefinisi,
  import mati) tanpa membanjiri repo dengan ratusan peringatan.
- Satu monolith dipecah per rilis, dimulai setelah CI stabil.
- Dokumentasi developer akurat (versi, jumlah tes, alur rilis, remote GitHub).

## 3. Non-goals

- Tidak mengubah skema DB, model role, atau matriks akses.
- Tidak menyentuh UI Surabaya yang sudah selesai.
- Tidak menghapus atribusi `Codebuff`/`freebuff` (butuh rewrite history;
  keputusan terpisah, dan saat ini `freebuff` tidak ada di daftar kontributor
  GitHub).
- Tidak menambah layanan berbayar atau CI pihak ketiga.
- Tidak memecah `routes_first_work.py` / `pdf_generator.py` /
  `SettingsView.vue` di Fase 1.
- Tidak mengerjakan/menutup 10 PR Dependabot di Fase 1. PR tersebut
  di-defer; setelah CI hijau, masing-masing dievaluasi terpisah (semuanya
  upgrade mayor: vue-router 4→5, numpy 1→2, redis 5→8, lxml 4→6, dll.).
- Tidak melakukan deploy produksi di Fase 1. NAS tetap di `v2.141.0`; deploy
  hanya dengan persetujuan eksplisit pada permintaan terpisah.

## 4. Anti-goals (gagal walau teknis jalan)

- CI hijau dengan cara menonaktifkan tes, menambah `|| true`, atau menurunkan
  cakupan.
- Sinkronisasi GitHub dengan force-push atau rewrite history.
- Refactor besar yang mengubah perilaku produksi tanpa tes.
- Menambah dependensi lint yang berat dan tidak dirawat.
- Memperlambat CI secara signifikan (target tetap di bawah ~15 menit/run).

## 5. Kondisi saat ini (bukti)

| Area | Fakta |
|---|---|
| Workflow | `.github/workflows/ci.yml`, 4 job: frontend, backend, e2e, image-scan |
| Trigger | `push` hanya `main`, plus `pull_request` |
| Kegagalan | 6/6 run terakhir merah di `Backend (pytest)` → `Seed master DB from init.sql` |
| Penyebab | Klien `mariadb` di runner memaksa TLS; server service tidak menyediakan SSL → `ERROR 2026` |
| GitHub `main` | `23745e866b` — `v2.135.13`, leluhur langsung dari HEAD lokal |
| HEAD lokal | `feat/cctv-sby` @ `a6f897a` — `v2.141.0`, 61 commit di depan GitHub |
| Remote lokal | `origin` = `/root/w7/bpf-all.bundle` (backup, bukan GitHub) |
| Token GitHub | Tersedia via `~/.config/gh/hosts.yml`; repo API melaporkan `push: true`, `admin: true` |
| Stamp | 7 titik, checker `scripts/check_version_stamps.py`; DB 2 titik via `--with-db` |
| Helper yang sudah ada | `scripts/sync_version_stamp.py`, `scripts/sync_branch_stamp.py` (sinkron DB, bukan bump file) |
| Lint | Tidak ada konfigurasi Python/JS/Vue |
| Struktur | 102 modul backend, 43 view; 3 file terbesar 147 KB / 137 KB / 82 KB; 162 file tes backend |
| PR dependabot | 10 terbuka, kemungkinan tertahan CI merah |

## 6. Pendekatan yang dipertimbangkan

### A. CI-first

Benahi CI, tambah trigger branch kerja, sinkronkan GitHub, buat bump script.
Cepat (hitungan jam), risiko rendah, langsung membuka jalan. Struktur besar
belum tersentuh.

### B. Monolith-first

Pecah file/komponen raksasa sekarang. Dampak jangka panjang besar, tetapi
berisiko karena jaring pengaman CI belum hijau dan GitHub belum memvalidasi
kode terbaru.

### C. Bertahap (dipilih)

- **Fase 1** — CI hijau, trigger branch kerja, sinkron GitHub, bump versi
  otomatis, dokumentasi akurat.
- **Fase 2** — baseline lint (Python + Vue) dengan aturan minimal.
- **Fase 3** — pecah satu monolith per rilis, mulai dari yang paling sering
  berubah dan paling teruji.

Dipilih karena tanpa CI hijau, refactor besar tidak punya pembanding regresi;
dan karena churn tertinggi ada di area rilis/rekrutmen/FirstWork, bukan di
file terbesar, sehingga memecah file raksasa lebih dulu tidak otomatis
mempercepat pengembangan.

## 7. Fase 1 — desain rinci

### 7.1 Perbaikan seed DB di CI

Ubah langkah seed di `.github/workflows/ci.yml` agar tidak memaksa TLS dan
memakai kredensial root service (paling pasti punya privilege
`CREATE DATABASE`/DDL):

```yaml
- name: Seed master DB from init.sql
  run: >-
    mariadb --skip-ssl --protocol=TCP
    -h 127.0.0.1 -u root -pci_root_pass_x9
    bpf_asset_system < init.sql
```

Catatan:
- Kredensial ini sudah literal di file CI (health-check service) dan bersifat
  throwaway per-run; bukan rahasia produksi.
- `--skip-ssl` adalah opsi klien MariaDB. Bila runner memakai klien yang
  menolak opsi itu, fallback-nya `--ssl-mode=DISABLED` (didokumentasikan di
  komentar YAML agar perbaikan berikutnya cepat).
- Jika setelah seed lolos ternyata `pytest` penuh masih merah, itu menjadi
  bagian Fase 1: kegagalan berikutnya diperbaiki satu per satu sampai pipeline
  hijau. Tidak ada tes yang dilewati.

### 7.2 Trigger dan higiene workflow

- Tambah `permissions: contents: read` di level workflow (least privilege).
- Tambah `concurrency` per ref dengan `cancel-in-progress: true` agar push
  berturut-turut tidak menumpuk.
- Tambah `timeout-minutes` per job: frontend 15, backend 30, e2e 30,
  image-scan 30.
- Tambah cache pip pada `actions/setup-python` (`cache: pip`,
  `cache-dependency-path: requirements.txt`).
- Trigger:
  ```yaml
  on:
    push:
      branches: [main, 'feat/**']
    pull_request:
    workflow_dispatch:
  ```
  Tujuannya agar branch kerja (`feat/cctv-sby`) divalidasi tanpa harus menunggu
  PR dibuat. Duplikasi run push+PR untuk commit yang sama diterima; dibatasi
  oleh `concurrency`.
- Tidak mengubah versi action yang sudah dipakai (`actions/*@v7`,
  `aquasec/trivy:0.74.0`) pada fase ini; pinning SHA adalah opsi Fase 2.

### 7.3 Sinkronisasi GitHub

- Tambah remote baru bernama `github` (jangan mengganti `origin`, karena
  `origin` adalah bundle backup):
  ```bash
  git remote add github https://github.com/bestprofitsurabaya/bpf-workhub.git
  ```
- Push `feat/cctv-sby` ke `github` sebagai branch, lalu buka PR ke `main`.
  Karena GitHub `main` adalah leluhur HEAD lokal, PR berupa fast-forward bersih
  — tanpa force-push, tanpa rewrite.
- **Titik berhenti:** agent berhenti setelah branch ter-push dan PR terbuka
  (draft). Push branch dan pembukaan PR adalah bagian dari pekerjaan; merge ke
  `main` hanya dilakukan setelah (a) CI PR hijau dan (b) persetujuan eksplisit
  dari pemilik repo. Agent tidak pernah merge sendiri tanpa izin itu.
- **Cara merge:** karena GitHub tidak punya branch protection dan tujuannya
  `github/main` menunjuk commit yang sama dengan branch kerja, merge dilakukan
  dengan fast-forward langsung setelah persetujuan:
  ```bash
  git fetch github
  git merge-base --is-ancestor github/main HEAD   # wajib true
  git push github HEAD:main                      # fast-forward; gagal bila divergen
  ```
  Tombol merge GitHub (merge commit/squash/rebase) sengaja **tidak** dipakai
  karena menghasilkan SHA baru. Setelah FF push, GitHub otomatis menandai PR
  sebagai merged. Bila `github/main` sempat bergerak sehingga bukan lagi
  leluhur, proses berhenti dan dilaporkan — tidak ada force-push.
- Autentikasi push memakai token dari `~/.config/gh/hosts.yml` melalui
  `GIT_ASKPASS` sementara; token tidak dicetak, tidak ditulis ke repo, dan
  helper dihapus setelah selesai.
- `scripts/release.sh` saat ini mengasumsikan `origin` = GitHub. Ini tidak
  diubah di Fase 1, tetapi dicatat sebagai jebakan; dokumentasi akan menyebut
  remote `github` secara eksplisit.

### 7.4 Bump versi satu perintah

Tambah `scripts/bump_version.py` (stdlib murni, tanpa import aplikasi):

```bash
python3 scripts/bump_version.py v2.142.0            # tulis 6 titik mekanis
python3 scripts/bump_version.py v2.142.0 --dry-run  # tampilkan rencana
python3 scripts/bump_version.py --check             # verifikasi 7 titik
```

Perilaku:
- Titik yang ditulis otomatis: `company_identity.py`,
  `pdf_generator.py`, `frontend/src/stores/identity.js`,
  `frontend/public/sw.js` (tanggal `YYYYMMDD` + versi), `USER_LIST.md`,
  `USER_GUIDE.md`.
- `CHANGELOG.md` **tidak** ditulis otomatis (isi rilis butuh manusia).
  Script menuntut heading `## vX.Y.Z` sudah ada; bila belum, script berhenti
  sebelum menulis apa pun dan memberi instruksi.
- Menulis semua perubahan setelah validasi lolos (hindari file setengah
  ter-update), lalu menjalankan `check_all()` dan melaporkan hasil.
- Idempoten: menjalankan dua kali dengan versi sama tidak mengubah apa pun.
- Tes baru `tests/test_bump_version.py` memakai `tmp_path` (pola
  `test_version_stamp_guard.py`): versi valid, CHANGELOG hilang, file hilang,
  format `sw.js` salah, idempotensi.

### 7.5 Dokumentasi

- `docs/DEVELOPER.md` bagian 6–7: ganti instruksi bump manual dengan
  `bump_version.py`, sebut remote `github`, trigger CI baru, dan cara membaca
  kegagalan seed.
- Perbarui angka yang sudah usang (versi contoh, jumlah tes) agar onboarding
  tidak melenceng.
- `CHANGELOG.md`: satu entri untuk Fase 1 (bukan rilis fitur; sebutkan
  perbaikan CI + tooling).
- **Versi Fase 1 = `v2.142.0`.** Repo tidak memakai heading `Unreleased`;
  `check_version_stamps.py` memakai heading `## vX.Y.Z` teratas sebagai
  referensi. Menambah entri tanpa bump akan membuat CI merah. Jadi Fase 1
  dirilis sebagai `v2.142.0` dan sekaligus menjadi uji nyata
  `bump_version.py`: tulis entri CHANGELOG lebih dulu, lalu jalankan
  `python3 scripts/bump_version.py v2.142.0`, lalu checker.
  Deploy produksi tetap terpisah; NAS boleh tertinggal di `v2.141.0` sampai
  ada permintaan deploy eksplisit.

### 7.6 Verifikasi Fase 1

Lokal:
```bash
python3 -m pytest tests/test_bump_version.py tests/test_version_stamp_guard.py -q
python3 scripts/check_version_stamps.py
python3 scripts/bump_version.py --check
cd frontend && npm test        # tidak berubah, sebagai regresi
```
CI:
1. Push branch ke `github`, buka PR.
2. Pastikan job `Backend (pytest)` melewati seed dan seluruh pytest.
3. Pastikan frontend, e2e, image-scan tetap hijau.
4. Merge PR; pastikan run CI di `main` hijau.

Kriteria selesai Fase 1:
- Run CI terbaru pada branch kerja berstatus success.
- Setelah persetujuan, `github/main` di-fast-forward ke commit Fase 1 dan run
  CI di `main` success.
- `git rev-parse github/main` = commit Fase 1 (bukan versi yang di-deploy ke
  NAS; deploy produksi terpisah).
- Bump versi dapat dilakukan dengan satu perintah dan checker tetap lulus,
  dibuktikan oleh rilis `v2.142.0`.

### 7.7 Risiko dan mitigasi

| Risiko | Mitigasi |
|---|---|
| Setelah SSL diperbaiki, pytest penuh masih merah karena sebab lain | Perbaiki berurutan; jangan menonaktifkan tes; catat temuan di CHANGELOG/plan |
| `--skip-ssl` tidak dikenal klien runner | Fallback `--ssl-mode=DISABLED`; komentar di YAML |
| Push ke GitHub ditolak/credential bocor | Cek permission dulu; askpass sementara; jangan echo token |
| PR 61 commit terlalu besar untuk direview | Itu kondisi nyata; review fokus pada diff Fase 1, merge sebagai fast-forward |
| `main` GitHub berubah saat proses | Fetch dulu, pastikan fast-forward; bila divergen, berhenti dan lapor |
| Bump script merusak stamp | Tes tmp_path + `--dry-run` + jalankan checker setelah tulis |

## 8. Fase 2 — garis besar (belum dirinci)

- Python: `ruff` dengan aturan minimal yang menangkap error nyata
  (`E9,F63,F7,F82` — syntax/undefined name), dijalankan di CI, tanpa
  auto-format massal.
- Frontend: ESLint flat config + `eslint-plugin-vue`, aturan awal
  `no-undef`/`no-unused-vars` pada file yang disentuh, bukan seluruh repo
  sekaligus.
- Tambah `npm run lint` dan `python -m ruff check` ke CI setelah baseline
  bersih.
- Opsi: pin action pihak ketiga by SHA, `dependency-review` pada PR.

## 9. Fase 3 — garis besar (belum dirinci)

- Pecah satu monolith per rilis, mulai dari yang paling sering berubah dan
  sudah punya tes (mis. `frontend/src/views/SettingsView.vue`, lalu
  `modules/routes_first_work.py`).
- Aturan: ekstraksi tanpa mengubah perilaku; tes lama wajib lulus; tidak
  mencampur fitur baru dalam commit refactor.
- Ukuran keberhasilan: file < ~40 KB atau < ~800 baris, dengan tes yang
  menyertainya.

## 10. Keputusan yang sudah diambil

- Pendekatan **C bertahap** (disetujui 2026-12-07).
- Fase 1 fokus CI hijau + sinkron GitHub + bump otomatis + docs.
- `CHANGELOG.md` tetap ditulis manusia; script hanya memverifikasi.
- Remote `origin` tidak diubah; GitHub memakai remote `github`.
- Tidak ada rewrite history / force-push.
- Fase 1 dirilis sebagai `v2.142.0` (repo tidak memakai `Unreleased`).
- Merge ke `main` memakai fast-forward push langsung, bukan tombol merge
  GitHub, agar SHA tetap sama.
- Agent berhenti setelah PR terbuka; merge menunggu persetujuan eksplisit
  (dikonfirmasi pemilik repo 2026-12-07: push branch + buka PR, merge tunggu
  izin).
- Deploy produksi dan 10 PR Dependabot tidak termasuk Fase 1.
- Lint dan pemecahan monolith ditunda ke fase berikutnya.

## 11. Yang diserahkan ke builder

- Nama dan struktur internal `scripts/bump_version.py`.
- Penulisan tes `tests/test_bump_version.py`.
- Apakah kegagalan pytest lanjutan diperbaiki dalam satu PR Fase 1 atau
  PR terpisah per akar masalah.
- Penyesuaian wording dokumentasi.
- Detail fallback SSL di YAML.
