# Codebase Refactor Phase 1 (CI Hijau & Tooling Rilis) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Membuat CI GitHub hijau pada branch kerja, menyinkronkan `main` GitHub dengan kode yang dipakai, dan mengganti bump versi 7 titik manual dengan satu perintah.

**Architecture:** Tiga lapis perubahan. (1) Script `scripts/bump_version.py` yang menulis 6 titik stamp mekanis dan memverifikasi CHANGELOG, diuji dengan `tmp_path`. (2) Perbaikan kontrak `.github/workflows/ci.yml` (seed `--skip-ssl`, trigger `feat/**`, permission read-only, concurrency, timeout, cache pip), dijaga tes teks. (3) Rilis `v2.142.0`, dokumentasi, lalu push branch + PR (merge menunggu izin).

**Tech Stack:** Python 3.11+ (stdlib), pytest, GitHub Actions, MariaDB 10.11 service, Vue 3/Vitest (regresi), GitHub REST API.

**Spec:** `docs/superpowers/specs/2026-12-07-codebase-refactor-phased-design.md`

## Global Constraints

- Fase 1 dirilis sebagai **`v2.142.0`**; semua 7 titik stamp harus konsisten.
- Jangan mengubah skema DB, model role, atau matriks akses.
- Jangan menyentuh UI Surabaya yang sudah selesai; rute/bookmark lama tetap jalan.
- Jangan rewrite history, jangan force-push, jangan hapus branch.
- Jangan deploy produksi; NAS tetap `v2.141.0`.
- Jangan mencetak/menulis token atau kredensial ke repo/log.
- TDD wajib untuk `bump_version.py` dan kontrak CI; jalankan verifikasi lokal sebelum push.
- Merge ke `main` hanya setelah persetujuan eksplisit; agent berhenti setelah PR terbuka.
- `CHANGELOG.md` ditulis manusia; script hanya memverifikasi heading `## vX.Y.Z` teratas.

## Review Focus

- Bump dijalankan saat entri CHANGELOG `v2.142.0` belum ada → harus berhenti tanpa menulis file apa pun.
- Satu titik stamp hilang/formatnya rusak → harus berhenti tanpa menulis sebagian.
- Versi tidak valid (`2.142.0`, `v2.142`, `v2.142.0-rc1`) → ditolak sebelum menyentuh file.
- Bump dijalankan dua kali dengan versi sama → tidak ada perubahan, exit 0.
- `github/main` sudah bergerak (bukan leluhur HEAD) → push FF harus gagal dan proses berhenti, bukan force.
- Token GitHub hilang/kedaluwarsa → pesan jelas, token tidak tercetak; PR yang sudah ada tidak diduplikasi.

---

### Task 1: `scripts/bump_version.py` + tes

**Files:**
- Create: `scripts/bump_version.py`
- Test: `tests/test_bump_version.py`

**Interfaces:**
- Consumes: `modules.version_stamp.check_all(root)` (sudah ada) untuk verifikasi akhir.
- Produces:
  - `class BumpError(Exception)`
  - `validate_version(version: str) -> None` — raise `BumpError` bila bukan `^v\d+\.\d+\.\d+$`.
  - `bump(root: Path, version: str, date: str, dry_run: bool = False) -> list[str]` — mengembalikan path relatif yang berubah; tidak menulis bila `dry_run`.
  - `main(argv: list[str] | None = None) -> int` — CLI.

- [ ] **Step 1: Tulis tes yang gagal**

Buat `tests/test_bump_version.py`:

