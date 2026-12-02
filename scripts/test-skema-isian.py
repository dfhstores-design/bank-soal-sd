#!/usr/bin/env python3
"""Tes skema soal isian untuk build-json.py (D-042 / D10.1).

Mengimpor parser dari scripts/build-json.py (tidak menduplikasi logika).
Jalankan dari root repo:

    python3 scripts/test-skema-isian.py

Stdlib saja. Exit non-zero bila ada assertion gagal; cetak
"SEMUA TES LOLOS (n/n)" bila semua lolos (n = jumlah grup tes).
"""

import importlib.util
import io
import subprocess
import sys
import tempfile
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "scripts" / "build-json.py"
FIXTURE = ROOT / "scripts" / "fixtures" / "contoh-isian.md"

RUJUKAN_HARAPAN = "Matematika Erlangga Kelas 4, Bab 1, Sub-bab A"

# Kumpulan kegagalan: list of (nomor_tes, pesan).
_FAILS = []


def check(n, cond, msg):
    if not cond:
        _FAILS.append((n, msg))


def _load_build_module():
    spec = importlib.util.spec_from_file_location("build_json", BUILD)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _parse_fixture():
    mod = _load_build_module()
    bab, soal_list = mod.parse_modul(FIXTURE)
    return mod, bab, soal_list


def test_1_jumlah_soal():
    n = 1
    try:
        _, _, soal = _parse_fixture()
    except SystemExit as exc:
        check(n, False, f"Test {n}: parser berhenti tak terduga: {exc}")
        return
    check(
        n,
        len(soal) == 3,
        f"Test {n}: fixture harus berisi 3 soal, dapat {len(soal)}",
    )


def test_2_soal1_pg():
    n = 2
    _, _, soal = _parse_fixture()
    s = soal[0]
    check(
        n, s["tipe"] == "pg",
        f"Test {n}: soal 1 tipe harus 'pg', dapat {s['tipe']!r}",
    )
    check(
        n, len(s.get("pilihan", [])) == 4,
        f"Test {n}: soal 1 harus punya 4 pilihan",
    )
    check(
        n, s["jawaban_benar"] == "B",
        f"Test {n}: soal 1 jawaban harus 'B', dapat {s['jawaban_benar']!r}",
    )
    check(
        n, s["jawaban_alternatif"] == [],
        f"Test {n}: soal 1 varian alternatif harus [], "
        f"dapat {s['jawaban_alternatif']!r}",
    )
    check(
        n, s.get("rujukan") == RUJUKAN_HARAPAN,
        f"Test {n}: soal 1 rujukan harus {RUJUKAN_HARAPAN!r}, "
        f"dapat {s.get('rujukan')!r}",
    )


def test_3_soal2_isian():
    n = 3
    _, _, soal = _parse_fixture()
    s = soal[1]
    check(
        n, s["tipe"] == "isian",
        f"Test {n}: soal 2 tipe harus 'isian', dapat {s['tipe']!r}",
    )
    check(
        n, "pilihan" not in s,
        f"Test {n}: soal isian tidak boleh punya key 'pilihan'",
    )
    check(
        n, s["jawaban_benar"] == "15",
        f"Test {n}: soal 2 jawaban harus '15', dapat {s['jawaban_benar']!r}",
    )
    check(
        n, s["jawaban_alternatif"] == ["lima belas"],
        f"Test {n}: soal 2 varian harus ['lima belas'], "
        f"dapat {s['jawaban_alternatif']!r}",
    )
    check(
        n, s.get("rujukan") == RUJUKAN_HARAPAN,
        f"Test {n}: soal 2 rujukan harus {RUJUKAN_HARAPAN!r}, "
        f"dapat {s.get('rujukan')!r}",
    )


def test_4_soal3_isian():
    n = 4
    _, _, soal = _parse_fixture()
    s = soal[2]
    check(
        n, s["tipe"] == "isian",
        f"Test {n}: soal 3 tipe harus 'isian', dapat {s['tipe']!r}",
    )
    check(
        n, s["jawaban_benar"] == "0,5",
        f"Test {n}: soal 3 jawaban harus '0,5', dapat {s['jawaban_benar']!r}",
    )
    check(
        n, s["jawaban_alternatif"] == ["0.5"],
        f"Test {n}: soal 3 varian harus ['0.5'], "
        f"dapat {s['jawaban_alternatif']!r}",
    )
    check(
        n, s.get("rujukan") == RUJUKAN_HARAPAN,
        f"Test {n}: soal 3 rujukan harus {RUJUKAN_HARAPAN!r}, "
        f"dapat {s.get('rujukan')!r}",
    )


