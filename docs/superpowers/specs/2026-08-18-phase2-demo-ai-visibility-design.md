# Design Spec — Phase 2: Demo Mode + Deep AI Visibility

**วันที่:** 2026-08-18
**Branch:** `suwat/geolibre-features` (ต่อยอดจากงาน GeoLibre features ที่เสร็จแล้ว)
**สถานะ:** รอ implement (design ผ่านการ brainstorm กับผู้ใช้แล้ว)
**Spec ก่อนหน้า:** `2026-08-17-geolibre-dashboard-features-design.md` (เสร็จสมบูรณ์ — กติกาทั้งหมดในนั้นยังบังคับใช้)

---

## 1. เป้าหมาย (Goals)

ยกระดับ WE SAVE dashboard จาก "ฟีเจอร์ครบ" เป็น "เล่าเรื่องเองได้และพิสูจน์ AI ได้" สำหรับการตัดสิน hackathon:

1. **Queue ↔ Building Link** — คลิกการ์ดผู้ป่วยในคิว → ตึกของเขาไฮไลต์ใน 3D + เส้นทางอพยพเริ่มจากตึกจริง
2. **Flood Forecast Chart (XGBoost จริง)** — เทรนโมเดลจริงใน pipeline พร้อม metrics ตรวจสอบได้ แสดงกราฟพยากรณ์ 6 ชม. ข้างหน้าผูกกับ time slider
3. **Fuzzy Explainability** — ปุ่ม "Why this route?" แสดงเหตุผล AI ราย segment ด้วยตัวเลขจริงจาก fuzzy pipeline
4. **Demo Mode** — ปุ่มเดียวเล่นทัวร์อัตโนมัติ ~75 วินาที 6 ฉาก คำบรรยายภาษาอังกฤษ เรียกใช้ทุกฟีเจอร์ข้างต้น

## 2. สิ่งที่ไม่ทำ (Non-goals / YAGNI)

- ไม่คำนวณ fuzzy/XGBoost สดใน browser — precompute ทั้งหมดใน pipeline แล้วฝัง (pattern เดิม)
- ไม่เพิ่ม JS library ใดๆ ใน dashboard (กราฟ = SVG เขียนเอง) — ยังเปิดไฟล์เดียว offline ได้
- ไม่ทำเสียงบรรยาย/วิดีโอใน Demo Mode — caption ข้อความเท่านั้น
- ไม่แตะ part2 (FastAPI) / part4 (LINE bot) — อ่านค่า threshold จากเอกสาร/โค้ดมาใช้ แต่ไม่แก้
- ไม่ทำ collision avoidance ของ UI ใหม่บนจอ < 1280px (คงมาตรฐานเดิมของ dashboard)

## 3. สถาปัตยกรรมรวม

```
part1-data-pipeline/
├── 07_train_flood_model.py    ← ใหม่: เทรน XGBoost + export พยากรณ์ของ timeline
├── 08_route_explanations.py   ← ใหม่: สร้างคำอธิบาย fuzzy ราย segment
├── forecast_lib.py            ← ใหม่: ฟังก์ชัน pure (สร้าง event สังเคราะห์, feature engineering)
├── models/
│   └── flood_xgb_h{1..6}.json ← ใหม่: โมเดลที่เทรนแล้ว (commit ลง repo)
└── output/
    ├── forecast_data.json     ← ใหม่ (จาก 07)
    └── route_explanations.json← ใหม่ (จาก 08)

part3-dashboard/dashboard.html ← marker ใหม่ @GEN:FORECAST, @GEN:EXPLAIN + ฟีเจอร์ 4 ตัว
```