```python
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from scripts.bump_version import BumpError, bump, validate_version  # noqa: E402
from modules.version_stamp import check_all  # noqa: E402

FIXTURES = {
    'modules/company_identity.py':
        "IDENTITY_DEFAULTS = {\n    'system_version': 'v2.141.0',\n}\n",
    'modules/pdf_generator.py':
        "SYSTEM_VERSION = 'BPF WorkHub v2.141.0'\n",
    'frontend/src/stores/identity.js':
        "export const identity = {\n  system_version: 'v2.141.0',\n}\n",
    'frontend/public/sw.js':
        "const CACHE = 'bpf-spa-20261207-v2.141.0';\n",
    'CHANGELOG.md':
        "# Changelog\n\n## v2.142.0 — 7 Desember 2026\n\n- isi\n\n"
        "## v2.141.0 — 7 Desember 2026\n",
    'docs/internal/USER_LIST.md':
        "# Daftar User v2.141.0\n",
    'guides/USER_GUIDE.md':
        "# Panduan v2.141.0\n",
}


def _tree(root: Path, changelog: str | None = None, sw: str | None = None) -> None:
    for rel, content in FIXTURES.items():
        if rel == 'CHANGELOG.md' and changelog is not None:
            content = changelog
        if rel == 'frontend/public/sw.js' and sw is not None:
            content = sw
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')


@pytest.mark.parametrize('bad', ['2.142.0', 'v2.142', 'v2.142.0-rc1', ''])
def test_validate_version_rejects_bad_format(bad):
    with pytest.raises(BumpError):
        validate_version(bad)


def test_bump_updates_six_points_and_passes_checker(tmp_path):
    _tree(tmp_path)
    changed = bump(tmp_path, 'v2.142.0', '20261208')
    assert set(changed) == {
        'modules/company_identity.py',
        'modules/pdf_generator.py',
        'frontend/src/stores/identity.js',
        'frontend/public/sw.js',
        'docs/internal/USER_LIST.md',
        'guides/USER_GUIDE.md',
    }
    assert 'v2.142.0' in (tmp_path / 'modules/company_identity.py').read_text()
    assert "'bpf-spa-20261208-v2.142.0'" in (tmp_path / 'frontend/public/sw.js').read_text()
    report = check_all(str(tmp_path))
    assert report['all_ok'], report


def test_bump_requires_changelog_entry_first_and_writes_nothing(tmp_path):
    _tree(tmp_path, changelog="# Changelog\n\n## v2.141.0 — 7 Desember 2026\n")
    before = (tmp_path / 'modules/company_identity.py').read_text()
    with pytest.raises(BumpError):
        bump(tmp_path, 'v2.142.0', '20261208')
    assert (tmp_path / 'modules/company_identity.py').read_text() == before


def test_bump_dry_run_writes_nothing(tmp_path):
    _tree(tmp_path)
    before = {p: (tmp_path / p).read_text() for p in FIXTURES}
    changed = bump(tmp_path, 'v2.142.0', '20261208', dry_run=True)
    assert changed
    assert {p: (tmp_path / p).read_text() for p in FIXTURES} == before


def test_bump_is_idempotent(tmp_path):
    _tree(tmp_path)
    bump(tmp_path, 'v2.142.0', '20261208')
    assert bump(tmp_path, 'v2.142.0', '20261208') == []


def test_bump_aborts_when_a_point_is_unparseable(tmp_path):
    _tree(tmp_path, sw="const CACHE = 'bukan-format-yang-benar';\n")
    before = (tmp_path / 'modules/company_identity.py').read_text()
    with pytest.raises(BumpError):
        bump(tmp_path, 'v2.142.0', '20261208')
    assert (tmp_path / 'modules/company_identity.py').read_text() == before
```

- [ ] **Step 2: Jalankan tes untuk memastikan gagal**

Run: `python3 -m pytest tests/test_bump_version.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'scripts.bump_version'`.

- [ ] **Step 3: Implementasikan `scripts/bump_version.py`**

Struktur yang diwajibkan:

```python
#!/usr/bin/env python3
"""Bump 6 titik stamp mekanis + verifikasi CHANGELOG (v2.142.0)."""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from modules.version_stamp import check_all  # noqa: E402

VERSION_RE = re.compile(r'^v\d+\.\d+\.\d+$')


class BumpError(Exception):
    pass


def validate_version(version: str) -> None:
    if not VERSION_RE.match(version or ''):
        raise BumpError(f'versi tidak valid: {version!r} (contoh: v2.142.0)')


# (path relatif, fungsi writer(text, version, date) -> text)
# Writer wajib mengganti TEPAT satu kemunculan dan raise BumpError bila
# pola tidak ditemukan, agar tidak ada penulisan sebagian.
```

