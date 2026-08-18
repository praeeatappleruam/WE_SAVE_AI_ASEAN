# Design Spec — GeoLibre-inspired Features for WE SAVE Rescue Dashboard

**วันที่:** 2026-08-17
**Branch:** `suwat/geolibre-features`
**สถานะ:** รอ implement (design ผ่านการ brainstorm กับผู้ใช้แล้ว)

---

## 1. เป้าหมาย (Goals)

นำแนวคิดเด่นจาก **GeoLibre v2.3.0** (open-source GIS บน MapLibre โดยทีม opengeos) มาสร้างเป็นฟีเจอร์ใน WE SAVE Rescue Command Center (`part3-dashboard/dashboard.html`) โดย**เขียนเองทั้งหมด** ไม่พึ่ง GeoLibre โดยตรง เพื่อให้ UX กลมกลืนกับ Soft Glass design เดิม และยังคงคุณสมบัติ **เปิดไฟล์ HTML เดียว demo ได้โดยไม่ต้องมี server**

ฟีเจอร์ที่ตกลงกันแล้ว 6 ตัว:

1. **Layer Registry + Automatic Legend** — legend สร้างตัวเองจาก layer ที่เปิดอยู่
2. **Symbology swatches** — glyph สีจริงของ layer ในปุ่ม toggle
3. **Time Slider** — ไล่ดูเหตุการณ์น้ำท่วม 24 ชั่วโมง
4. **Emerging Hot Spot Analysis** — สถิติ Getis-Ord Gi* จริง คำนวณล่วงหน้าใน pipeline
5. **3D Buildings Layer** — ตึก 3D แบบ NYC example ของ GeoLibre ไล่สีตามความเสี่ยงน้ำท่วม และเปลี่ยนสีตาม Time Slider
6. **Basemap toggle + Shareable links** — สลับดาวเทียม↔โทนมืด และ Copy Link สถานะปัจจุบันเป็น URL

## 2. สิ่งที่ไม่ทำ (Non-goals / YAGNI)

- ไม่ embed GeoLibre จริง, ไม่ทำ GeoLens catalog, AI profiles, MosaicJSON/COG, copy-paste styles
- ไม่คำนวณ Gi* สดใน browser — คำนวณล่วงหน้าใน Python แล้วฝังผล
- ไม่ต่อ FastAPI backend — dashboard ยังเป็น standalone HTML ข้อมูลฝังในไฟล์
- ไม่ทำ vector tiles — ข้อมูลทั้งหมดเป็น GeoJSON ฝังในไฟล์

## 3. สถาปัตยกรรมรวม

```
part1-data-pipeline/
├── 01_download_osm.py         ← ขยาย: ดึง building footprints เพิ่ม
├── 04_generate_timeline.py    ← ใหม่: timeline จำลอง 24 step
├── 05_hotspot_analysis.py     ← ใหม่: space-time cube + Getis-Ord Gi*
├── 06_embed_dashboard.py      ← ใหม่: ฉีดข้อมูลเข้า dashboard.html
├── data/
│   └── hatyai_buildings.json  ← ใหม่ (จาก 01)
└── output/
    ├── timeline_data.json     ← ใหม่ (จาก 04)
    ├── hotspot_grid.json      ← ใหม่ (จาก 05)
    └── buildings_render.json  ← ใหม่ (จาก 04: ตึก + สถานะน้ำท่วมราย step)

part3-dashboard/
└── dashboard.html             ← เพิ่ม 6 ฟีเจอร์, ข้อมูล gen ฝังระหว่าง marker
```

ลำดับรัน: `01 → 04 → 05 → 06` (02, 03 เดิมไม่เปลี่ยน)

**หลักการฝังข้อมูล:** `06_embed_dashboard.py` แทนที่เนื้อหาระหว่าง marker comment ใน dashboard.html:

```js
/* @GEN:TIMELINE:BEGIN */
const TIMELINE = {...};
/* @GEN:TIMELINE:END */
```

- marker มี 3 ชุด: `TIMELINE`, `HOTSPOT`, `BUILDINGS`
- รันซ้ำได้ (idempotent) — แทนที่เฉพาะระหว่าง marker
- ถ้าไม่เจอ marker หรือไฟล์ output ขาด → error พร้อมข้อความบอกว่าต้องรัน script ไหนก่อน

