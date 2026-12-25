"""Upload ke YouTube. Dipakai konten.py dan otomatis.py."""
import os

import requests


def token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=30, data={
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token"})
    r.raise_for_status()
    return r.json()["access_token"]


def upload(berkas, judul, deskripsi="", tags=()):
    judul = judul.replace("<", "").replace(">", "")
    if len(judul) > 90:  # potong di batas kata
        judul = judul[:88].rsplit(" ", 1)[0].rstrip(",.") + "…"
    info = {"snippet": {"title": judul + " #Shorts", "description": deskripsi,
                        "tags": list(tags), "categoryId": "22"},
            "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}}
    mulai = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={"Authorization": f"Bearer {token()}", "X-Upload-Content-Type": "video/mp4"},
        json=info, timeout=60)
    mulai.raise_for_status()
    with open(berkas, "rb") as f:
        r = requests.put(mulai.headers["Location"], data=f,
                         headers={"Content-Type": "video/mp4"}, timeout=900)
    r.raise_for_status()
    print("Terupload:", r.json()["id"])