Writer yang harus ada (nama bebas, perilaku dikunci tes):
- `company_identity.py`: `('system_version':\s*')(v\d+\.\d+\.\d+)(')`.
- `pdf_generator.py`: `(SYSTEM_VERSION\s*=\s*'BPF WorkHub )(v\d+\.\d+\.\d+)(')`.
- `identity.js`: `(\bsystem_version:\s*')(v\d+\.\d+\.\d+)(')`.
- `sw.js`: `(const CACHE\s*=\s*'bpf-spa-)(\d{8})(-)(v\d+\.\d+\.\d+)(')`; tanggal diganti `date`.
- `USER_LIST.md` dan `USER_GUIDE.md`: ganti kemunculan **pertama**
  `v\d+\.\d+\.\d+` saja.

Alur `bump`:
1. `validate_version`; validasi `date` dengan `datetime.strptime(date, '%Y%m%d')`.
2. Baca semua file; bila ada yang hilang → `BumpError`.
3. Pastikan heading versi pertama CHANGELOG (`re.search(r'^##\s+(v\d+\.\d+\.\d+)', t, re.M)`) sama dengan `version`; bila tidak → `BumpError` sebelum menulis.
4. Hitung semua teks baru. Bila semua sama → return `[]` (idempoten).
5. Bila `dry_run` → return daftar path yang akan berubah tanpa menulis.
6. Tulis semua file, lalu `report = check_all(root)`; bila `not report['all_ok']` → `BumpError` dengan detail titik yang beda.
7. Return daftar path yang berubah.

CLI:
- `python3 scripts/bump_version.py v2.142.0 [--date YYYYMMDD] [--dry-run]`
- `python3 scripts/bump_version.py --check` → jalankan `check_all`, print semua titik, exit 0/1.
- `--dry-run` mencetak `path: lama -> baru` per titik.
- Error ditangkap di `main`, dicetak ke stderr, exit 1 (tanpa traceback).

- [ ] **Step 4: Jalankan tes sampai lulus**

Run: `python3 -m pytest tests/test_bump_version.py -q`
Expected: PASS (7 fungsi, 10 kasus termasuk parametrize).

- [ ] **Step 5: Commit**

```bash
git add scripts/bump_version.py tests/test_bump_version.py
git commit -m "feat(release): bump 7 titik stamp dengan satu perintah"
```

---

### Task 2: Kontrak workflow CI + perbaikan seed

**Files:**
- Create: `tests/test_ci_workflow.py`
- Modify: `.github/workflows/ci.yml`

**Interfaces:**
- Consumes: tidak ada.
- Produces: kontrak teks yang dijaga tes — seed memakai `--skip-ssl` + root, trigger `feat/**`, `permissions: contents: read`, `concurrency`, 4 `timeout-minutes`, cache pip.

- [ ] **Step 1: Tulis tes kontrak yang gagal**

Buat `tests/test_ci_workflow.py`:

```python
from pathlib import Path

CI = Path('.github/workflows/ci.yml').read_text(encoding='utf-8')


def test_seed_memakai_skip_ssl_dan_root():
    seed = CI.split('Seed master DB from init.sql', 1)[1]
    assert '--skip-ssl' in seed
    assert '-u root -pci_root_pass_x9' in seed


def test_ci_berjalan_di_branch_feat():
    assert "'feat/**'" in CI


def test_permission_read_only():
    assert 'permissions:' in CI
    assert 'contents: read' in CI


def test_ada_concurrency_dan_timeout():
    assert 'concurrency:' in CI
    assert CI.count('timeout-minutes:') == 4


def test_pip_cache_aktif():
    assert 'cache: pip' in CI
    assert 'cache-dependency-path: requirements.txt' in CI
```