- **ลำดับรัน pipeline ใหม่:** `01b → 04 → 05 → 07 → 08 → 06(embed)` — 06 ขยายให้รู้จัก marker ใหม่ 2 ตัว (FORECAST, EXPLAIN) และยัง idempotent
- Dependency ใหม่ฝั่ง pipeline: `xgboost` (เท่านั้น — browser ไม่มีอะไรเพิ่ม)
- กติกาเดิมคงทั้งหมด: deterministic (Random(42)), พิกัด 5 ตำแหน่ง, กราฟใช้ token สีเดิม, graceful degradation เมื่อ marker เป็น `null`

## 4. Queue ↔ Building Link (ฝั่ง dashboard ล้วน)

**การจับคู่:** ตอน `initBuildings()` สำเร็จ — สำหรับ `USERS` แต่ละคน หา building feature ที่ centroid ใกล้ที่สุด (คำนวณ centroid จาก ring แบบเฉลี่ยจุด) ภายในรัศมี **150 m**; เกินนั้น = ไม่มีตึก (ไม่ไฮไลต์ ไม่ error) เก็บใน `userBuildingIndex: { user_id -> feature }`

**การไฮไลต์:** source `sel-building` + layer `sel-building-3d` (fill-extrusion สี info `#4f7df9`, opacity 0.95, สูงเท่าตึกจริง) — เพิ่มใน `selectUser()`:
- ใส่ footprint ของตึกที่จับคู่ลง source → ตึกเปล่งสีน้ำเงินเด่นจากตึกรอบข้าง
- กระพริบ: สลับ `fill-extrusion-opacity` 0.55 ↔ 0.95 ด้วย interval 700ms (เก็บ handle ไว้ clear ตอน deselect/เลือกคนใหม่)
- เส้นทางอพยพ (`showRoute`) เปลี่ยนจุดเริ่มจาก `[u.lon, u.lat]` เป็น centroid ของตึกที่จับคู่ (ถ้ามี)
- เลือกคนใหม่/ปิด → ล้าง source + clear interval

## 5. Flood Forecast — XGBoost จริง

### 5.1 `forecast_lib.py` (pure functions, ทดสอบได้)

- `gen_training_events(n_events=200, rng)` — สร้างเหตุการณ์น้ำสังเคราะห์ event ละ 48 ชม. รายชั่วโมง: เส้นโค้งครอบครัวเดียวกับ `phase_factor` แต่สุ่มพารามิเตอร์ (ความสูงพีค 0.5–2.5m เหนือ base, ความเร็วน้ำขึ้น, จุดเริ่ม, เหตุการณ์ไม่ท่วม ~30%) + ฝนสังเคราะห์ที่นำหน้าน้ำขึ้น 3–6 ชม. (สหสัมพันธ์จริงที่โมเดลต้องเรียน)
- `make_features(levels, rains, t)` → `[level_t, delta_1h, delta_3h, delta_6h, rain_sum_next6h, rain_sum_past6h]` (คืน None ถ้า t < 6)
- `make_dataset(events)` → X, y_by_horizon (y[h] = level ที่ t+h, h = 1..6), แยก train/holdout **ราย event** 80/20 (กัน leakage ข้ามแถวใน event เดียวกัน)

### 5.2 `07_train_flood_model.py`

- เทรน `XGBRegressor` แยกต่อ horizon (6 โมเดล, `n_estimators=200, max_depth=4, learning_rate=0.08, random_state=42`)
- รายงาน **MAE และ R² ต่อ horizon บน holdout** — พิมพ์ตาราง + เก็บใน output; เกณฑ์ sanity: MAE(h=1) < 0.15m, MAE(h=6) < 0.6m (ถ้าเกิน สคริปต์เตือนแต่ไม่ fail)
- บันทึกโมเดล `models/flood_xgb_h{1..6}.json` (commit ลง repo — กรรมการเปิดดูได้)
- Export พยากรณ์ของ demo timeline: โหลด `output/timeline_data.json` → สร้างฝนของ timeline แบบ deterministic จาก phase curve → สำหรับ sensor แต่ละตัว ทุก step t ∈ [6..23] ใช้โมเดลจริงพยากรณ์ t+1..t+6

