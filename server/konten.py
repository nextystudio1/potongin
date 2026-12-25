"""Bikin video satu kalimat di "layar laptop" hitam putih plus lagu, lalu upload ke YouTube.

Pakai: python konten.py NOMOR [--tes]     (--tes = bikin video saja, tidak upload)

Stok kalimat: kata.txt, format  suasana|kalimat  (*kata* = diwarnai).
Suasana: semangat, berani, sedih, galau, tenang.
Lagu: taruh .mp3 di musik/<suasana>/ atau langsung di musik/.
Mulai dari detik tertentu (misal reff): beri nama judul@45.mp3
Nama di profil: variabel NAMA_CHANNEL. Logo sendiri (opsional): server/logo.png
"""
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

DI_SINI = Path(__file__).resolve().parent
L, T, FPS, DURASI = 1080, 1920, 30, 12.8



# ---------- gambar ----------
NAMA = os.environ.get("NAMA_CHANNEL") or "kata.kamu"
BIO = "satu kalimat untuk hari ini"


def font(ukuran):
    return ImageFont.truetype(str(DI_SINI / "font" / "teks.ttf"), ukuran)


def buat_adegan(kalimat):
    """Ruang gelap, keyboard samar, dan layar berisi profil + kalimat."""
    s = Image.new("L", (L, T), 9)
    d = ImageDraw.Draw(s)
    d.rectangle([0, 1345, L, 1372], fill=3)                 # engsel
    y = 1405.0
    for baris in range(6):                                  # keyboard berperspektif
        skala = 0.86 + baris * 0.09
        lebar, tinggi = 92 * skala, 64 * skala
        x = L / 2 - 7 * (lebar + 14) + (baris % 3) * 24
        while x < L:
            d.rounded_rectangle([x, y, x + lebar, y + tinggi], 11, fill=13)
            d.line([x + 9, y + 2, x + lebar - 9, y + 2], fill=34 - baris * 3, width=2)
            d.rectangle([x + lebar / 2 - 5, y + tinggi / 2 - 8, x + lebar / 2 + 5, y + tinggi / 2 + 8],
                        fill=28 - baris * 2)
            x += lebar + 14
        y += tinggi + 16
    d.rectangle([30, 250, 1050, 1315], fill=4)              # bingkai layar
    d.polygon([(52, 275), (1030, 290), (1030, 1285), (52, 1292)], fill=193)

    logo = DI_SINI / "logo.png"
    d.ellipse([105, 335, 255, 485], fill=185)
    if logo.exists():
        g = Image.open(logo).convert("RGBA").resize((110, 110))
        s.paste(g.convert("L"), (125, 355), g)
    else:                                                   # pesawat kertas
        d.line([(135, 410), (228, 370), (195, 452), (175, 422), (135, 410)], fill=35, width=5, joint="curve")
        d.line([(175, 422), (228, 370)], fill=35, width=5)
    d.text((295, 348), NAMA, font=font(52), fill=28)
    d.text((295, 425), BIO, font=font(30), fill=65)
    for x, label in ((105, "Edit profil"), (395, "Bagikan profil")):
        d.rounded_rectangle([x, 525, x + 265, 590], 14, fill=182)
        d.text((x + 132, 557), label, font=font(27), fill=40, anchor="mm")

    teks = kalimat.replace("*", "")
    for ukuran in range(52, 30, -2):                        # bungkus rata kiri
        f, baris = font(ukuran), [""]
        for kata in teks.split():
            coba = (baris[-1] + " " + kata).strip()
            if baris[-1] and f.getlength(coba) > 850:
                baris.append(kata)
            else:
                baris[-1] = coba
        if len(baris) * ukuran * 1.55 <= 560:
            break
    for i, b in enumerate(baris):
        d.text((105, 660 + i * ukuran * 1.55), b, font=f, fill=22)

    # redupkan pinggir, pancaran cahaya layar, dan garis piksel
    y, x = np.mgrid[0:T, 0:L].astype(np.float32)
    redup = 1 - 0.42 * np.clip(((x / L - 0.45) ** 2 + ((y / T - 0.38) * 1.2) ** 2) * 1.7, 0, 1)
    a = np.asarray(s, np.float32) * redup
    pancar = np.asarray(s.filter(ImageFilter.GaussianBlur(55)), np.float32)
    a += np.where(a < 60, pancar * 0.13, 0)
    a *= 1 + 0.012 * np.sin(x * 2.1) * np.sin(y * 2.1)
    a = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    return a.filter(ImageFilter.GaussianBlur(0.8))


