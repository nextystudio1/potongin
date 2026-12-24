"""Aplikasi web auto clipper (jalan di komputer sendiri).
Simpan satu folder dengan auto_clipper.py, lalu: python app.py
"""
import re
import threading
import uuid
from pathlib import Path

from flask import Flask, redirect, render_template_string, request, send_from_directory

from auto_clipper import buat_klip, pilih_klip, transkrip
from stok import simpan

app = Flask(__name__)
HASIL = Path("hasil_klip").resolve()
HASIL.mkdir(exist_ok=True)

HALAMAN = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Potongin</title>
{% if proses %}<meta http-equiv="refresh" content="5">{% endif %}
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:wght@400;600;800&display=swap" rel="stylesheet">
<style>
:root{color-scheme:light dark;--latar:#f3f0fa;--kartu:#fff;--teks:#221a38;--redup:#655d7a;--aksen:#6436e0;--tanda:#ffc53d}
@media(prefers-color-scheme:dark){:root{--latar:#171226;--kartu:#231c38;--teks:#f1edfb;--redup:#b0a8c6;--aksen:#9d7bff}}
*{box-sizing:border-box}
body{margin:0;font-family:'Bricolage Grotesque',system-ui,sans-serif;background:var(--latar);color:var(--teks);line-height:1.5}
main{max-width:30rem;margin:auto;padding:2rem 1.25rem 3rem}
h1{font-size:3rem;font-weight:800;line-height:1;margin:0}
.pita{display:flex;gap:4px;height:14px;margin:1rem 0}
.pita i{flex:3;background:var(--redup);opacity:.25;border-radius:3px}
.pita i.pilih{flex:2;background:var(--tanda);opacity:1}
.intro{color:var(--redup);margin:0 0 1.5rem}
.pilihan{display:block;background:var(--kartu);border:2px dashed var(--aksen);border-radius:20px;padding:2.5rem 1rem;text-align:center;cursor:pointer;overflow-wrap:anywhere}
.pilihan b{display:block;font-size:1.25rem}
.pilihan span{color:var(--redup);font-size:.9rem}
input[type=file]{position:absolute;opacity:0;width:1px;height:1px}
input:focus-visible+.pilihan{outline:3px solid var(--tanda)}
button,.unduh{display:block;width:100%;margin-top:.75rem;padding:1rem;border:0;border-radius:14px;background:var(--aksen);color:var(--latar);font-family:inherit;font-size:1.05rem;font-weight:600;text-align:center;text-decoration:none;cursor:pointer}
button:disabled{opacity:.6}
.pesan{background:var(--kartu);border-left:5px solid var(--tanda);border-radius:8px;padding:.8rem 1rem}
.klip{margin-top:2rem}
.klip h2{font-size:1.1rem;margin:2rem 0 .5rem}
video{width:100%;aspect-ratio:9/16;background:#000;border-radius:20px}
</style></head><body><main>
<h1>Potongin</h1>
<div class="pita" aria-hidden="true"><i></i><i class="pilih"></i><i></i><i class="pilih"></i><i></i><i class="pilih"></i></div>
<p class="intro">Satu video panjang jadi sampai tiga klip vertikal, lengkap dengan subtitle.</p>
{% if proses %}<p class="pesan" role="status">Videonya lagi dipotong. Halaman ini ngecek sendiri tiap 5 detik.</p>{% endif %}
<form method="post" action="/" enctype="multipart/form-data">
  <input type="file" id="video" name="video" accept="video/*" required>
  <label class="pilihan" for="video"><b id="nama">Pilih video</b><span id="info">Yang banyak ngomongnya, minimal 1 menit</span></label>
  <input type="hidden" name="id" id="idnya">
  <button id="tombol">Potong video</button>
</form>
{% if pesan %}<p class="pesan" role="alert">{{ pesan }}</p>{% endif %}
<div class="klip">
{% for url in klip %}
  <h2>Klip {{ loop.index }}</h2>
  <video src="{{ url }}" controls playsinline preload="metadata"></video>
  <a class="unduh" href="{{ url }}" download>Unduh klip {{ loop.index }}</a>
{% endfor %}
</div></main>
<script>
const $=id=>document.getElementById(id);
$('video').onchange=e=>{const f=e.target.files[0];if(!f)return;
  $('nama').textContent=f.name;$('info').textContent=(f.size/1048576).toFixed(1)+' MB, ketuk buat ganti'};
const form=document.querySelector('form');
form.onsubmit=async e=>{e.preventDefault();
  const f=$('video').files[0],tombol=$('tombol'),POTONG=4*1048576;
  const id=Array.from(crypto.getRandomValues(new Uint8Array(16)),x=>x.toString(16).padStart(2,'0')).join('');
  tombol.disabled=true;
  try{for(let i=0;i*POTONG<f.size;i++){
    tombol.textContent='Mengunggah '+Math.round(i*POTONG/f.size*100)+'%';
    const r=await fetch('/unggah/'+id+'?i='+i,{method:'POST',body:f.slice(i*POTONG,(i+1)*POTONG)});
    if(!r.ok)throw new Error(r.status)}}
  catch(x){tombol.disabled=false;tombol.textContent='Unggah gagal, coba lagi';return}
  $('idnya').value=id;$('video').disabled=true;
  let d=0;const t=()=>{tombol.textContent='Memotong… '+Math.floor(d/60)+':'+String(d%60).padStart(2,'0');d++};
  t();setInterval(t,1000);form.submit()};
</script></body></html>"""


BERJALAN = set()
GALAT = {}


def proses_video(kode):
    folder = HASIL / kode
    video = str(folder / "sumber")
    try:
        pilihan = pilih_klip(transkrip(video))
        for nomor, bagian in enumerate(pilihan, 1):
            buat_klip(video, bagian, nomor, folder)
            simpan(folder / f"klip{nomor}.mp4", nomor, bagian[0][2])
        if not pilihan:
            GALAT[kode] = "Omongannya kurang panjang. Coba video minimal 1 menit."
    except Exception as e:
        GALAT[kode] = f"Gagal memproses video: {e}"
    finally:
        BERJALAN.discard(kode)


@app.route("/", methods=["GET", "POST"])
def beranda():
    if request.method == "GET":
        return render_template_string(HALAMAN, klip=[], pesan="", proses=False)
    kode = request.form.get("id", "")
    if not re.fullmatch("[0-9a-f]{32}", kode) or not (HASIL / kode / "sumber").is_file():
        return "Video belum terunggah. Muat ulang halaman.", 400
    BERJALAN.add(kode)
    threading.Thread(target=proses_video, args=(kode,)).start()
    return redirect(f"/hasil/{kode}", code=303)


@app.route("/hasil/<kode>")
def hasil(kode):
    if not re.fullmatch("[0-9a-f]{32}", kode):
        return redirect("/")
    proses = kode in BERJALAN
    klip = [] if proses else [
        f"/klip/{kode}/{f.name}" for f in sorted((HASIL / kode).glob("klip*.mp4"))]
    return render_template_string(HALAMAN, klip=klip, pesan=GALAT.get(kode, ""), proses=proses)


@app.route("/unggah/<kode>", methods=["POST"])
def unggah(kode):
    if not re.fullmatch("[0-9a-f]{32}", kode):
        return "", 400
    folder = HASIL / kode
    folder.mkdir(exist_ok=True)
    mode = "wb" if request.args.get("i") == "0" else "ab"
    with open(folder / "sumber", mode) as f:
        f.write(request.get_data())
    return "", 204


@app.route("/klip/<path:nama>")
def ambil_klip(nama):
    return send_from_directory(HASIL, nama)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
