"""Auto clipper sederhana.
Pakai: python auto_clipper.py video.mp4
"""
import subprocess
import sys
from pathlib import Path

import cv2
from faster_whisper import WhisperModel

JUMLAH_KLIP = 3
MODE = "penuh"  # "penuh" = layar penuh, "tajam" = gambar utuh + latar blur
SUMBER = ""  # nama channel asli, muncul di penutup. Contoh: "YT | Nama Channel"
DURASI_MIN, DURASI_MAKS = 45, 88  # detik
KATA_PANCING = ["rahasia", "ternyata", "jangan", "kenapa", "gimana", "cara",
                "penting", "gila", "parah", "serius", "pertama", "salah"]


def transkrip(video):
    model = WhisperModel("small", device="cpu", compute_type="int8")
    segmen, _ = model.transcribe(video, language="id", vad_filter=True,
                                 word_timestamps=True)
    return [(s.start, s.end, s.text.strip(),
             [(w.start, w.end, w.word.strip()) for w in s.words or []])
            for s in segmen]


def skor(bagian):
    teks = " ".join(t for _, _, t, _ in bagian).lower()
    durasi = bagian[-1][1] - bagian[0][0]
    pancing = sum(teks.count(k) for k in KATA_PANCING)
    emosi = teks.count("?") + teks.count("!")
    return (pancing * 2 + emosi) / durasi + len(teks.split()) / durasi * 0.1


def batas_kalimat(segmen, i):
    """True kalau omongan sudah tuntas setelah segmen ke-i."""
    if i < 0 or i == len(segmen) - 1:
        return True
    teks = segmen[i][2].rstrip()
    jeda = segmen[i + 1][0] - segmen[i][1]
    return teks.endswith((".", "?", "!")) or jeda >= 0.8


def nilai_hook(teks):
    """Kalimat pembuka yang bikin penasaran dapat nilai lebih."""
    teks = teks.lower()
    return ("?" in teks) * 0.3 + any(k in teks for k in KATA_PANCING) * 0.3


def pilih_klip(segmen):
    kandidat = []
    for i in range(len(segmen)):
        if not batas_kalimat(segmen, i - 1):
            continue  # jangan mulai di tengah kalimat
        for j in range(i, len(segmen)):
            durasi = segmen[j][1] - segmen[i][0]
            if durasi > DURASI_MAKS:
                break
            if durasi >= DURASI_MIN and batas_kalimat(segmen, j):
                bagian = segmen[i:j + 1]
                kandidat.append((skor(bagian) + nilai_hook(segmen[i][2]), bagian))
    terpilih = []
    for _, b in sorted(kandidat, key=lambda k: k[0], reverse=True):
        if all(b[-1][1] <= t[0][0] or b[0][0] >= t[-1][1] for t in terpilih):
            terpilih.append(b)
        if len(terpilih) == JUMLAH_KLIP:
            break
    return terpilih


def waktu_ass(detik):
    cs = max(0, int(round(detik * 100)))
    jam, cs = divmod(cs, 360000)
    menit, cs = divmod(cs, 6000)
    dtk, cs = divmod(cs, 100)
    return f"{jam}:{menit:02}:{dtk:02}.{cs:02}"


KEPALA_ASS = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, Bold, Outline, Shadow, Alignment, MarginL, MarginR, MarginV
Style: K,Arial,86,&H00FFFFFF,&H00000000,1,7,2,2,60,60,420

