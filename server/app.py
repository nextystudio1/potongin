"""Aplikasi web auto clipper (jalan di komputer sendiri).
Simpan satu folder dengan auto_clipper.py, lalu: python app.py
"""
import uuid
from pathlib import Path

from flask import Flask, render_template_string, request, send_from_directory

from auto_clipper import buat_klip, pilih_klip, transkrip

app = Flask(__name__)
HASIL = Path("hasil_klip").resolve()
HASIL.mkdir(exist_ok=True)

HALAMAN = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Potongin</title>
<style>
:root{color-scheme:light dark;--latar:#eef1f7;--teks:#17203a;--aksen:#3346d3;--kartu:#fff}
@media(prefers-color-scheme:dark){:root{--latar:#141a2b;--teks:#e8ebf5;--aksen:#8f9cff;--kartu:#1f2740}}
body{margin:0;font-family:system-ui,sans-serif;background:var(--latar);color:var(--teks)}
main{max-width:52rem;margin:auto;padding:2rem 1rem}
h1{font-size:2.4rem;margin:0 0 .5rem}
form{background:var(--kartu);padding:1.5rem;border:2px dashed var(--aksen);border-radius:12px}
button,.unduh{background:var(--aksen);color:var(--latar);border:0;border-radius:8px;
  padding:.7rem 1.2rem;font:inherit;cursor:pointer;text-decoration:none;display:inline-block}
.klip{display:grid;grid-template-columns:repeat(auto-fit,minmax(14rem,1fr));gap:1rem;margin-top:2rem}
video{width:100%;aspect-ratio:9/16;background:#000;border-radius:12px}
</style></head><body><main>
<h1>Potongin</h1>
<p>Upload satu video panjang, dapat sampai tiga klip vertikal bersubtitle.</p>
<form method="post" enctype="multipart/form-data"
      onsubmit="const b=this.querySelector('button');b.disabled=true;b.textContent='Lagi diproses, jangan ditutup…'">
  <p><input type="file" name="video" accept="video/*" required></p>
  <button>Potong video</button>
</form>
{% if pesan %}<p role="alert">{{ pesan }}</p>{% endif %}
<div class="klip">
{% for url in klip %}
  <div><video src="{{ url }}" controls></video>
  <a class="unduh" href="{{ url }}" download>Unduh klip {{ loop.index }}</a></div>
{% endfor %}
</div></main></body></html>"""


@app.route("/", methods=["GET", "POST"])
def beranda():
    klip, pesan = [], ""
    if request.method == "POST":
        berkas = request.files["video"]
        folder = HASIL / uuid.uuid4().hex
        folder.mkdir()
        video = folder / ("sumber" + Path(berkas.filename).suffix.lower())
        berkas.save(video)
        try:
            pilihan = pilih_klip(transkrip(str(video)))
            for nomor, bagian in enumerate(pilihan, 1):
                buat_klip(str(video), bagian, nomor, folder)
                klip.append(f"/klip/{folder.name}/klip{nomor}.mp4")
            if not klip:
                pesan = "Omongannya kurang panjang. Coba video minimal 1 menit."
        except Exception as e:
            pesan = f"Gagal memproses video: {e}"
    return render_template_string(HALAMAN, klip=klip, pesan=pesan)


@app.route("/klip/<path:nama>")
def ambil_klip(nama):
    return send_from_directory(HASIL, nama)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