# ---------- video ----------
def buat_video(suasana, kalimat, nomor, folder):
    acak = random.Random(nomor)
    adegan = buat_adegan(kalimat)
    derau = np.random.default_rng(nomor)
    bintik = [Image.fromarray(np.clip(derau.normal(128, 4, (T, L)), 0, 255).astype(np.uint8))
              for _ in range(6)]

    lagu = sorted((DI_SINI / "musik" / suasana).glob("*.mp3")) or sorted((DI_SINI / "musik").glob("*.mp3"))
    if lagu:
        pilih = acak.choice(lagu)
        buat_video.lagu = pilih.name
        detik = re.search(r"@(\d+)$", pilih.stem)
        suara = ["-stream_loop", "-1", "-ss", detik.group(1) if detik else "0", "-i", str(pilih)]
        peta = ["-map", "1:a", "-af", f"afade=t=in:d=0.3,afade=t=out:st={DURASI - 1}:d=1",
                "-c:a", "aac", "-b:a", "192k"]
    elif "--tes" in sys.argv:
        suara, peta = [], []                               # tes tanpa lagu: video bisu
    else:
        sys.exit("Belum ada lagu. Taruh file .mp3 di server/musik/.")

    # gerakan kamera genggam: skala, putaran, geser x, geser y per bingkai
    gerak = np.array(json.loads((DI_SINI / "gerak.json").read_text()))
    posisi = np.linspace(0, len(gerak) - 1, int(DURASI * FPS))
    gerak = np.stack([np.interp(posisi, np.arange(len(gerak)), gerak[:, i]) for i in range(4)], 1)
    halus = np.ones(5) / 5
    gerak = np.stack([np.convolve(np.pad(g, 2, "edge"), halus, "valid") for g in gerak.T], 1)

    hasil = folder / "video.mp4"
    proses = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "gray",
         "-s", f"{L}x{T}", "-r", str(FPS), "-i", "-", *suara,
         "-map", "0:v", *peta, "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
         "-pix_fmt", "yuv420p", "-t", str(DURASI),
         "-movflags", "+faststart", hasil.name],
        cwd=folder, stdin=subprocess.PIPE)

    cx, cy = L / 2, 410 * L / 576
    for f, (skala, putar, gx, gy) in enumerate(gerak):
        kos, sin = np.cos(putar) / skala, np.sin(putar) / skala
        px, py = cx + gx * L / 576, cy + gy * L / 576
        bingkai = adegan.transform(
            (L, T), Image.AFFINE,
            (kos, sin, cx - kos * px - sin * py, -sin, kos, cy + sin * px - kos * py),
            Image.BICUBIC, fillcolor=6)
        bingkai = ImageChops.add(bingkai, bintik[f % 6], 1, -128)
        proses.stdin.write(bingkai.tobytes())
    proses.stdin.close()
    if proses.wait():
        sys.exit("ffmpeg gagal")
    return hasil


def baca_stok():
    stok = []
    for b in (DI_SINI / "kata.txt").read_text(encoding="utf-8").splitlines():
        if b.strip() and not b.startswith("#"):
            suasana, kalimat = b.split("|", 1)
            stok.append((suasana.strip(), kalimat.strip()))
    return stok


def main():
    nomor = int(sys.argv[1])
    stok = baca_stok()
    if not 1 <= nomor <= len(stok):
        sys.exit("Stok kata habis. Tambah baris baru di server/kata.txt.")
    suasana, kalimat = stok[nomor - 1]
    folder = Path("hasil_konten").resolve()
    folder.mkdir(exist_ok=True)
    video = buat_video(suasana, kalimat, nomor, folder)
    if "--tes" not in sys.argv:
        from yt import upload
        polos = kalimat.replace("*", "")
        kredit = ""
        if getattr(buat_video, "lagu", "").startswith("tanner-helland_"):
            kredit = ("\n\nMusic by Tanner Helland (CC BY 4.0), edited excerpt"
                      "\nhttps://github.com/tannerhelland/free-music"
                      "\nhttps://creativecommons.org/licenses/by/4.0/")
        upload(video, polos,
               f"{polos}{kredit}\n\n#motivasi #{suasana} #katakata #quotes #shorts",
               ["motivasi", suasana, "kata kata", "quotes indonesia"])


if __name__ == "__main__":
    main()