- [ ] **Step 2: Jalankan tes untuk memastikan gagal**

Run: `python3 -m pytest tests/test_ci_workflow.py -q`
Expected: FAIL pada kelima tes (seed belum `--skip-ssl`, trigger belum `feat/**`, dll.).

- [ ] **Step 3: Ubah `.github/workflows/ci.yml`**

Tambahkan sebelum `on:`:

```yaml
permissions:
  contents: read

concurrency:
  group: ci-${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

Ganti blok trigger menjadi:

```yaml
on:
  push:
    branches: [main, 'feat/**']
  pull_request:
  workflow_dispatch:
```

Tambahkan `timeout-minutes` tepat setelah `runs-on` tiap job:
`frontend: 15`, `backend: 30`, `e2e: 30`, `image-scan: 30`.

Tambahkan cache pip pada kedua `actions/setup-python@v7`:

```yaml
        with:
          python-version: '3.11'
          cache: pip
          cache-dependency-path: requirements.txt
```

Ganti langkah seed menjadi:

```yaml
      - name: Seed master DB from init.sql
        # Klien mariadb di runner dapat memaksa TLS; service CI tidak
        # menyediakan SSL → ERROR 2026. Fallback bila --skip-ssl ditolak:
        # ganti dengan --ssl-mode=DISABLED.
        run: |
          mariadb --skip-ssl --protocol=TCP \
            -h 127.0.0.1 -u root -pci_root_pass_x9 \
            bpf_asset_system < init.sql
```

Jangan mengubah job, image, env, atau langkah lain.

- [ ] **Step 4: Jalankan tes dan validasi YAML**

Run: `python3 -m pytest tests/test_ci_workflow.py -q`
Expected: PASS (5 tes).

Run: `python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))"`
Expected: exit 0 tanpa error.

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/ci.yml tests/test_ci_workflow.py
git commit -m "fix(ci): seed DB tanpa paksa TLS + higiene workflow"
```

---

### Task 3: Rilis `v2.142.0`

**Files:**
- Modify: `CHANGELOG.md`
- Modify (via script): `modules/company_identity.py`, `modules/pdf_generator.py`, `frontend/src/stores/identity.js`, `frontend/public/sw.js`, `docs/internal/USER_LIST.md`, `guides/USER_GUIDE.md`

**Interfaces:**
- Consumes: `scripts/bump_version.py` dari Task 1.
- Produces: repo pada `v2.142.0`; `check_version_stamps.py` lulus.

- [ ] **Step 1: Tambahkan entri CHANGELOG lebih dulu**

Sisipkan tepat di atas `## v2.141.0`:

