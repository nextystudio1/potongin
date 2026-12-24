"""Auto clipper sederhana.
Pakai: python auto_clipper.py video.mp4
"""
import subprocess
import sys
from pathlib import Path

from faster_whisper import WhisperModel

JUMLAH_KLIP = 3
DURASI_MIN, DURASI_MAKS = 25, 60  # detik
KATA_PANCING = ["rahasia", "ternyata", "jangan", "kenapa", "gimana", "cara",
                "penting", "gila", "parah", "serius", "pertama", "salah"]


def transkrip(video):
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segmen, _ = model.transcribe(video, language="id", vad_filter=True)
    return [(s.start, s.end, s.text.strip()) for s in segmen]


def skor(bagian):
    teks = " ".join(t for _, _, t in bagian).lower()
    durasi = bagian[-1][1] - bagian[0][0]
    pancing = sum(teks.count(k) for k in KATA_PANCING)
    emosi = teks.count("?") + teks.count("!")
    return (pancing * 2 + emosi) / durasi + len(teks.split()) / durasi * 0.1


def pilih_klip(segmen):
    kandidat = []
    for i in range(len(segmen)):
        for j in range(i, len(segmen)):
            durasi = segmen[j][1] - segmen[i][0]
            if durasi > DURASI_MAKS:
                break
            if durasi >= DURASI_MIN:
                bagian = segmen[i:j + 1]
                kandidat.append((skor(bagian), bagian))
    terpilih = []
    for _, b in sorted(kandidat, key=lambda k: k[0], reverse=True):
        if all(b[-1][1] <= t[0][0] or b[0][0] >= t[-1][1] for t in terpilih):
            terpilih.append(b)
        if len(terpilih) == JUMLAH_KLIP:
            break
    return terpilih


def waktu_srt(detik):
    ms = int(round(detik * 1000))
    jam, ms = divmod(ms, 3_600_000)
    menit, ms = divmod(ms, 60_000)
    dtk, ms = divmod(ms, 1000)
    return f"{jam:02}:{menit:02}:{dtk:02},{ms:03}"


def buat_klip(video, bagian, nomor, folder):
    mulai, selesai = bagian[0][0], bagian[-1][1]
    srt = folder / f"klip{nomor}.srt"
    srt.write_text("".join(
        f"{n}\n{waktu_srt(a - mulai)} --> {waktu_srt(b - mulai)}\n{t}\n\n"
        for n, (a, b, t) in enumerate(bagian, 1)), encoding="utf-8")
    filter_video = (
        "crop='min(iw,ih*9/16)':ih,"
        "scale=1080:1920:force_original_aspect_ratio=decrease,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2,"
        f"subtitles={srt.name}:force_style='FontSize=14,Outline=2,MarginV=60'"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(mulai), "-i", video, "-t", str(selesai - mulai),
         "-vf", filter_video, "-c:v", "libx264", "-c:a", "aac", f"klip{nomor}.mp4"],
        cwd=folder, check=True)


def main():
    if len(sys.argv) != 2:
        sys.exit("Pakai: python auto_clipper.py video.mp4")
    video = str(Path(sys.argv[1]).resolve())
    folder = Path("hasil_klip")
    folder.mkdir(exist_ok=True)
    klip = pilih_klip(transkrip(video))
    if not klip:
        sys.exit("Nggak ada bagian yang cukup panjang buat dijadiin klip.")
    for nomor, bagian in enumerate(klip, 1):
        buat_klip(video, bagian, nomor, folder)
    print(f"Selesai: {len(klip)} klip ada di folder {folder}")


if __name__ == "__main__":
    main()