## 4. ข้อมูลจำลองมิติเวลา — `04_generate_timeline.py`

จำลองเหตุการณ์น้ำท่วมหาดใหญ่ 1 เหตุการณ์ ยาว 24 ชั่วโมง (24 step, step ละ 1 ชม.)

**เฟสของเหตุการณ์:**

| Step | เฟส | ระดับน้ำ |
|---|---|---|
| 0–5 | ก่อนท่วม | ปกติ → เริ่มสูง |
| 6–12 | น้ำขึ้น | ขยายตัวเร็ว |
| 13–17 | พีค | สูงสุด |
| 18–23 | เริ่มลด | ค่อยๆ หด |

**ผลลัพธ์ `output/timeline_data.json`:**

```jsonc
{
  "steps": ["2026-06-10T06:00:00", ...],        // 24 ISO timestamps
  "flood_zones": [                                // polygon ต่อ zone ต่อ step
    { "zone_id": "...", "name": "...", "severity_by_step": [0,0,1,...],
      "geometry_by_step": [null, null, {GeoJSON Polygon}, ...] }
  ],
  "sensors": [                                    // ระดับน้ำต่อ step (ต่อยอด readings_24h เดิม)
    { "station_id": "...", "levels_by_step": [2.1, ...], "warning_level_m": 3.5, "critical_level_m": 4.2 }
  ],
  "sos_events": [                                 // ~40–60 จุด
    { "id": "...", "lat": 0, "lon": 0, "step": 9, "user_type": "wheelchair|elderly|..." }
  ]
}
```

**กติกาการจำลอง:**

- polygon น้ำท่วมแต่ละ zone ขยาย/หดด้วย scale factor ผูกกับเส้นโค้งระดับน้ำของ sensor ที่ใกล้ที่สุด (ใช้ shapely `scale`/`buffer` จาก centroid)
- SOS events กระจุกตัวเชิงพื้นที่+เวลาในบริเวณที่น้ำกำลังขยาย (เพื่อให้ hot spot มีแพทเทิร์นจริง: บาง cell เป็น new, บาง cell เป็น intensifying)
- ใช้ `random.seed(42)` — ผลเหมือนเดิมทุกครั้งที่รัน
- `buildings_render.json`: โหลด footprint จาก `hatyai_buildings.json` แล้วทำ point-in-polygon (centroid ตึก vs flood polygon) ทุก step → ได้ `flood_state_by_step` ต่อตึก (`0=ปลอดภัย, 1=เสี่ยง(ติดขอบน้ำ ≤80m), 2=ถูกน้ำท่วม`)

## 5. Emerging Hot Spot Analysis — `05_hotspot_analysis.py`

**Space-time cube:**

- ขอบเขต: bbox เขตเมืองหาดใหญ่ (พื้นที่ pilot เดิม) ตัดเป็น grid **250 m** → ราว 24×24 cell
- Time bins = 24 step ของ timeline
- ค่าต่อ (cell, t): `จำนวน SOS ที่เกิดใน cell ณ step ≤ t ย้อนหลัง 3 ชม.` + `1 ถ้า cell ถูกน้ำท่วม ณ step t`

**Getis-Ord Gi\*:** คำนวณ z-score ต่อ (cell, t) ด้วย numpy — spatial weights แบบ queen contiguity (เพื่อนบ้าน 8 ทิศ + ตัวเอง) และ temporal lag (t-1, t, t+1) ตามนิยาม space-time hot spot มาตรฐาน

**การจำแนก category** (เกณฑ์เดียวกับ ArcGIS Emerging Hot Spot / GeoLibre; hot = z ≥ 1.96, cold = z ≤ -1.96, trend จาก Mann-Kendall test บน z-series ของ cell):

