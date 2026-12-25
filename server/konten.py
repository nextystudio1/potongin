"""Bikin video kata-kata beranimasi plus musik, lalu upload ke YouTube.
Pakai: python konten.py NOMOR [--tes]
"""
import subprocess
import sys
import textwrap
import wave
from pathlib import Path

import numpy as np

DI_SINI = Path(__file__).resolve().parent
PER_BARIS = 3.5  # detik tiap kalimat
WARNA = [("0x1b1040", "0x7a2d6b"), ("0x062b36", "0x12705f"), ("0x2b0d0d", "0x9a4a1c"),
         ("0x0b1a3f", "0x2f5fb3"), ("0x151515", "0x4a3b6b")]
AKOR = [[[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]],
        [[60, 64, 67], [55, 59, 62], [57, 60, 64], [53, 57, 60]],
        [[62, 65, 69], [58, 62, 65], [53, 57, 60], [60, 64, 67]]]


def buat_musik(berkas, durasi, nomor, sr=44100):
    suara = np.zeros(int(durasi * sr))
    akor = AKOR[nomor % len(AKOR)]

    def nada(midi, mulai, lama, keras, serang):
        a = int(mulai * sr)
        n = min(int(lama * sr), len(suara) - a)
        if n <= 0:
            return
        t = np.arange(n) / sr
        f = 440 * 2 ** ((midi - 69) / 12)
        selubung = np.minimum(1, t / serang) * np.minimum(1, (n / sr - t) / 0.3)
        if serang < 0.1:
            selubung *= np.exp(-3 * t)
        suara[a:a + n] += keras * selubung * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t))

    for i in range(int(durasi // 4) + 1):
        tiga = akor[i % 4]
        for m in tiga:
            nada(m, i * 4, 4.3, 0.08, 1.2)
        for k in range(8):
            nada(tiga[k % 3] + 12, i * 4 + k * 0.5, 1.0, 0.12, 0.01)
    suara = suara / max(1e-9, np.abs(suara).max()) * 0.6
    with wave.open(str(berkas), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((suara * 32767).astype(np.int16).tobytes())


def waktu(d):
    return f"0:{int(d // 60):02}:{d % 60:05.2f}"


def buat_video(kalimat, nomor, folder):
    durasi = len(kalimat) * PER_BARIS + 1
    isi = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920",
           "[V4+ Styles]",
           "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, Outline, Shadow, Alignment, MarginL, MarginR, MarginV",
           "Style: K,DejaVu Sans,82,&H00FFFFFF,&H00000000,1,4,3,5,80,80,0",
           "[Events]", "Format: Layer, Start, End, Style, Text"]
    for i, k in enumerate(kalimat):
        a = i * PER_BARIS
        b = durasi if i == len(kalimat) - 1 else a + PER_BARIS
        warna = r"\c&H3DC5FF&" if i == len(kalimat) - 1 else ""
        teks = r"\N".join(textwrap.wrap(k.upper(), 17))
        efek = r"{\an5\move(540,1040,540,960,0,400)\fad(350,250)\fscx80\fscy80\t(0,400,\fscx100\fscy100)" + warna + "}"
        isi.append(f"Dialogue: 0,{waktu(a)},{waktu(b)},K,{efek}{teks}")
    (folder / "teks.ass").write_text("\n".join(isi) + "\n", encoding="utf-8")
    buat_musik(folder / "musik.wav", durasi, nomor)
    c0, c1 = WARNA[nomor % len(WARNA)]
    latar = f"gradients=s=1080x1920:c0={c0}:c1={c1}:speed=0.015:r=30:d={durasi}"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi", "-i", latar, "-i", "musik.wav",
         "-vf", "ass=teks.ass,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
         "-c:a", "aac", "-shortest", "-movflags", "+faststart", "video.mp4"],
        cwd=folder, check=True)
    return folder / "video.mp4"


def main():
    nomor = int(sys.argv[1])
    baris = [b.strip() for b in (DI_SINI / "kata.txt").read_text(encoding="utf-8").splitlines() if b.strip()]
    if not 1 <= nomor <= len(baris):
        sys.exit("Stok kata habis. Tambah baris baru di server/kata.txt.")
    kalimat = [k.strip() for k in baris[nomor - 1].split("|")]
    folder = Path("hasil_konten").resolve()
    folder.mkdir(exist_ok=True)
    video = buat_video(kalimat, nomor, folder)
    if "--tes" not in sys.argv:
        from otomatis import upload
        upload(video, kalimat[0])


if __name__ == "__main__":
    main()
