"""Ambil satu video dari antrean, potong, lalu upload ke YouTube."""
import sys
from pathlib import Path

from auto_clipper import buat_klip, pilih_klip, transkrip
from yt import token, upload


def main():
    token()  # cek izin YouTube dulu, sebelum capek motong
    video = str(Path(sys.argv[1]).resolve())
    folder = Path("hasil_klip").resolve()
    folder.mkdir(exist_ok=True)
    klip = pilih_klip(transkrip(video))
    if not klip:
        sys.exit("Nggak ada bagian yang bisa dijadiin klip.")
    for nomor, bagian in enumerate(klip, 1):
        buat_klip(video, bagian, nomor, folder)
        judul = bagian[0][2].replace("<", "").replace(">", "")
        upload(folder / f"klip{nomor}.mp4", judul)


if __name__ == "__main__":
    main()