| Category | เกณฑ์ (ฝั่ง hot; ฝั่ง cold กลับด้าน) |
|---|---|
| New | hot ที่ step สุดท้าย และไม่เคย hot มาก่อน |
| Intensifying | hot ≥90% ของ steps รวม step สุดท้าย + trend ขึ้น (MK p<0.05) |
| Persistent | hot ≥90% รวม step สุดท้าย + ไม่มี trend |
| Diminishing | hot ≥90% รวม step สุดท้าย + trend ลง |
| Sporadic | hot ที่ step สุดท้าย, hot <90%, ไม่เคย cold |
| Oscillating | hot ที่ step สุดท้าย และเคย cold มาก่อน |
| Historical | ไม่ hot ที่ step สุดท้าย แต่เคย hot ≥90% |
| No pattern | นอกเหนือจากนี้ (ไม่ render) |

**ผลลัพธ์ `output/hotspot_grid.json`:** GeoJSON FeatureCollection — cell polygon, `category`, `z_by_step[24]`, `z_final`, `p_final` (เฉพาะ cell ที่ category ≠ no pattern เพื่อลดขนาดไฟล์)

## 6. 3D Buildings — ขยาย `01_download_osm.py`

- ดึง building footprints จาก OSM Overpass API เฉพาะ bbox เขตเมืองหาดใหญ่ → `data/hatyai_buildings.json`
- เป้าหมาย ≤ ~10,000 หลัง; ถ้าเกิน ให้ simplify geometry (tolerance 0.00005) และตัดตึกพื้นที่ < 30 ตร.ม. ออก
- **ความสูง:** `building:levels` × 3.2 m ถ้ามี; ถ้าไม่มีใช้ default ตามประเภท: hospital 24, hotel/mall/commercial 15, school/office 8, house/residential 4–7 (สุ่มแบบ deterministic จาก hash ของ osm id)
- มี fallback: ถ้า Overpass ล่ม ให้ใช้ไฟล์ `data/hatyai_buildings.json` เดิมที่ commit ไว้ (commit ข้อมูลที่ดึงสำเร็จครั้งแรกลง repo เลย เพื่อให้ทีม demo ได้โดยไม่พึ่งเน็ต/Overpass)

**การ render ใน dashboard:**

- layer `fill-extrusion` สูงตาม `height`, สีตาม `flood_state_by_step[t]` ของ step ปัจจุบัน
- เปลี่ยนสีตอน scrub ด้วย `setPaintProperty('buildings-3d', 'fill-extrusion-color', ["match", ["at", t, ["get","flood_state_by_step"]], ...])` — เรียกครั้งเดียวต่อ step ไม่ต้องอัปเดตราย feature
- สี: ปลอดภัย `#8fa3b8` (เทาฟ้า), เสี่ยง `#f2b441` (amber), ถูกน้ำท่วม `#e8546f` (แดง) — ใช้ token สีเดิมของ dashboard

## 7. ฟีเจอร์ฝั่ง Dashboard

### 7.1 Layer Registry + Automatic Legend

- สร้าง `LAYER_REGISTRY` เป็น source of truth เดียว: ทุก layer ประกาศ `key, ชื่อไทย, glyph (dot|line|square|extrusion), symbology (categorical rows หรือ gradient), mapLayerIds[], visible`
- Legend card (ต่อยอด `#legend-card` เดิม) render ตัวเองจาก registry — layer เปิด → แถวโผล่, ปิด → หาย
- Layers ที่ลงทะเบียน: flood zones (แยกสีตาม severity), shelters, sensors (สีตามสถานะ), vulnerable users (สีตาม check-in), routes, hot spot (แถว category โทนแดง/น้ำเงิน), 3D buildings (3 สถานะ)
- `toggleLayer()` เดิม refactor ให้อ่านจาก registry แทน hardcode

### 7.2 Symbology swatches

ปุ่ม toggle layer แต่ละปุ่มแสดง glyph สีจริงจาก registry (จุด/เส้น/สี่เหลี่ยม) — CSS ล้วน ไม่ใช้รูป

### 7.3 Time Slider

- แถบ glass ล่างกลางจอ: ปุ่ม play/pause, step back/forward, slider 0–23, timestamp ภาษาไทย ("10 มิ.ย. 14:00") และป้าย "LIVE" เมื่ออยู่ step สุดท้าย
- โหลดครั้งแรกอยู่ step สุดท้าย → หน้าตา dashboard เดิมไม่เปลี่ยน
- scrub แล้วอัปเดตพร้อมกัน: flood polygons (`setData`), สีตึก 3D, SOS markers (โผล่เมื่อ `step ≤ t`), sparkline + ระดับน้ำ sensor, hot spot layer (สีตาม category คงที่ แต่ fill-opacity แปรตาม `|z_by_step[t]|` — cell ที่ยังไม่ร้อน ณ เวลานั้นจะจาง), สถานะโซนใน panel
- play = เดินหน้าอัตโนมัติ step ละ ~0.8 วินาที วนถึง LIVE แล้วหยุด

