# Codebase Refactor Fase 2 (Lint Baseline) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Pasang baseline lint Python (ruff) dan frontend (ESLint + Vue) yang menangkap error nyata, jalankan di CI, dan rapikan seluruh temuan baseline tanpa mengubah perilaku.

**Architecture:** Ruff dengan rules minimal `E9,F63,F7,F82` (syntax/undefined name) dikonfigurasi di `pyproject.toml` dan dijalankan di job Backend. ESLint flat config + `eslint-plugin-vue` dengan `no-undef`/`no-unused-vars` dikonfigurasi di `frontend/eslint.config.js` dan dijalankan di job Frontend. Baseline diukur lebih dulu (ruff: 0 temuan; ESLint: 51 temuan di 33 file), lalu seluruh temuan diperbaiki agar lint bisa berlaku repo-wide.

**Tech Stack:** Python 3.11 (CI) / 3.13 (lokal), ruff 0.17.6, Node 24, ESLint 9.39.5, eslint-plugin-vue 10.13.0, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-07-codebase-refactor-phased-design.md` (§8 Fase 2)

## Global Constraints

- Tidak mengubah skema DB, model role, matriks akses, rute, atau bookmark lama.
- Tidak mengubah perilaku UI; perbaikan lint hanya menghapus binding/import yang tidak dipakai atau memperbaiki konfigurasi global.
- Tidak menonaktifkan tes, tidak menambah `|| true`, tidak menurunkan cakupan.
- Tidak ada auto-format massal; ruff hanya `check`.
- Tidak deploy produksi; NAS tetap `v2.142.0` selama Fase 2.
- Tidak force-push / rewrite history.
- Versi dependency lint dipin: `ruff==0.17.6`, `eslint ^9.39.5`, `eslint-plugin-vue ^10.13.0`.
- Merge ke `main` hanya setelah CI hijau dan izin eksplisit pemilik repo.
- Rilis Fase 2 memakai `v2.143.0`; 7 titik stamp harus konsisten.

## Review Focus

- `<script setup>` Vue: binding yang hanya dipakai di template tidak boleh dihapus. Setiap penghapusan `no-unused-vars` di `.vue` wajib dicek ulang dengan `grep` dan tes komponen.
- Global test Node (`global`, `process`) harus dikenali lewat override config untuk `*.test.js`, bukan dihapus dari tes.
- Ruff tidak boleh memindai `node_modules`, `dist`, `uploads`, `data`, atau file non-Python; exclude eksplisit agar CI cepat dan deterministik.
- Perubahan `package.json`/`package-lock.json` harus konsisten dengan `npm ci` di CI.
- Angka dokumentasi (jumlah tes) tidak boleh menjadi klaim palsu; sebutkan cara menjalankan, bukan angka yang mudah basi.

---

### Task 1: Ruff baseline Python

**Files:**
- Create: `pyproject.toml`
- Create: `tests/test_lint_config.py`
- Test: `tests/test_lint_config.py`

**Interfaces:**
- Consumes: tidak ada.
- Produces: `pyproject.toml` dengan `[tool.ruff]`; nama tes `test_ruff_config_ada_dan_rule_minimal`.

- [ ] **Step 1: Tulis tes kontrak yang gagal**

```python
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_ruff_config_ada_dan_rule_minimal():
    config = (ROOT / 'pyproject.toml').read_text(encoding='utf-8')
    assert '[tool.ruff]' in config
    assert 'target-version = "py311"' in config
    for rule in ('E9', 'F63', 'F7', 'F82'):
        assert f'"{rule}"' in config
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_lint_config.py::test_ruff_config_ada_dan_rule_minimal -q`
Expected: FAIL karena `pyproject.toml` belum ada.

- [ ] **Step 3: Buat `pyproject.toml` minimal**

```toml
[tool.ruff]
target-version = "py311"
line-length = 100
extend-exclude = ["node_modules", "frontend", "uploads", "backups", "data"]