**Output `output/forecast_data.json`:**

```jsonc
{
  "model_info": { "algo": "XGBRegressor x6 horizons", "n_events": 200,
                  "features": ["level_t","delta_1h","delta_3h","delta_6h","rain_next6h","rain_past6h"],
                  "holdout_mae_m": {"h1": 0.08, "h6": 0.42},        // ค่าจริงจากการเทรน
                  "holdout_r2": {"h1": 0.99, "h6": 0.87} },
  "sensors": [ { "station_id": "TW_HY001",
                 "pred_by_step": [null, ..., [3.9,4.1,4.3,4.4,4.5,4.5], ...] } ]  // index = t; null เมื่อ t<6
}
```

### 5.3 Dashboard — Forecast Card

- ปุ่ม `📈` เพิ่มใน `.map-chips` (ข้างปุ่ม basemap) → toggle การ์ด glass "Flood Forecast — 6h ahead" ลอยเหนือ time-bar (กลางล่าง, ซ่อนเป็น default)
- กราฟ **SVG เขียนเอง** ต่อ sensor ที่เลือก (dropdown ง่ายๆ ใน card, default ตัวแรก):
  - เส้นทึบสี info = ค่าจริง step 0..t (จาก `TIMELINE.sensors.levels_by_step`)
  - เส้นประสี warn = พยากรณ์ t+1..t+6 (จาก `FORECAST.sensors.pred_by_step[t]`)
  - เส้นระดับ warning (เหลือง) / critical (แดง) แนวนอน + แกนเวลา
  - มุมการ์ด: ป้าย "XGBoost · MAE {h1}m–{h6}m (holdout)" จาก `model_info`
- scrub time slider → กราฟ redraw (hook ใน `stepTo` ผ่าน typeof-guard ตาม pattern เดิม); t < 6 → พื้นที่พยากรณ์ว่าง + ข้อความ "warming up (needs 6h history)"
- **ก่อนเขียนโค้ดกราฟ ผู้ implement ต้องโหลด skill `dataviz`** เพื่อคุมคุณภาพ chart

## 6. Fuzzy Explainability

### 6.1 `08_route_explanations.py`

- Input: `output/road_scores.json` (ผลจริงของ `02_fuzzy_routing.py` — อ่าน schema จริงตอน implement), โปรไฟล์ USERS 5 คน (ฝังตารางในสคริปต์ตรงกับ dashboard), ตาราง threshold ต่อ mobility type จาก SOLUTION.md / `part2-backend/models/fuzzy_engine.py` (อ่านค่า ไม่แก้ไฟล์):
  - wheelchair (manual/electric): slope ≤ 5%, water ≤ 10cm (electric) / 15cm (manual), width ≥ 0.9m
  - cane: slope ≤ 8%, water ≤ 20cm · bedridden: ต้องรถพยาบาล · walking: slope ≤ 12%, water ≤ 30cm
- ต่อ user: แตกเส้นทาง demo (3 ท่อนตาม `ROUTES` เดิม) → จับคู่ segment กับถนนจริงใน road_scores (จับคู่ด้วยชื่อถนน; ไม่เจอ → ใช้ segment คะแนนใกล้เคียงและตั้ง `"matched": false`) → ดึง slope/water/width/fuzzy_score จริง → สร้างเหตุผล EN + TH ต่อ segment
- ต่อ user: สร้าง **rejected alternative ≥ 1 รายการ** — เลือกจาก road_scores segment ที่คะแนนต่ำจริง พร้อมเหตุผลที่ผูกกับ threshold ของ user คนนั้น

**Output `output/route_explanations.json`:**