### 7.4 Hot Spot Layer

- fill layer จาก `hotspot_grid.json` สีตาม category (โทนแดง 4 ระดับฝั่ง hot, น้ำเงิน 3 ระดับฝั่ง cold ตาม palette GeoLibre/ArcGIS)
- คลิก cell → popup: ชื่อ category ภาษาไทย + คำอธิบายสั้น + z-score
- toggle ได้จาก layers panel, มีแถวใน legend อัตโนมัติ

### 7.5 Basemap toggle

- ปุ่มสลับ **ดาวเทียม ↔ โทนมืด** ข้างปุ่ม 3D/2D เดิม
- โทนมืด: CARTO Dark Matter raster tiles (`basemaps.cartocdn.com/dark_all/...`, attribution ตามเงื่อนไข) — terrain 3D ยังทำงานทั้งสอง basemap
- ค่าเริ่มต้น: ดาวเทียม (ของเดิม)

### 7.6 Shareable links

- ปุ่ม "Copy Link" ใน top bar → คัดลอก URL: `?t=<step>&layers=<csv>&base=<sat|dark>&cam=<lng>,<lat>,<zoom>,<pitch>,<bearing>&sel=<user_id>` + toast ยืนยัน
- ตอนโหลด: parse query → restore สถานะ (step, layer visibility, basemap, camera, user ที่เลือก)
- ใช้ได้ทั้งเปิดจาก `file://` และ host จริง

## 8. Error Handling

- ข้อมูล gen ชุดไหนขาด (marker ว่าง) → ฟีเจอร์นั้นซ่อนตัวเอง + `console.warn` — dashboard เดิมทำงานปกติ
- query param ผิดรูป → ignore ค่านั้น ใช้ default
- Overpass ล่ม → ใช้ไฟล์ buildings ที่ commit ไว้ (ดู §6)
- `06_embed_dashboard.py` ตรวจ JSON parse ได้ก่อนฉีด และ backup ไฟล์เดิมเป็น `.bak` ก่อนเขียนทับ

## 9. Testing

- **pytest** (`part1-data-pipeline/tests/`):
  - Gi* กับ grid เล็กที่รู้คำตอบ (เช่น 3×3 มีค่ากระจุกกลาง → กลาง z สูงสุด)
  - กติกาจำแนก category ครบทุกหมวดด้วย z-series สังเคราะห์
  - timeline: polygon valid ทุก step, พื้นที่น้ำ monotonic ตามเฟส, SOS step อยู่ในช่วง 0–23
  - embed: รันซ้ำ 2 ครั้งได้ผลไฟล์เหมือนกัน (idempotent)
- **Smoke test:** เปิด dashboard.html ใน browser จริง — console ไม่มี error, ทุกฟีเจอร์ทำงาน, scrub slider ลื่น

## 10. Acceptance Criteria

1. รัน `01 → 04 → 05 → 06` จบโดยไม่ error แล้วเปิด dashboard.html ได้ฟีเจอร์ครบ 6 ตัว
2. Legend อัปเดตเองเมื่อ toggle layer ทุกตัว
3. Time Slider scrub แล้ว น้ำ/ตึก/SOS/sensor/hot spot เปลี่ยนสอดคล้องกันทุก step
4. Hot spot มี category อย่างน้อย: new, intensifying, persistent และ popup แสดง z-score
5. ตึก 3D แสดง ≥ 1,000 หลัง เฟรมเรตยังลื่นบนโน้ตบุ๊กทั่วไป (scrub ไม่กระตุก)
6. Copy Link → เปิดแท็บใหม่แล้วเห็นสถานะเดียวกัน (step, layers, basemap, camera)
7. ถ้าลบข้อมูล gen ออก dashboard เดิมยังใช้งานได้ (graceful degradation)
