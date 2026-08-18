"""
WE SAVE — Step 6: ฝังข้อมูล generated ลง dashboard.html ระหว่าง @GEN markers
รันซ้ำได้ (idempotent) — backup ไฟล์เดิมเป็น dashboard.html.bak ก่อนเขียนทับ
"""
import json
import os
import re
import shutil

BASE = os.path.dirname(os.path.abspath(__file__))
DASH = os.path.abspath(os.path.join(BASE, '..', 'part3-dashboard', 'dashboard.html'))
SOURCES = {
    'TIMELINE': ('timeline_data.json', '04_generate_timeline.py'),
    'HOTSPOT': ('hotspot_grid.json', '05_hotspot_analysis.py'),
    'BUILDINGS': ('buildings_render.json', '04_generate_timeline.py'),
    'FORECAST': ('forecast_data.json', '07_train_flood_model.py'),
    'EXPLAIN': ('route_explanations.json', '08_route_explanations.py'),
}


def inject(html, name, payload_json):
    pattern = re.compile(
        r'(/\* @GEN:' + name + r':BEGIN \*/)(.*?)(/\* @GEN:' + name + r':END \*/)',
        re.DOTALL)
    if not pattern.search(html):
        raise SystemExit(f"marker @GEN:{name} not found in dashboard.html")
    # ใช้ replacement function — payload มี backslash ได้โดยไม่พังจาก \g escape ของ re.sub
    return pattern.sub(
        lambda m: m.group(1) + "\nconst " + name + " = " + payload_json + ";\n" + m.group(3),
        html, count=1)


def main():
    print("=" * 60)
    print("WE SAVE — Step 6: Embed generated data into dashboard.html")
    print("=" * 60)
    with open(DASH, encoding='utf-8') as f:
        html = f.read()
    for name, (fname, producer) in SOURCES.items():
        path = os.path.join(BASE, 'output', fname)
        if not os.path.exists(path):
            raise SystemExit(f"missing output/{fname} — run: python {producer}")
        with open(path, encoding='utf-8') as f:
            data = json.load(f)                       # validate ว่าเป็น JSON จริง
        payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
        html = inject(html, name, payload)
        print(f"  embedded {name}: {len(payload) / 1024:.0f} KB")
    shutil.copyfile(DASH, DASH + '.bak')
    with open(DASH, 'w', encoding='utf-8') as f:
        f.write(html)
    print(f"  -> {DASH} ({os.path.getsize(DASH) / 1024:.0f} KB total)")
    print("Step 6 complete — open part3-dashboard/dashboard.html in a browser")


if __name__ == '__main__':
    main()