def _parse_block_should_die(n, block_body, label):
    """Tulis blok sebagai modul mini di file sementara, parse, dan harap gagal.

    Return True bila parser menghasilkan SystemExit / exception (artinya
    blok memang ditolak).
    """
    mod = _load_build_module()
    header = (
        "# Modul MTK — Bab 1: Uji (Cluster Uji)\n\n"
        "## Sub-bab A: Uji\n\n"
    )
    text = header + "### Soal 1\n\n" + block_body
    with tempfile.NamedTemporaryFile(
        "w", suffix=".md", delete=False, encoding="utf-8"
    ) as fh:
        fh.write(text)
        tmp_path = Path(fh.name)
    try:
        stderr = io.StringIO()
        try:
            with redirect_stderr(stderr):
                mod.parse_modul(tmp_path)
        except SystemExit:
            return True
        except Exception:
            return True
        return False
    finally:
        try:
            tmp_path.unlink()
        except OSError:
            pass


def test_5_tolak_kasus():
    n = 5
    # 5a. Soal isian yang berisi baris pilihan A-D di dalam bloknya.
    #     Dengan heuristik tipe "ada pilihan -> PG", blok ini akan divalidasi
    #     sebagai PG dan `die` karena `Jawaban benar` bukan A-D. Tetap gagal.
    body_5a = (
        "**Pertanyaan:** Apa ibu kota Indonesia?\n\n"
        "A. Jakarta\n"
        "B. Bandung\n"
        "C. Surabaya\n"
        "D. Medan\n\n"
        "**Jawaban benar:** Jakarta\n\n"
        "**Pembahasan:** Jakarta adalah ibu kota Indonesia.\n\n"
        "**Rujukan:** Uji.\n"
    )
    ok5a = _parse_block_should_die(n, body_5a, "5a")
    check(
        n, ok5a,
        f"Test {n}a: soal isian dengan pilihan A-D & jawaban teks "
        f"harus ditolak (parser tidak die)",
    )

    # 5b. Soal isian tanpa baris "Jawaban benar".
    body_5b = (
        "**Pertanyaan:** Berapa 1 + 1?\n\n"
        "**Pembahasan:** 1 + 1 = 2.\n\n"
        "**Rujukan:** Uji.\n"
    )
    ok5b = _parse_block_should_die(n, body_5b, "5b")
    check(
        n, ok5b,
        f"Test {n}b: soal isian tanpa 'Jawaban benar' harus ditolak "
        f"(parser tidak die)",
    )


def test_6_full_build():
    n = 6
    proc = subprocess.run(
        [sys.executable, str(BUILD)],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
    )
    ok = proc.returncode == 0
    check(
        n, ok,
        f"Test {n}: build-json.py exit {proc.returncode} "
        f"(stderr: {proc.stderr.strip()[:200]!r})",
    )
    if not ok:
        return
    out = proc.stdout
    expected_mapel = {
        "mtk": 395, "tik": 465, "pjok": 255, "seni": 315, "inggris": 225,
        "pai": 575, "bi": 240, "pp": 210, "ipas": 465,
    }
    for m, want in expected_mapel.items():
        pat = f"  {m:8s}: {want:4d} soal"
        check(
            n, pat in out,
            f"Test {n}: ringkasan '{m}' harus {want} soal; "
            f"baris {pat!r} tidak ditemukan di stdout",
        )
    total = sum(expected_mapel.values())
    pat_total = f"  {'total':8s}: {total:4d} soal"
    check(
        n, pat_total in out,
        f"Test {n}: total wajib {total} soal; baris {pat_total!r} "
        f"tidak ditemukan di stdout",
    )


def main():
    tests = [
        test_1_jumlah_soal,
        test_2_soal1_pg,
        test_3_soal2_isian,
        test_4_soal3_isian,
        test_5_tolak_kasus,
        test_6_full_build,
    ]
    for t in tests:
        t()
    n = len(tests)
    if _FAILS:
        for _num, msg in _FAILS:
            print(f"GAGAL {msg}", file=sys.stderr)
        print(
            f"TES GAGAL ({len(_FAILS)} assertion di {n} grup tes)",
            file=sys.stderr,
        )
        sys.exit(1)
    print(f"SEMUA TES LOLOS ({n}/{n})")


if __name__ == "__main__":
    main()