```markdown
## v2.142.0 — 7 Desember 2026 (Fase 1: CI hijau & tooling rilis)

- **CI** — seed DB memakai `--skip-ssl` dan user root service; workflow
  berjalan pada branch `feat/**`, dengan permission read-only, concurrency,
  timeout per job, dan cache pip.
- **Rilis** — `scripts/bump_version.py` menyinkronkan 6 titik stamp mekanis
  dengan satu perintah; isi CHANGELOG tetap ditulis manusia lalu diverifikasi.
- **Sinkron GitHub** — branch kerja dikirim ke GitHub dan PR dibuka; `main`
  disamakan lewat fast-forward tanpa rewrite history.
- **Tes**: tes bump versi dan kontrak workflow CI.
```

- [ ] **Step 2: Jalankan bump**

Run: `python3 scripts/bump_version.py v2.142.0 --date 20261207`
Expected: enam path berubah, exit 0.

- [ ] **Step 3: Verifikasi stamp dan tes terkait**

Run: `python3 scripts/check_version_stamps.py`
Expected: `✅ Semua titik stamp konsisten.`

Run: `python3 -m pytest tests/test_version_stamp_guard.py tests/test_bump_version.py tests/test_ci_workflow.py -q`
Expected: PASS.

- [ ] **Step 4: Regresi frontend (stamp menyentuh store & service worker)**

Run: `cd frontend && npm test`
Expected: seluruh suite lulus.

- [ ] **Step 5: Commit**

```bash
git add CHANGELOG.md modules/company_identity.py modules/pdf_generator.py \
  frontend/src/stores/identity.js frontend/public/sw.js \
  docs/internal/USER_LIST.md guides/USER_GUIDE.md
git commit -m "chore(release): v2.142.0 — CI hijau & bump versi otomatis"
```

---

### Task 4: Dokumentasi developer

**Files:**
- Modify: `docs/DEVELOPER.md`

**Interfaces:**
- Consumes: perilaku `bump_version.py` (Task 1), trigger/seed CI (Task 2), versi `v2.142.0` (Task 3).
- Produces: dokumentasi yang tidak lagi menyuruh edit 7 titik manual.

- [ ] **Step 1: Perbarui header dan angka usang**

- Baris 5: `Tanggal disusun ulang: 3 November 2026 (era v2.77.0).` → `Tanggal disusun ulang: 7 Desember 2026 (era v2.142.0).`
- Baris 104: `| tests/ | 75 file pytest (1022 test) ... |` → sebut `162 file pytest` dan hapus angka `1022 test`.
- Baris 217: `| Backend (75 file, 1022 test) | ... |` → `| Backend (162 file pytest) | ... |`.
- Baris 233: `Terakhir diverifikasi 3 Nov 2026 melawan server live · era v2.77.0.` → `Terakhir diverifikasi 7 Des 2026 · era v2.142.0.`

- [ ] **Step 2: Ganti instruksi bump manual di bagian 6**

Pertahankan daftar 7 titik sebagai referensi, lalu tambahkan sebelum daftar:

```markdown
Bump satu perintah (setelah entri CHANGELOG `## vX.Y.Z` ditulis):

```bash
python3 scripts/bump_version.py v2.142.0 --date YYYYMMDD
python3 scripts/check_version_stamps.py
```

`CHANGELOG.md` sengaja tidak ditulis otomatis — isi rilis butuh manusia.
Script berhenti tanpa menulis apa pun bila entri CHANGELOG belum ada.
```

Hapus kalimat yang menyuruh mengganti ketujuh file manual.

- [ ] **Step 3: Perbarui bagian 7 (deploy) dan 9 (uji & CI)**

Tambahkan di bagian 7:

```markdown
Remote GitHub bernama `github` (bukan `origin`; `origin` adalah bundle backup).
Push branch kerja dan buka PR ke `main`. Merge memakai fast-forward push
setelah CI hijau dan persetujuan eksplisit — tanpa force-push.
```

Tambahkan di bagian 9:

```markdown
CI berjalan pada `push` ke `main` dan `feat/**`, semua PR, dan manual dispatch.
Job: frontend (audit/test/build), backend (pip-audit, stamp, seed init.sql,
pytest, schema drift), E2E Playwright, Trivy image scan. Kontrak seed/trigger
dijaga `tests/test_ci_workflow.py`.
```

- [ ] **Step 4: Verifikasi tidak ada instruksi bump manual yang tertinggal**

Run: `grep -nE "1022|v2\.77" docs/DEVELOPER.md`
Expected: tidak ada hasil.

Run: `grep -n "bump_version.py" docs/DEVELOPER.md`
Expected: muncul di bagian 6 sebagai perintah bump resmi.

- [ ] **Step 5: Commit**

```bash
git add docs/DEVELOPER.md \
  docs/superpowers/specs/2026-12-07-codebase-refactor-phased-design.md \
  docs/superpowers/plans/2026-12-07-codebase-refactor-phase-1.md
git commit -m "docs(dev): alur bump, trigger CI, dan remote GitHub"
```

---

### Task 5: Push branch + buka PR (berhenti sebelum merge)

**Files:** tidak ada perubahan file.

**Interfaces:**
- Consumes: commit Task 1–4; token di `/root/.config/gh/hosts.yml`; remote `github`.
- Produces: branch `feat/cctv-sby` di GitHub + PR draft ke `main`; URL PR untuk laporan.

- [ ] **Step 1: Pastikan worktree bersih dan tes lokal lulus**

Run: `git status --porcelain`
Expected: kosong.

Run: `python3 -m pytest tests/test_version_stamp_guard.py tests/test_bump_version.py tests/test_ci_workflow.py -q`
Expected: PASS.

- [ ] **Step 2: Siapkan remote `github` tanpa mengubah `origin`**

```bash
git remote get-url github >/dev/null 2>&1 || \
  git remote add github https://github.com/bestprofitsurabaya/bpf-workhub.git
git remote -v
```

Expected: `origin` tetap `/root/w7/bpf-all.bundle`; `github` menunjuk repo GitHub.

- [ ] **Step 3: Push branch dengan askpass sementara**

```bash
TOKEN=$(python3 - <<'PY'
import re
t = open('/root/.config/gh/hosts.yml').read()
m = re.search(r'oauth_token:\s*(\S+)', t)
print(m.group(1) if m else '')
PY
)
test -n "$TOKEN" || { echo "token GitHub tidak ditemukan"; exit 1; }

ASKPASS=/tmp/opencode/askpass-github.sh
mkdir -p /tmp/opencode
cat > "$ASKPASS" <<'SH'
#!/bin/sh
case "$1" in
  *Username*) printf '%s\n' 'x-access-token' ;;
  *) printf '%s\n' "$GH_TOKEN" ;;
esac
SH
chmod 700 "$ASKPASS"

GH_TOKEN="$TOKEN" GIT_ASKPASS="$ASKPASS" GIT_TERMINAL_PROMPT=0 \
  git push github HEAD:refs/heads/feat/cctv-sby

rm -f "$ASKPASS"
unset TOKEN
```

Expected: push sukses, non-force. Bila ditolak karena non-fast-forward, **berhenti** dan laporkan; jangan force-push.

- [ ] **Step 4: Buka PR draft (atau pakai PR yang sudah ada)**

```bash
TOKEN=$(python3 - <<'PY'
import re
t = open('/root/.config/gh/hosts.yml').read()
m = re.search(r'oauth_token:\s*(\S+)', t)
print(m.group(1) if m else '')
PY
)
PAYLOAD=$(python3 - <<'PY'
import json
print(json.dumps({
    'title': 'Fase 1: CI hijau & tooling rilis (v2.142.0)',
    'head': 'bestprofitsurabaya:feat/cctv-sby',
    'base': 'main',
    'draft': True,
    'body': 'Perbaikan seed CI (--skip-ssl), trigger feat/**, bump versi otomatis, docs. Detail: docs/superpowers/specs/2026-12-07-codebase-refactor-phased-design.md',
}))
PY
)
curl -sS -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/bestprofitsurabaya/bpf-workhub/pulls \
  -d "$PAYLOAD" | python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('html_url') or d)"
unset TOKEN
```

Expected: URL PR baru. Bila API mengembalikan `422` karena PR sudah ada, ambil PR terbuka:

```bash
curl -sS -H "Authorization: Bearer $TOKEN" \
  "https://api.github.com/repos/bestprofitsurabaya/bpf-workhub/pulls?head=bestprofitsurabaya:feat/cctv-sby&state=open"
```

- [ ] **Step 5: Verifikasi branch GitHub = HEAD lokal**

Run: `git rev-parse HEAD` dan `git ls-remote github refs/heads/feat/cctv-sby`
Expected: SHA sama.

**Berhenti di sini.** Jangan merge. Lanjut ke Task 6 untuk memantau CI.

---

### Task 6: Pantau CI sampai hijau, laporkan

**Files:** tidak ada perubahan awal; bila ada kegagalan, perbaiki di commit baru.

**Interfaces:**
- Consumes: PR/branch dari Task 5; token GitHub.
- Produces: status semua job + URL run; laporan kegagalan bila ada.

- [ ] **Step 1: Ambil run CI terbaru untuk branch**

```bash
TOKEN=$(python3 - <<'PY'
import re
t = open('/root/.config/gh/hosts.yml').read()
m = re.search(r'oauth_token:\s*(\S+)', t)
print(m.group(1) if m else '')
PY
)
curl -sS -H "Authorization: Bearer $TOKEN" \
  "https://api.github.com/repos/bestprofitsurabaya/bpf-workhub/actions/runs?branch=feat/cctv-sby&per_page=1" \
  | python3 -c "import sys,json;r=json.load(sys.stdin)['workflow_runs'][0];print(r['id'],r['status'],r['conclusion'],r['html_url'])"
```

Expected: satu run untuk commit HEAD.

- [ ] **Step 2: Periksa job dan langkah yang gagal**

```bash
RUN=<id-dari-step-1>
curl -sS -H "Authorization: Bearer $TOKEN" \
  "https://api.github.com/repos/bestprofitsurabaya/bpf-workhub/actions/runs/$RUN/jobs" \
  | python3 -c "import sys,json;d=json.load(sys.stdin);[print(j['name'],'->',j['conclusion'],[s['name'] for s in j['steps'] if s['conclusion']=='failure']) for j in d['jobs']]"
```

Expected: semua job `success`.

- [ ] **Step 3: Bila ada kegagalan, ambil log dan perbaiki akar masalah**

```bash
JOB=<job-id-yang-gagal>
curl -sSL -H "Authorization: Bearer $TOKEN" \
  "https://api.github.com/repos/bestprofitsurabaya/bpf-workhub/actions/jobs/$JOB/logs" \
  -o /tmp/opencode/ci_failure.log
tail -80 /tmp/opencode/ci_failure.log
```

Aturan:
- Perbaiki penyebab, bukan gejalanya; jangan menambah `|| true` atau melewati tes.
- Commit perbaikan terpisah, push lagi ke branch yang sama, lalu ulangi Step 1.
- Bila kegagalan berasal dari tes yang memang tidak terkait Fase 1, catat sebagai temuan dan tetap perbaiki sampai hijau (goal Fase 1 = pipeline hijau).

- [ ] **Step 4: Laporkan dan minta izin merge**

Laporkan: URL run, status 4 job, commit SHA, dan PR URL. **Jangan merge.** Tunggu persetujuan eksplisit.

---

### Task 7: Merge fast-forward + verifikasi CI `main` (SETELAH IZIN)

**Files:** tidak ada.

**Interfaces:**
- Consumes: CI branch hijau (Task 6) + izin eksplisit pemilik repo.
- Produces: `github/main` = commit Fase 1; CI `main` hijau.

**Prasyarat:** pemilik repo sudah menyatakan "merge" secara eksplisit. Tanpa itu, jangan jalankan task ini.

- [ ] **Step 1: Pastikan fast-forward masih valid**

```bash
git fetch github
git merge-base --is-ancestor github/main HEAD && echo "FF_OK" || echo "BUKAN_FF"
```

Expected: `FF_OK`. Bila `BUKAN_FF`, berhenti dan laporkan; jangan force-push.

- [ ] **Step 2: Fast-forward `main`**

```bash
git push github HEAD:main
```

Expected: push sukses tanpa `+`/force.

- [ ] **Step 3: Verifikasi SHA dan CI `main`**

Run: `git ls-remote github refs/heads/main`
Expected: sama dengan `git rev-parse HEAD`.

Lalu ambil run CI untuk `main`:

```bash
curl -sS -H "Authorization: Bearer $TOKEN" \
  "https://api.github.com/repos/bestprofitsurabaya/bpf-workhub/actions/runs?branch=main&per_page=1" \
  | python3 -c "import sys,json;r=json.load(sys.stdin)['workflow_runs'][0];print(r['status'],r['conclusion'],r['html_url'])"
```

Expected: `completed success`.

- [ ] **Step 4: Laporan akhir**

Sebutkan: commit `main`, URL run hijau, versi `v2.142.0`, dan penegasan bahwa deploy produksi belum dilakukan.
