"""Masukkan klip jadi ke stok Facebook (GitHub Release "stok").
Pakai: python server/stok.py video1.mp4 video2.mp4 ...  (video panjang, akan dipotong)
"""
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def siapkan():
    ada = subprocess.run(["gh", "release", "view", "stok"], capture_output=True)
    if ada.returncode:
        subprocess.run(["gh", "release", "create", "stok", "--title", "Stok Reels",
                        "--notes", "Antrean Facebook"], check=True)


def simpan(berkas, nomor, judul):
    siapkan()
    slug = re.sub(r"[^A-Za-z0-9]+", "-", judul).strip("-")[:80] or "klip"
    nama = f"{time.time_ns()}-{nomor}_{slug}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        salinan = Path(tmp) / nama
        shutil.copy(berkas, salinan)
        subprocess.run(["gh", "release", "upload", "stok", str(salinan)], check=True)


def main():
    from auto_clipper import buat_klip, pilih_klip, transkrip
    if len(sys.argv) < 2:
        sys.exit("Pakai: python server/stok.py video.mp4")
    for video in (str(Path(v).resolve()) for v in sys.argv[1:]):
        folder = Path("hasil_klip").resolve()
        folder.mkdir(exist_ok=True)
        for nomor, bagian in enumerate(pilih_klip(transkrip(video)), 1):
            buat_klip(video, bagian, nomor, folder)
            simpan(folder / f"klip{nomor}.mp4", nomor, bagian[0][2])
            (folder / f"klip{nomor}.mp4").unlink()


if __name__ == "__main__":
    main()
