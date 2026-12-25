"""Ambil satu video dari antrean, potong, lalu upload ke YouTube."""
import os
import sys
from pathlib import Path

import requests

from auto_clipper import buat_klip, pilih_klip, transkrip


def token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token"})
    r.raise_for_status()
    return r.json()["access_token"]


def upload(berkas, judul):
    info = {"snippet": {"title": judul[:90] + " #Shorts", "categoryId": "22"},
                        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    mulai = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={"Authorization": f"Bearer {token()}",
                 "X-Upload-Content-Type": "video/mp4"},
        json=info, timeout=60)
    mulai.raise_for_status()
    with open(berkas, "rb") as f:
        r = requests.put(mulai.headers["Location"], data=f,
                         headers={"Content-Type": "video/mp4"}, timeout=900)
    r.raise_for_status()
    print("Terupload:", r.json()["id"])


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