[tool.ruff.lint]
select = ["E9", "F63", "F7", "F82"]
```

- [ ] **Step 4: Jalankan ruff dan tes**

Run:
```bash
/tmp/opencode/ruffpkg/bin/ruff check --no-cache .
python3 -m pytest tests/test_lint_config.py -q
```
Expected: `All checks passed!` dan `1 passed`. Bila ruff menemukan temuan, perbaiki akar masalahnya (bukan menambah `# noqa`) sampai bersih.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml tests/test_lint_config.py
git commit -m "chore(lint): baseline ruff untuk error Python"
```

---

### Task 2: ESLint + Vue baseline frontend

**Files:**
- Create: `frontend/eslint.config.js`
- Modify: `frontend/package.json` (script `lint`, devDependencies)
- Modify: `frontend/package-lock.json` (hasil `npm install`)
- Modify: 33 file sumber/tes yang dilaporkan ESLint (hapus binding/import tak terpakai; `_opts` untuk parameter mock; global Node untuk test)
- Test: `tests/test_lint_config.py` (tambahan), `frontend/src/**/*.test.js` (regresi)

**Interfaces:**
- Consumes: Task 1 (file tes kontrak yang sama).
- Produces: `npm run lint` = `eslint src`; config dengan `no-undef` dan `no-unused-vars`; nama tes `test_eslint_config_dan_script`.

- [ ] **Step 1: Tambah tes kontrak yang gagal**

```python
def test_eslint_config_dan_script():
    config = (ROOT / 'frontend' / 'eslint.config.js').read_text(encoding='utf-8')
    assert 'eslint-plugin-vue' in config
    assert 'no-undef' in config
    assert 'no-unused-vars' in config
    package = (ROOT / 'frontend' / 'package.json').read_text(encoding='utf-8')
    assert '"lint": "eslint src"' in package
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_lint_config.py -q`
Expected: FAIL karena `frontend/eslint.config.js` belum ada.

- [ ] **Step 3: Install dependency dan buat config**

```bash
cd frontend
npm install --save-dev eslint@^9.39.5 eslint-plugin-vue@^10.13.0 globals@^16
```

`frontend/eslint.config.js`:

```javascript
import globals from 'globals'
import pluginVue from 'eslint-plugin-vue'

export default [
  ...pluginVue.configs['flat/base'],
  {
    files: ['**/*.{js,vue}'],
    languageOptions: {
      ecmaVersion: 'latest',
      sourceType: 'module',
      globals: { ...globals.browser },
    },
    rules: {
      'no-undef': 'error',
      'no-unused-vars': ['error', { argsIgnorePattern: '^_', varsIgnorePattern: '^_' }],
    },
  },
  {
    files: ['**/*.test.js', '**/*.spec.js'],
    languageOptions: { globals: { ...globals.browser, ...globals.node } },
  },
  {
    ignores: ['dist/**', 'node_modules/**'],
  },
]
```

Tambahkan script `"lint": "eslint src"` ke `frontend/package.json`.

- [ ] **Step 4: Perbaiki seluruh temuan baseline**

Run: `cd frontend && npm run lint`
Baseline yang harus habis (51 temuan):
- `global`/`process` di `*.test.js`: selesaikan dengan override `globals.node` (jangan hapus pemakaiannya).
- Parameter mock `opts`/`path`/`data` yang tidak dipakai: ganti nama menjadi `_opts`/`_path`/`_data`.
- Import/binding tak terpakai di `.vue`/`.js`: hapus setelah `grep` memastikan tidak dipakai di template (contoh: `roleLabel`, `channelLabel`, `scopeLabel`, `fmtRp`, `compressImage`, `copyNc`).
Expected akhir: `npm run lint` keluar dengan `0` masalah.

- [ ] **Step 5: Regresi frontend**

Run:
```bash
cd frontend && npm test
cd frontend && npm run build
```
Expected: seluruh 643 tes lulus dan build sukses.

- [ ] **Step 6: Jalankan tes kontrak**

Run: `python3 -m pytest tests/test_lint_config.py -q`
Expected: `2 passed`.

- [ ] **Step 7: Commit**

```bash
git add frontend/eslint.config.js frontend/package.json frontend/package-lock.json frontend/src tests/test_lint_config.py
git commit -m "chore(lint): baseline ESLint Vue tanpa sisa temuan"
```

---

### Task 3: Pasang lint di CI + dokumentasi

**Files:**
- Modify: `.github/workflows/ci.yml`
- Modify: `docs/DEVELOPER.md` (§9)
- Modify: `tests/test_ci_workflow.py`
- Test: `tests/test_ci_workflow.py`

**Interfaces:**
- Consumes: Task 1 (ruff config) dan Task 2 (`npm run lint`).
- Produces: langkah CI bernama `Lint (ruff)` dan `Lint (ESLint)`.

- [ ] **Step 1: Tambah tes kontrak CI yang gagal**

```python
def test_lint_terpasang_di_ci():
    assert 'Lint (ruff)' in CI
    assert 'ruff check' in CI
    assert 'Lint (ESLint)' in CI
    assert 'npm run lint' in CI
