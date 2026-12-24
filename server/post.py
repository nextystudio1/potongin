import json, os, random, subprocess, time
from datetime import datetime, timedelta, timezone
import requests

PAGE, TOKEN = os.environ["FB_PAGE_ID"], os.environ["FB_TOKEN"]
API = f"https://graph.facebook.com/v25.0/{PAGE}/video_reels"

def gh(*args):
    return subprocess.check_output(["gh", "release", *args], text=True)

def call(url, **kw):
    r = requests.post(url, timeout=300, **kw)
    if not r.ok:
        raise SystemExit(f"Facebook {r.status_code}: {r.text[:300]}")
    return r.json()

assets = json.loads(gh("view", "stok", "--json", "assets"))["assets"]
names = sorted(a["name"] for a in assets if a["name"].lower().endswith(".mp4"))
if not names:
    raise SystemExit("Stok habis, buat video lagi.")

wib = timezone(timedelta(hours=7))
now = datetime.now(wib)
hours = sorted(random.sample([9, 13, 19], random.randint(1, 3)))

for hour, name in zip(hours, names):
    when = now.replace(hour=hour, minute=random.randint(0, 59))
    if when.timestamp() < time.time() + 1200:
        continue  # jam sudah lewat
    gh("download", "stok", "-p", name, "--clobber")
    with open(name, "rb") as f:
        data = f.read()
    start = call(API, params={"upload_phase": "start", "access_token": TOKEN})
    call(start["upload_url"], data=data, headers={
        "Authorization": f"OAuth {TOKEN}", "offset": "0", "file_size": str(len(data))})
    call(API, params={
        "upload_phase": "finish", "video_id": start["video_id"],
        "video_state": "SCHEDULED", "scheduled_publish_time": int(when.timestamp()),
        "description": os.path.splitext(name)[0].split("_", 1)[-1].replace("-", " "), "access_token": TOKEN})
    gh("delete-asset", "stok", name, "-y")  # agar tidak terposting dobel
    print(name, "->", when)