[Events]
Format: Layer, Start, End, Style, Text
"""


def bersih(teks):
    return teks.replace("{", "").replace("}", "").replace("\\", "").upper()


def buat_subtitle(kata, judul, total):
    """Judul pancingan, subtitle tiga kata, dan penutup."""
    def baris(a, b, teks):
        return f"Dialogue: 0,{waktu_ass(a)},{waktu_ass(b)},K,{teks}\n"

    pop = r"{\fscx70\fscy70\t(0,120,\fscx100\fscy100)}"
    hasil = []
    for i in range(0, len(kata), 3):
        grup = kata[i:i + 3]
        for n, (a, b, _) in enumerate(grup):
            if n + 1 < len(grup):
                b = grup[n + 1][0]
            teks = []
            for m, (_, _, t) in enumerate(grup):
                penting = t.lower().strip(".,?!") in KATA_PANCING
                t = bersih(t)
                if m == n:
                    warna = r"\c&H2020E0&" if penting else r"\c&H3DC5FF&"
                    t = "{" + warna + (r"\fs110" if penting else "") + "}" + t + r"{\r}"
                teks.append(t)
            besar = r"{\fs115}" if a < 3 else ""  # 3 detik pertama lebih besar
            isi = " ".join(teks).replace(r"{\r}", r"{\r}" + besar)
            hasil.append(baris(a, b, (pop if n == 0 else "") + besar + isi))
    hasil.append(baris(max(0, total - 2), total,
                       r"{\an5\pos(540,760)\fs110\fad(250,0)}FULL VIDEO?\N{\fs56}" + bersih(SUMBER)))
    return KEPALA_ASS + "".join(hasil)


def posisi_wajah(video, detik):
    """Letak wajah terbesar (0 = kiri, 1 = kanan). Tengah kalau nggak ketemu."""
    cap = cv2.VideoCapture(video)
    cap.set(cv2.CAP_PROP_POS_MSEC, detik * 1000)
    ok, gambar = cap.read()
    cap.release()
    if not ok:
        return 0.5
    deteksi = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    wajah = deteksi.detectMultiScale(cv2.cvtColor(gambar, cv2.COLOR_BGR2GRAY), 1.1, 6, minSize=(60, 60))
    if len(wajah) == 0:
        return 0.5
    x, _, w, _ = max(wajah, key=lambda f: f[2] * f[3])
    return (x + w / 2) / gambar.shape[1]


def buat_klip(video, bagian, nomor, folder):
    mulai = bagian[0][0]
    potongan, kata, total = [], [], 0.0
    for i, (a, b, _, ws) in enumerate(bagian):
        ujung = b + 0.15
        if i + 1 < len(bagian):
            ujung = min(ujung, bagian[i + 1][0])
        kata += [(total + wa - a, total + wb - a, t) for wa, wb, t in ws]
        potongan.append((a - mulai, ujung - mulai, posisi_wajah(video, (a + b) / 2)))
        total += ujung - a

    ass = folder / f"klip{nomor}.ass"
    ass.write_text(buat_subtitle(kata, bagian[0][2], total), encoding="utf-8")

    n = len(potongan)
    filter_ = [f"[0:v:0]fps=30,split={n}" + "".join(f"[v{i}]" for i in range(n)),
               f"[0:a:0]asplit={n}" + "".join(f"[a{i}]" for i in range(n))]
    for i, (a, b, fx) in enumerate(potongan):
        zoom = 1.06 if i % 2 else 1.0  # ganti-ganti jauh dan dekat
        lebar, tinggi = int(1080 * zoom) // 2 * 2, int(1920 * zoom) // 2 * 2
        filter_.append(
            f"[v{i}]trim={a}:{b},setpts=PTS-STARTPTS,"
            f"scale={lebar}:{tinggi}:force_original_aspect_ratio=increase:flags=lanczos,"
            f"crop=1080:1920:x='max(0,min(iw-1080,iw*{fx}-540))':y='(ih-1920)/2',setsar=1[p{i}]")
        if MODE == "tajam":
            filter_[-1] = (
                f"[v{i}]trim={a}:{b},setpts=PTS-STARTPTS,split[x{i}][y{i}];"
                f"[x{i}]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,"
                f"boxblur=10,scale=1080:1920[l{i}];"
                f"[y{i}]scale=1080:1920:force_original_aspect_ratio=decrease:"
                f"force_divisible_by=2:flags=lanczos[d{i}];"
                f"[l{i}][d{i}]overlay=(W-w)/2:(H-h)/2,setsar=1[p{i}]")
        filter_.append(f"[a{i}]atrim={a}:{b},asetpts=PTS-STARTPTS[s{i}]")
    filter_.append("".join(f"[p{i}][s{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[vc][ac]")
    filter_.append(f"[vc]unsharp=5:5:0.6,ass={ass.name},format=yuv420p[v]")

    subprocess.run(
        ["ffmpeg", "-y", "-ss", str(mulai), "-i", video,
         "-filter_complex", ";".join(filter_), "-map", "[v]", "-map", "[ac]",
         "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", f"klip{nomor}.mp4"],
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