```

- [ ] **Step 2: Jalankan tes, pastikan gagal**

Run: `python3 -m pytest tests/test_ci_workflow.py::test_lint_terpasang_di_ci -q`
Expected: FAIL.

- [ ] **Step 3: Tambah langkah CI**

- Backend, setelah `Install dependencies`:
  ```yaml
  - name: Lint (ruff)
    run: python -m pip install ruff==0.17.6 && python -m ruff check .
  ```
- Frontend, setelah `Install dependencies`:
  ```yaml
  - name: Lint (ESLint)
    run: npm run lint
  ```

- [ ] **Step 4: Perbarui `docs/DEVELOPER.md` §9**

Tambahkan baris tabel:
```
| Lint | `python -m ruff check .` (backend) dan `cd frontend && npm run lint` |
```
Dan sebut bahwa CI menjalankan keduanya sebelum tes.

- [ ] **Step 5: Verifikasi**

Run:
```bash
python3 -m pytest tests/test_ci_workflow.py tests/test_lint_config.py -q
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml')); print('yaml_ok')"
```
Expected: semua tes lulus, `yaml_ok`.

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/ci.yml docs/DEVELOPER.md tests/test_ci_workflow.py
git commit -m "ci(lint): jalankan ruff dan ESLint sebelum tes"
```

---

### Task 4: Rilis `v2.143.0`

**Files:**
- Modify: `CHANGELOG.md`
- Modify (via script): 6 titik stamp
- Test: `tests/test_version_stamp_guard.py`, `tests/test_bump_version.py`

**Interfaces:**
- Consumes: Task 3.
- Produces: repo `v2.143.0`; `check_version_stamps.py` lulus.

- [ ] **Step 1: Sisipkan entri CHANGELOG**

Di atas `## v2.142.0`:

```markdown
## v2.143.0 — 8 Desember 2026 (Fase 2: lint baseline)

- **Python** — `ruff` dengan aturan `E9,F63,F7,F82` dijalankan di CI;
  baseline bersih tanpa `# noqa`.
- **Frontend** — ESLint flat config + `eslint-plugin-vue` dengan
  `no-undef`/`no-unused-vars`; 51 temuan baseline dirapikan tanpa
  mengubah perilaku.
- **CI** — lint berjalan sebelum tes pada job Frontend dan Backend.
```

- [ ] **Step 2: Bump dan verifikasi**

```bash
python3 scripts/bump_version.py v2.143.0 --date 20261208
python3 scripts/check_version_stamps.py
python3 -m pytest tests/test_version_stamp_guard.py tests/test_bump_version.py tests/test_ci_workflow.py tests/test_lint_config.py -q
```
Expected: bump menulis 6 titik, checker `✅`, semua tes lulus.

- [ ] **Step 3: Commit**

```bash
git add CHANGELOG.md modules/company_identity.py modules/pdf_generator.py frontend/src/stores/identity.js frontend/public/sw.js docs/internal/USER_LIST.md guides/USER_GUIDE.md
git commit -m "chore(release): v2.143.0 — lint baseline"
```

---

### Task 5: Push branch + PR, pantau CI

**Files:** tidak ada.

**Interfaces:**
- Consumes: Task 4.
- Produces: branch `feat/cctv-sby` di `github` = HEAD; PR draft; CI hijau.

- [ ] **Step 1: Push branch (non-force)**

Gunakan `GIT_ASKPASS` sementara; token tidak dicetak.

- [ ] **Step 2: Buka/refresh PR draft ke `main`**

Bila PR #23 sudah merged, buat PR baru untuk Fase 2 dengan judul
`Fase 2: lint baseline (v2.143.0)`.

- [ ] **Step 3: Pantau CI sampai seluruh job hijau**

Expected: Frontend (lint+build+unit+audit), Backend (lint+pytest+drift+stamp), E2E, Trivy `success`.

- [ ] **Step 4: Berhenti dan lapor**

Jangan merge. Sertakan SHA, URL run, dan ringkasan.

---

### Task 6: Merge fast-forward (SETELAH IZIN)

**Files:** tidak ada.

- [ ] **Step 1: Verifikasi fast-forward**

```bash
git fetch github
git merge-base --is-ancestor github/main HEAD && echo FF_OK
```

- [ ] **Step 2: Push `HEAD:main`, verifikasi SHA dan CI `main`**

- [ ] **Step 3: Laporan akhir** — versi `v2.143.0`, CI `main` hijau, NAS tetap `v2.142.0`, tidak ada deploy.