```jsonc
{ "user_001": {
    "mobility": "wheelchair_manual",
    "limits": { "max_slope_pct": 5, "max_water_cm": 15, "min_width_m": 0.9 },
    "final_score": 0.83,
    "segments": [ { "name": "Chaiyong Road", "slope_pct": 2.1, "water_cm": 5, "width_m": 1.2,
                    "fuzzy_score": 0.86, "matched": true,
                    "reason_en": "Slope 2.1% OK · water 5cm OK · width 1.2m OK",
                    "reason_th": "ชัน 2.1% ผ่าน · น้ำ 5ซม. ผ่าน · กว้าง 1.2ม. ผ่าน" } ],
    "rejected": [ { "name": "Niphat Uthit 3", "fuzzy_score": 0.21,
                    "reason_en": "Avoided: water 32cm exceeds 15cm wheelchair limit",
                    "reason_th": "เลี่ยง: น้ำ 32ซม. เกินลิมิตวีลแชร์ 15ซม." } ] }, ... }
```

### 6.2 Dashboard — "Why this route?" panel

- ใน route panel เดิม (ที่โผล่ตอน `showRoute`) เพิ่มปุ่ม **"🧠 Why this route?"** → กางส่วนขยายในตัว panel เดิม:
  - การ์ดราย segment: ชื่อ + แถบคะแนน fuzzy (สีไล่ danger→safe ตาม score) + reason (แสดง EN บรรทัดหลัก ตาม demo language)
  - บรรทัดสุดท้าย: rejected alternative พื้นแดงอ่อน
  - หัวข้อ: "Fuzzy Logic · profile: Wheelchair (manual) · route score 0.83"
- ข้อมูลจาก `EXPLAIN[user_id]`; ไม่มีข้อมูล → ไม่แสดงปุ่ม (graceful)

## 7. Demo Mode

- ปุ่ม **"▶ Demo"** ใน topbar (ข้าง Share)
- โครงสร้าง: `DEMO_SCRIPT = [ { caption, run: async () => {...} }, ... ]` + `runDemo()` เล่นตามคิว — แก้บท/เพิ่มฉากได้โดยแก้ array เดียว
- **Caption bar**: แถบ glass โทนเข้มกลางบนใต้ topbar ตัวหนังสือขาวใหญ่ (ELS ~16-18px) fade ระหว่างฉาก
- **เริ่ม demo**: snapshot สถานะ (tStep, visibility ทุก layer, baseMode, camera, selectedUser, forecast card เปิด/ปิด) — **จบหรือ abort คืนสถานะครบทุกตัว**
- **Abort**: กด Esc หรือ pointerdown ที่ไหนก็ได้ → หยุดทันที + คืนสถานะ + caption หาย
- 6 ฉาก (~75s รวม):

| # | ~วิ | Caption (EN) | การกระทำ |
|---|---|---|---|
| 1 | 8 | "Hat Yai, Thailand — 6 hours before flood peak" | jumpTo มุมสูง → flyTo เข้าเมือง, stepTo(4), basemap ดาวเทียม |
| 2 | 18 | "WE SAVE predicts the flood hour by hour — every building's risk, live" | เล่น step 5→14 (interval ~1.1s) ตึกเปลี่ยนสีเป็นคลื่น |
| 3 | 12 | "Getis-Ord Gi* hot spot analysis reveals where SOS calls intensify" | toggleBasemap→dark, เปิด hotspot layer, กล้องแพนช้า |
| 4 | 16 | "Khun Yai Somsri, 78, wheelchair — a route her body can actually take" | selectUser('user_001') (ตึกไฮไลต์+เส้นทาง) + เปิด Why-this-route panel |
| 5 | 12 | "XGBoost forecasts river levels 6 hours ahead — verified on holdout data" | เปิด forecast card, stepTo(10) ให้เส้นประเด่น |
| 6 | 9 | "Built for those left behind. WE SAVE." | ปิด panels, stepTo(LIVE), flyTo มุม HOME, จบ → คืนสถานะ |

- ระหว่าง demo ซ่อน cursor-interaction ไม่ต้อง (ผู้ชมยังเห็นเมาส์ได้) แต่ปุ่ม Demo เปลี่ยนเป็น "⏹ Stop"

## 8. Error Handling

- `FORECAST`/`EXPLAIN` เป็น `null` → ปุ่ม 📈 / ปุ่ม Why this route ไม่แสดง, Demo Mode **ข้ามฉาก 5 / ตัดการเปิด panel ในฉาก 4** โดยไม่ error
- `07` ถ้า import xgboost ไม่ได้ → `SystemExit("pip install xgboost")` ; ถ้าไม่มี `timeline_data.json` → บอกให้รัน 04 ก่อน
- `08` ถ้า road_scores.json ไม่มี → บอกให้รัน `02_fuzzy_routing.py` ก่อน; segment จับคู่ชื่อไม่ได้ → ใช้ค่า fallback + `matched:false` (ไม่ crash)
- Demo Mode abort กลางฉาก → `finally` คืนสถานะเสมอ (รวม interval/timer ทุกตัว)

## 9. Testing

- **pytest ใหม่** (`tests/test_forecast.py`, `tests/test_explanations.py`):
  - `make_features` ถูกต้องกับ series ที่รู้คำตอบ + คืน None เมื่อ t<6
  - dataset แยก train/holdout ราย event ไม่มี event ซ้ำสองฝั่ง
  - เทรนบน dataset จิ๋ว (n_events=20, n_estimators=20) แล้ว MAE(h1) < MAE ของ baseline "พยากรณ์=ค่าปัจจุบัน" (พิสูจน์ว่าโมเดลเรียนรู้จริง)
  - explanation generator: threshold ต่อ mobility ถูกต้อง, ทุก user มี segments ≥ 1 และ rejected ≥ 1, reason มีทั้ง en/th
  - embed: marker ใหม่ 2 ตัว inject/idempotent (ต่อยอด test_embed เดิม)
- **Browser smoke** (harness เดิม): เพิ่มเช็ค — เลือก user แล้ว `sel-building-3d` มี feature, เปิด forecast card แล้ว SVG มี path ≥ 2 เส้น, ปุ่ม demo มีอยู่, กด demo แล้ว caption โผล่ + Esc คืนสถานะ (เทียบ snapshot ก่อน/หลัง)

## 10. Acceptance Criteria

1. คลิกการ์ดคิว → กล้องบิน + ตึกของ user ไฮไลต์กระพริบสีน้ำเงิน + เส้นทางเริ่มจากตึก; เลือกคนอื่น/ปิด → ไฮไลต์ย้าย/หายถูกต้อง
2. `models/flood_xgb_h*.json` อยู่ใน repo + `forecast_data.json` มี MAE/R² holdout จริง; การ์ดกราฟแสดงเส้นจริง+เส้นประพยากรณ์ และขยับตาม slider; t<6 แสดงข้อความ warming up
3. ทุก user มี Why-this-route panel: segment ≥ 3 พร้อมตัวเลข slope/water/width + fuzzy score + rejected ≥ 1 — ตัวเลขตรงกับ `route_explanations.json`
4. Demo Mode เล่นจบ 6 ฉากใน 60–90 วิ; กด Esc กลางทาง → สถานะทุกอย่างกลับเหมือนก่อนกด (step, layers, basemap, camera, selection)
5. ถอด FORECAST/EXPLAIN เป็น null → dashboard ทำงานปกติ 0 console error, ปุ่มที่เกี่ยวหายไป, Demo Mode ยังเล่นได้โดยข้ามส่วนนั้น
6. pytest ทั้งหมดผ่าน (เดิม 25 + ใหม่ทั้งหมด); browser smoke 0 console errors
7. เปิดไฟล์เดียวจาก `file://` ยังใช้ได้ครบทุกฟีเจอร์ (ไม่มี network dependency ใหม่นอกจาก tiles เดิม)
