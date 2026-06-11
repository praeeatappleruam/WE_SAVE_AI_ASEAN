# WE SAVE
### Waypoint Engine for Smart & Accessible Vulnerable Evacuation

> *"Built for those left behind — because a system that works for the most vulnerable, works for everyone."*

**Developed for:** ASEAN AI Hackathon 2026 — Track 02: Public Health & Telemedicine
**Pilot Area:** Hat Yai, Songkhla, Thailand
**Mascot:** น้องออร์ก้า (Orca) 🐋

---

## Table of Contents

1. [The Problem](#the-problem)
2. [Why Now](#why-now)
3. [Solution Overview](#solution-overview)
4. [Meet Orca — น้องออร์ก้า](#meet-orca)
5. [How It Works — 3 Core Functions](#how-it-works)
6. [Key Features](#key-features)
7. [Target Users](#target-users)
8. [Tech Stack](#tech-stack)
9. [Data Sources](#data-sources)
10. [System Architecture](#system-architecture)
11. [Offline-First Architecture](#offline-first-architecture)
12. [Peacetime Value](#peacetime-value)
13. [ASEAN Impact](#asean-impact)
14. [Ethical Considerations](#ethical-considerations)
15. [Competitive Landscape](#competitive-landscape)
16. [Known Limitations & Honest Gaps](#known-limitations--honest-gaps)
17. [Roadmap](#roadmap)
18. [Team](#team)

---

## The Problem

### ASEAN is the world's most disaster-prone region — and its most vulnerable people pay the highest price.

Every year, ASEAN bears **more than 50% of global disaster mortalities**. Floods account for **63% of all disaster events**, directly threatening **146 million people**. Yet when disasters strike, the systems meant to save lives were never built for the people who need them most.

---

### Pain Point 1 — Evacuation systems are designed for the able-bodied

When floodwaters inundated **Hat Yai Hospital in November 2025**, 50 ICU patients required emergency helicopter evacuation while rescue teams operating 20 helicopters and 200 boats still struggled to reach everyone in time. Medical staff could not reach emergency shifts. Thousands of elderly residents remained stranded — not because rescue was impossible, but because **no system could tell them which route their body could actually handle**.

Google Maps finds the shortest path. It does not know:
- Whether a sidewalk is wide enough for a wheelchair (≥0.9m required)
- Whether a slope is too steep for someone with a cane (≤5% gradient required)
- Whether water is already 15cm deep — enough to stop an electric wheelchair entirely
- Whether the person at this address is 78 years old, lives alone, and has no one to call

---

### Pain Point 2 — 60.9% of elderly refuse to evacuate

Research on Thai flood-affected communities found that **60.9% of elderly residents refused to evacuate** and chose to remain in flood zones. This is not stubbornness — it is a rational response to a broken system:

- No tool shows them a route *their body* can navigate
- No system tells them exactly where they are going and whether it is safe for them
- Generic alerts give no personalized guidance — only "evacuate now"
- Without confidence that the route is doable, staying home feels safer than leaving

When people cannot trust that they can get there safely, they stay. And they die.

---

### Pain Point 3 — Persons with disabilities die at 2–4× the general rate

Each disability type faces a distinct barrier that standard evacuation completely ignores:

| Disability Type | What Standard Systems Miss | Consequence |
|---|---|---|
| Mobility (wheelchair/cane) | Slope %, sidewalk width, water depth, obstruction barriers | Cannot navigate flooded terrain |
| Hearing impairment | All warnings are audio-based | No alert reaches them |
| Visual impairment | All navigation is map-based | Landmarks disappear in flood |
| Intellectual/psychosocial | Complex instructions cause panic | Wrong direction or no movement |
| Chronic illness | Nearest operational clinic unknown | Treatment interrupted = life-threatening |

There is no pre-registered database connecting disability profiles to rescue systems. Responders arrive blind — not knowing who needs what, or where.

---

### Pain Point 4 — Rescue teams work blind

During the Hat Yai floods, volunteer teams reported piecing together information from fragmented social media posts and community chat groups. There was **no unified platform** showing:
- Who is stranded, where, and how critical their condition is
- Which route a stretcher, ambulance, or boat can physically pass through
- What equipment each stranded person needs

This information gap costs lives. Responders with full effort and good intentions cannot work efficiently without it.

---

### Pain Point 5 — Every disaster starts from zero

Floods recur in the same areas every monsoon season. Yet data from each event — which routes held, which failed, who was stranded and where — is not systematically captured. **Every disaster is treated as a new problem.** WE SAVE breaks this cycle.

---

## Why Now

Three forces are converging that make this the most urgent moment to act:

**1. Demographic shift**
ASEAN's elderly population will grow from 77.4 million (2020) to **173 million by 2050**. The most vulnerable population is expanding faster than disaster preparedness infrastructure can keep up.

**2. Climate acceleration**
Asia is warming at **2× the global average**. Monsoon seasons are longer and more intense. In 2025, Typhoon Senyar became the first cyclone to form in the Strait of Malacca in 135 years. Events once considered rare are becoming annual.

**3. Technology and data readiness**
Three tools are now available together that were not previously:
- **QGIS** — free, open-source geospatial platform that processes Thai terrain contour data and links directly to Google Maps, with an active Thai community (QGIS Thailand Community, Facebook) and practical tutorials (YouTube: TI34 channel)
- **GISDRA** — Thailand's official government satellite flood monitoring, updated every morning and afternoon during flood events, including flood obstruction and barrier data for routing
- **AlphaEarth Foundations** (Google DeepMind, July 2025) — satellite embeddings covering ASEAN from 2017–present, enabling historical flood pattern analysis at 10-meter resolution via Google Earth Engine at no cost

Together, these eliminate the terrain data barrier that previously made personalized vulnerable-group routing impossible to build without expensive surveys.

---

## Solution Overview

**WE SAVE** is an AI-powered evacuation routing system that calculates personalized, safe evacuation paths for vulnerable groups — using the specific person's physical capabilities, not a generic population average.

It operates across three phases:

| Phase | What WE SAVE Does |
|---|---|
| **Before disaster** | Builds terrain baselines, maintains vulnerable registry, calibrates flood models |
| **During disaster** | Predicts flood zones, delivers personalized routes, coordinates rescue |
| **After disaster** | Assesses damage, updates maps, generates policy evidence |

Between disasters, it serves as a **daily accessible navigation tool and health monitoring system** through Orca — so users are already familiar with the system before they need it most.

---

## Meet Orca — น้องออร์ก้า 🐋

Orca is WE SAVE's LINE bot companion — the face that elderly users and อสม. interact with every day. Named after the orca whale, Orca is designed to feel like a trusted grandchild: warm, patient, smart, and always there when it matters.

---

### The Character

Orca is a **cute, gender-neutral 3D mascot** — approximately 14 years old in appearance, with soft androgynous features, large warm eyes, and short fluffy dark hair. The expression is kind, approachable, and emotionally comforting — like a caring grandchild who also happens to know the safest route out of a flood.

**Visual design:** Orca wears a pastel blue orca hoodie with tiny whale fins on the hood, an oversized jacket, utility belt, navigation pouch, and sporty sneakers. The design language is soft, rounded, and cozy — Pixar meets modern Asian mobile game aesthetics.

**Color palette:** Pastel blue · Navy blue · White · Soft gray · Silver accents

**Personality:**
- Warm, caring, and emotionally reassuring
- Smart navigation assistant — calm under pressure
- Friendly and playful, but gentle and patient
- Never overwhelming, never demanding
- Trustworthy companion for seniors

---

### Orca's Two Modes

Orca runs as a single LINE bot with two distinct views — one for elderly users, one for อสม. operators.

---

#### 🐋 User Mode — What elderly users experience

**Step 1 — Onboarding (one time only)**

Orca collects the minimum data needed, one question at a time — never all at once:

```
Orca: "สวัสดีครับ ผมชื่อออร์ก้า 🐋
      ขอรู้จักคุณหน่อยได้ไหมครับ?
      ชื่อ-นามสกุลคุณคืออะไรครับ?"
→ ชื่อ นามสกุล

Orca: "มีโรคประจำตัวไหมครับ?
      (เช่น เบาหวาน ความดัน หัวใจ)
      ถ้าไม่มีพิมพ์ว่า 'ไม่มี' ได้เลย"
→ โรคประจำตัว

Orca: "ปกติเดินเหินด้วยตัวเองได้สะดวกไหมครับ?"
      [ เดินได้ปกติ ]  [ ใช้ไม้เท้า ]  [ ใช้วีลแชร์ ]
→ mobility type → Confidence Level in Fuzzy Logic

Orca: "มีคนอยู่ด้วยที่บ้านไหมครับ?"
      [ มีคนอยู่ด้วย ]  [ อยู่คนเดียว ]
→ living situation → vulnerability score

Orca: "ถ้าเกิดเหตุฉุกเฉิน มีเบอร์ใครให้ติดต่อได้บ้างครับ?
      (ไม่บังคับ กด 'ข้าม' ได้เลย)"
→ emergency contact (optional)

Orca: "ขอบคุณครับ ข้อมูลครบแล้ว 🎉
      ผมจะเช็คทุกสัปดาห์นะครับ"
```

**Step 2 — Weekly Health Check-in (3 questions, once per week)**

Every Monday (or user-chosen day), Orca sends a short check-in. Quick tap to answer — no typing required.

```
Orca: "สวัสดีครับคุณ [ชื่อ] 🐋 สัปดาห์นี้เป็นยังไงบ้างครับ?"

1. "สุขภาพโดยรวมสัปดาห์นี้?"
   [ ดีมาก ] [ ปกติ ] [ ไม่ค่อยดี ]

2. "มีอาการผิดปกติที่น่าเป็นห่วงไหมครับ?"
   [ ไม่มี ] [ มี — ระบุ ]

3. "เดินเหินสัปดาห์นี้สะดวกดีไหม?"
   [ ปกติ ] [ แย่ลงนิดหน่อย ] [ ยากขึ้นมาก ]
```

| Response | What Orca does |
|---|---|
| All good | Records quietly — no further action |
| "ไม่ค่อยดี" or "มีอาการ" | Asks 1 follow-up, flags to อสม. dashboard |
| No response within 48 hours | Auto-notifies อสม. with user name and zone |
| "เดินยากขึ้นมาก" 2 weeks in a row | Auto-updates Confidence Level → improves routing accuracy |

---

#### 👩‍⚕️ อสม. Control Mode — What อสม. operators see

อสม. use the same LINE interface but access a management layer:

- **Weekly summary** — who responded, who didn't, who flagged
- **Auto-alerts** — triggered when users miss check-in or report symptoms
- **Registry management** — add new users via Orca's conversational flow
- **Infrastructure reporting** — report broken sidewalks → auto-updates terrain map
- **Pre-season registry check** — verify all entries are current before monsoon season

```
สรุปสัปดาห์นี้ — พื้นที่ของคุณ
✅ ตอบ check-in: 8/10 คน
⚠️ ยังไม่ตอบ: คุณยายสมศรี, นายประยงค์
🔴 มีอาการน่าเป็นห่วง: 1 คน → [ดูรายละเอียด]
```

---

### When Disaster Strikes — Orca Switches Automatically

The same Orca that asks "สบายดีไหม?" every week becomes the evacuation guide the moment a flood alert triggers:

**For elderly users:**
> *"คุณ [ชื่อ] ครับ คาดว่าน้ำจะถึงบ้านคุณในอีก 6 ชั่วโมง เส้นทางที่ปลอดภัยสำหรับคุณพร้อมแล้วครับ"*
→ Offline route package delivered immediately via LINE

**For อสม.:**
> Health dashboard switches to rescue coordination view — priority queue of who needs help, which routes are accessible, who has not responded

The familiarity built through weekly check-ins means elderly users **already trust Orca before the emergency happens** — directly addressing the 60.9% refusal rate. They are not being guided by a stranger. They are being guided by a companion they know.

---

### Data Collected by Orca

| Field | Type | Required | Used For |
|---|---|---|---|
| ชื่อ นามสกุล | Standard | ✅ | Personalization |
| โรคประจำตัว | Standard | ✅ | Vulnerability score |
| Mobility type | Standard | ✅ | Fuzzy Logic Confidence Level + route parameters |
| ที่อยู่ / zone | Sensitive | ✅ | Route calculation + registry mapping |
| มีคนอยู่ด้วยไหม | Sensitive | ✅ | Vulnerability score (alone = higher priority) |
| ผู้ดูแล contact | Sensitive | Optional | Emergency contact fallback |

All sensitive data stored under PDPA-compliant framework, encrypted at rest (AES-256), accessible only to อสม. within the same subdistrict.

---

## How It Works — 3 Core Functions

### Function 1 — รู้ก่อน (Know Before)
**Predict & Alert**

The flood risk classifier combines three data sources:
- **ThaiWater API** — hourly river water level readings
- **Open-Meteo** — weather forecast and rainfall prediction
- **GISDRA flood zones** — official government satellite data, updated every morning and afternoon during flood events
- **AlphaEarth historical embeddings** — flood patterns 2017–present for training context

This combination predicts which zones will be affected and calculates **personalized lead times** based on mobility profile:
- Wheelchair users: 2+ hours required
- Ambulatory elderly: 1.5+ hours required

A personalized alert is sent via LINE with the user's pre-calculated safe route and an offline package — **downloaded to their device while internet is still available**.

---

### Function 2 — ออกได้ (Can Leave)
**Route & Calculate**

The Fuzzy Logic routing engine combines two inputs:

**Input A — Mobility Profile (from Orca registry)**
- Confidence Level (0–10, from onboarding + weekly check-in updates)
- Mobility type: walking / cane / wheelchair (manual or electric)
- Medical conditions

**Input B — Terrain & Hazard Conditions**
- Road slope % — from QGIS-processed Thailand contour line data
- Sidewalk width — from crowdsourced reports via อสม. and users
- Water level — from ThaiWater hourly readings
- Flood obstruction status — from GISDRA barrier/obstruction layer *(new parameter added per mentor feedback)*

The engine does not find the shortest path. It finds the **safest path for this specific person** — reasoning across degrees of risk that binary algorithms cannot handle.

**Hybrid route scoring:**
```
Final Route Score =
  0.40 × Fuzzy Logic score (terrain × hazard × mobility)
+ 0.35 × Collaborative Filter (similar persona success rate)  [Phase 2]
+ 0.15 × Historical completion rate
+ 0.10 × Recency weight
```

---

### Function 3 — ถึงได้ (Can Arrive)
**Rescue & Coordinate**

The Emergency Mapping dashboard gives rescue teams a real-time operational picture:

- **Priority rescue queue** — ranked by vulnerability score (age + mobility type + medical conditions + water proximity + living alone)
- **Stranded person locations** — auto-populated from registry + SOS signals, with mobility profile so teams know what equipment to bring
- **Shelter compatibility** — not just "nearest shelter" but "shelter with wheelchair access and remaining capacity"
- **Accessible responder routes** — paths a boat or stretcher team can physically navigate given current water and obstruction data

---

## Key Features

> **MVP Scope:** Features marked ✅ are in Phase 1. Features marked 🔵 are Phase 2.

### Before Disaster

| Feature | Scope | Description |
|---|---|---|
| Terrain Baseline Mapping | ✅ | QGIS processes Thailand contour line data (provided by สวทช. mentor) to extract slope per road segment. Combined with GISDRA obstruction layer and OSM road network for Hat Yai pilot area. |
| Vulnerable Population Registry | ✅ | Built via LINE self-registration facilitated by อสม. Data includes mobility type, health conditions, living situation, and optional emergency contact. |
| Historical Flood Pattern Analysis | ✅ | AlphaEarth temporal embeddings (2017–2025) + GISDRA historical records identify which zones flood first and which routes fail — training data for flood classifier. |
| Fuzzy Logic Parameter Calibration | ✅ | Membership functions for slope, width, water level, and obstruction status tuned to Hat Yai terrain and validated with community health volunteers. |

### During Disaster

| Feature | Scope | Description |
|---|---|---|
| Predictive Flood Alert | ✅ | Flood classifier predicts impact 6–12h ahead using ThaiWater + Open-Meteo + GISDRA + AlphaEarth history. Sends personalized lead time per mobility profile. |
| Offline Route Package | ✅ | Auto-pushed via LINE when alert triggers. Stores top 3 routes + shelter + emergency contacts in LIFF local storage. Works with zero connectivity. |
| Personalized Safe Route | ✅ | Fuzzy Logic calculates safest path per user using slope (QGIS), water level (ThaiWater), obstruction status (GISDRA), and mobility profile (Orca registry). |
| Hazard Layer Integration | ✅ | ThaiWater hourly + GISDRA AM/PM official flood updates overlaid on routing graph to dynamically block affected segments. No real-time claim — official government update cadence. |
| Emergency Mapping Dashboard | ✅ | Real-time map for rescue teams showing stranded persons, vulnerability-ranked priority queue, and accessible responder routes. |
| SOS One-tap | ✅ | Single button sends GPS + mobility profile to nearest rescue team. GPS unlocked only on user tap (consent-first). |
| Buddy Matching | 🔵 | KNN matches vulnerable user with nearest available volunteer by proximity and capacity. Requires sufficient registered volunteers — Phase 2. |

### After Disaster

| Feature | Scope | Description |
|---|---|---|
| Post-flood Damage Assessment | ✅ | Compare AlphaEarth embeddings before/after flood to detect infrastructure damage and route changes. |
| Infrastructure Repair Prioritization | ✅ | Rank repair queue by vulnerable user density on each affected route — evidence for local government budget allocation. |
| Evacuation Performance Analytics | ✅ | Analyze which routes succeeded or failed, where bottlenecks occurred — feeds back into model for next event. |
| Baseline Map Update | ✅ | Incorporate post-disaster terrain changes and crowdsourced reports into QGIS baseline. |
| Policy Report Generation | 🔵 | Structured evidence reports for local government and ASEAN policy makers. Phase 2 when sufficient data accumulates. |

---

## Target Users

### MVP — Phase 1

| User | What They Need | How WE SAVE Helps |
|---|---|---|
| Elderly (60+) | Confidence they can evacuate safely | Personalized route from Orca + offline package |
| Wheelchair users | Accessible route with correct width and slope | QGIS slope data + GISDRA obstruction in Fuzzy Logic |
| Visually impaired | Audio navigation without visual landmarks | Turn-by-turn audio output via LINE TTS |
| Hearing impaired | Visual alerts, not audio sirens | LINE push notification with visual UI |
| Rescue teams / อปพร. | Who needs help, where, how to get there | Emergency dashboard + vulnerability priority queue |
| อสม. | Registry management + community monitoring | Orca control mode + weekly summary |

### Phase 2 — Extension

| User | Addition Needed |
|---|---|
| Hospital patients (ICU/bedridden) | Hospital-to-hospital routing + receiving capacity |
| Chronic illness patients | Operational clinic/dialysis center layer |
| Medical staff | Vehicle-type routing to reach hospital |
| Local government | Policy report dashboard |

---

## Tech Stack

### Data Layer

| Component | Technology | Role |
|---|---|---|
| Terrain baseline | QGIS + Thailand contour line data | Primary slope extraction per road segment — practical, free, Thai community support |
| Flood zones + obstruction | GISDRA (official government) | Flood extent + barrier data, updated AM/PM during events |
| Road network | OpenStreetMap (ODbL) | Routing graph, POIs, building footprints |
| Water levels | ThaiWater API | Hourly river level readings |
| Weather forecast | Open-Meteo API | Rainfall + temperature forecast |
| Historical flood patterns | AlphaEarth Foundations via Google Earth Engine | Temporal embeddings 2017–present for classifier training and post-disaster comparison |

### AI / ML Layer

| Component | Framework | Role |
|---|---|---|
| Routing Engine | Fuzzy Logic (scikit-fuzzy) | Personalized route safety scoring — handles degrees of risk, not binary pass/fail |
| Graph Routing | OpenRouteService (wheelchair profile) | Base path calculation on road network with accessibility constraints |
| Flood Risk Classifier | XGBoost | Predicts flood impact zone 6–12h ahead from water level + weather + history |
| Vulnerability Scoring | Random Forest (scikit-learn) | Ranks stranded individuals by rescue urgency |
| Buddy Matching | KNN (scikit-learn) | Proximity-based volunteer matching [Phase 2] |
| Collaborative Filter | KNN persona similarity | Route confidence from similar user success rates [Phase 2] |

### Backend Layer

| Component | Technology | Role |
|---|---|---|
| API Framework | FastAPI (Python) | Core REST API |
| Geospatial Database | PostgreSQL + PostGIS | Terrain data, registry, spatial queries |
| Cache | Redis | Hazard data and route score caching |
| Task Queue | Celery | Async AlphaEarth processing and batch alert delivery |

### Frontend Layer

| Component | Technology | Role |
|---|---|---|
| Orca — User | LINE Messaging API + LIFF | Onboarding, weekly check-in, disaster alerts, offline package |
| Orca — อสม. Control | LINE Messaging API | Registry management, weekly summary, alert notifications |
| Offline Mode | PWA Service Worker + Local Storage | Pre-download routes before internet fails |
| SMS Fallback | DTAC / True Business SMS API | Critical info delivery for feature phone users [Phase 2] |
| Rescue Dashboard | React + Leaflet.js | Emergency command center map for rescue teams |
| Audio Navigation | LINE TTS / Google TTS offline | Turn-by-turn audio for visually impaired |

---

## Data Sources

### Layer 1 — Flood & Weather (Ready ✅)

| Dataset | Source | Frequency | Notes |
|---|---|---|---|
| River water level | ThaiWater.net API | Every 60 min | REST API, free, JSON |
| Reservoir level | RID API `app.rid.go.th` | Variable | HTTP GET, free |
| Weather + rainfall | Open-Meteo `api.open-meteo.com` | Every 1–6h | No API key required |
| Thai weather | กรมอุตุนิยมวิทยา `tmd.go.th` | Daily | JSON API |
| **Official flood zones + obstruction** | **GISDRA** | **AM/PM during events** | **Primary official government source — not "slow", this is the standard update cadence** |
| UN flood monitoring | UNOSAT + UN Thailand | Event-based | Dashboard + download |

### Layer 2 — Terrain & Geography (Partially Ready ⚠️)

| Dataset | Source | Status | Notes |
|---|---|---|---|
| **Thailand contour lines** | **สวทช. mentor (to be provided)** | **⚠️ Pending receipt** | **Primary slope data for QGIS processing — large file** |
| QGIS processing | QGIS Thailand Community (Facebook) + TI34 (YouTube) | ✅ Free | Primary terrain processing platform — links Google Maps |
| Road network | OpenStreetMap | ✅ Free | Overpass API |
| Historical flood analysis | AlphaEarth via GEE `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` | ✅ Free non-commercial | 64-band embeddings — secondary layer for historical analysis only |
| Regional elevation | SRTM DEM via GEE | ✅ Free | 30m resolution — too coarse for road-level routing, use for regional context only |

> **Note:** Sidewalk-level width data does not exist in any open Thai dataset. MVP bootstraps this via อสม. crowdsourced reports.

### Layer 3 — Vulnerable Population (Partial ⚠️)

| Dataset | Source | Status |
|---|---|---|
| **Self-registration via Orca** | **LINE LIFF (built by WE SAVE)** | **✅ Primary source for MVP** |
| อสม. coordinator locations | `data.go.th` | ✅ Province-level CSV, no MOU |
| Bangkok disability data | `data.go.th` | ✅ Bangkok only |
| National disability registry | กรมส่งเสริมคนพิการ `dep.go.th` | ⚠️ Formal request required |
| รพ.สต. health records | Ministry of Public Health | ❌ MOU required — 6–12 months |
| Hospital ICU capacity | Individual HIS | ❌ No unified API — per-hospital partnership |

### Layer 4 — Training Data (Ready ✅)

| Dataset | Source |
|---|---|
| Historical disasters | EM-DAT `emdat.be` — free research registration |
| ASEAN humanitarian data | HDX `data.humdata.org/group/tha` — 133 Thai datasets |
| Thai flood data | `data.go.th` flood dataset collection |

---

## System Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                        DATA LAYER                            │
│                                                              │
│  QGIS + TH Contour  │  GISDRA  │  ThaiWater  │  Open-Meteo │
│  (terrain/slope)    │(flood+   │ (water lvl) │  (weather)  │
│                     │ barrier) │             │             │
│  OpenStreetMap      │  AlphaEarth (historical flood only)  │
│  (road network)     │  via Google Earth Engine             │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│                      AI / ML LAYER                           │
│                                                              │
│  Fuzzy Logic Engine          XGBoost Flood Classifier        │
│  ├─ slope (QGIS)             ├─ ThaiWater levels             │
│  ├─ water level              ├─ Open-Meteo forecast          │
│  ├─ obstruction (GISDRA) ←NEW├─ AlphaEarth history           │
│  ├─ sidewalk width           └─ Output: zone risk 6–12h      │
│  └─ mobility profile                                         │
│                                                              │
│  Random Forest               OpenRouteService                │
│  Vulnerability Scoring       Wheelchair Profile Routing       │
└─────────────────────────────┬────────────────────────────────┘
                              │
┌─────────────────────────────▼────────────────────────────────┐
│                     BACKEND LAYER                            │
│         FastAPI  │  PostgreSQL + PostGIS  │  Redis           │
│                  Celery (async batch jobs)                   │
└──────┬───────────────────┬──────────────────────┬────────────┘
       │                   │                      │
       ▼                   ▼                      ▼
┌─────────────┐   ┌────────────────┐   ┌──────────────────────┐
│ CONNECTIVITY│   │  Orca อสม.     │   │  Rescue Dashboard    │
│   STACK     │   │  Control Panel │   │  React + Leaflet.js  │
│             │   │  LINE API      │   │  (Command Center)    │
│ [Online]    │   └────────────────┘   └──────────────────────┘
│ LINE LIFF   │
│             │
│ [Weak]      │
│ PWA Cache   │
│             │
│ [Offline]   │
│ Local JSON  │ ← pre-downloaded 6–12h before flood
│             │
│ [No phone]  │
│ SMS         │ ← Phase 2
└─────────────┘
```

---

## Offline-First Architecture

Internet fails exactly when WE SAVE is needed most. The system is designed around this with a **4-tier connectivity stack**:

| Scenario | Mode | Technology | Internet? |
|---|---|---|---|
| Normal | Online routing | LINE LIFF + FastAPI | ✅ Yes |
| Weak signal | PWA cache | Service Worker | ⚡ Minimal |
| No internet | Offline package | Pre-downloaded JSON | ❌ No |
| No smartphone | SMS fallback | Cell network | ❌ No [Phase 2] |

**How the offline package works:**

When the flood classifier predicts impact 6–12 hours ahead, WE SAVE auto-pushes an offline package to every registered user in the affected zone — **while internet is still available**:

```
offline_package_userXXX.json
├── routes[]
│   ├── route_1  — primary (step-by-step Thai text)
│   ├── route_2  — alternative if route_1 is blocked
│   └── route_3  — worst-case fallback
├── shelters[]   — name, address, accessibility info
├── buddy        — name, phone number [Phase 2]
├── emergency[]  — อปพร., rescue, อสม. local numbers
└── timestamp    — calculated at, so user knows data freshness
```

When LINE LIFF opens with no internet, it immediately shows the pre-downloaded package. No interaction required. No server call needed.

---

## Peacetime Value

WE SAVE is not a dormant disaster app. Every interaction between disasters makes the system more accurate and more trusted when crisis arrives.

**The flywheel:**
```
Weekly check-ins update mobility profile
        ↓
Routing accuracy improves for each user
        ↓
อสม. infrastructure reports update terrain map
        ↓
QGIS baseline gets more accurate over time
        ↓
When flood comes — system is ready from second one
```

**Peacetime activities and what they feed:**

| Activity | Who Does It | Feeds Into |
|---|---|---|
| Weekly health check-in | Elderly users via Orca | Registry freshness + Confidence Level updates |
| Infrastructure reporting | อสม. via Orca | QGIS terrain baseline |
| Pre-season registry check | อสม. via Orca | Registry accuracy before monsoon |
| Route evacuation review (monthly) | Elderly via Orca | Familiarity → reduces refusal rate |

**The result:** When disaster strikes, WE SAVE is ready immediately — because the data was maintained every day in between.

---

## ASEAN Impact

WE SAVE is built entirely on open data available across ASEAN — QGIS, OpenStreetMap, AlphaEarth, and weather APIs cover every country. LINE dominates in Thailand, Myanmar, Cambodia, and Vietnam. Scaling does not require rebuilding from scratch.

| Country | Primary Hazard | Elderly Population | WE SAVE Readiness |
|---|---|---|---|
| Thailand | Floods (annual) | 13.5M | High — อสม. network, GISDRA, QGIS Thai community |
| Philippines | Typhoons (20+/year) | 8M+ | High — OSM coverage, LINE usage |
| Vietnam | Floods + storms | 11M | High — LINE dominant |
| Indonesia | Floods + earthquakes | 28M | Medium — registry partnership needed |
| Myanmar | Floods + cyclones | 4M | Medium — LINE dominant |
| Cambodia | Mekong floods | 1.2M | Medium — expanding smartphone access |

**Regional impact potential:**
- Serve **173 million elderly ASEAN residents** by 2050
- Reduce the **2–4× disaster mortality gap** for persons with disabilities
- Generate infrastructure evidence for governments that currently spend billions on post-disaster reconstruction without knowing which routes matter most to vulnerable users

---

## Ethical Considerations

### Privacy — Vulnerable Registry

Registry holds sensitive personal data (disability type, location zone, health conditions).

**Mitigation:**
- AES-256 encryption at rest, TLS 1.2+ in transit
- Role-based access: อสม. sees own subdistrict only; rescue teams see anonymized profile ("Zone 4B, wheelchair user") — never name or exact address
- Minimum data only: zone (not GPS), mobility type, emergency contact — no medical records
- PDPA compliance: explicit consent, stated purpose, right to edit/delete, 72-hour breach notification
- Disability data requires double opt-in as PDPA sensitive category

### GPS Tension — SOS vs Privacy

SOS one-tap requires exact GPS, but registry stores only zone. These conflict.

**Resolution:** GPS is unlocked **only when user taps SOS** — user-triggered consent, not passive tracking. Pre-authorized opt-in in registration form clearly states this.

### Algorithmic Bias

Rural areas with fewer ThaiWater sensors may be underweighted in flood prediction.

**Mitigation:** GISDRA satellite coverage is uniform regardless of ground sensor density. Model performance reviewed after each flood event against actual outcomes.

### False Alert Fatigue

Frequent false alerts cause users to ignore real warnings.

**Mitigation:** Alerts framed as risk levels ("พื้นที่เสี่ยงสูง") not certainties. Confidence threshold adjustable. Community feedback allows users to confirm or dismiss, improving local calibration over time.

### Digital Divide

Elderly users with low digital literacy cannot use the system independently.

**Mitigation:** อสม. acts as trusted intermediary — receives alerts and facilitates on behalf of users. LINE requires no new app. Audio navigation available. Offline package requires zero interaction once downloaded.

---

## Competitive Landscape

| Solution | What It Does Well | What It Misses | WE SAVE's Difference |
|---|---|---|---|
| Google Maps | General navigation | No flood data, no disability routing, no vulnerability profiles | Routes for this specific body |
| Google Flood Hub | Flood zone forecasting | No routing, no person-level guidance — tells you *when*, not *how* | Personalized route delivery |
| GISDRA | Official Thai flood zones (used by WE SAVE) | No routing capability, no vulnerable registry | WE SAVE builds routing on top |
| FEMA / Perimeter (US) | Responder coordination | No ASEAN context, no disability routing, no Thai language | Built for ASEAN vulnerable groups |
| Japan Individual Evacuation Plans | Disability-aware planning | Paper-based, not digital, not scalable | Digital, AI-powered, real-time delivery |

**What WE SAVE knows that others don't:**
- 60.9% of Thai elderly refuse to evacuate — and why
- อสม. networks already hold the data — no new collection required for pilot
- GISDRA obstruction data is a routing input no existing system uses
- QGIS + Thai contour data solves the terrain problem without expensive surveys
- LINE is the right channel — elderly ASEAN users already use it daily
- Fuzzy Logic handles the ambiguity of "can this specific body use this route" better than any binary algorithm

---

## Known Limitations & Honest Gaps

| Feature | MVP Reality |
|---|---|
| Wheelchair routing (slope/width) | ⚠️ Slope from QGIS — pending Thailand contour file from mentor. Sidewalk width via crowdsource only — no open dataset exists for Thailand. |
| Flood prediction 6–12h | ✅ Achievable with ThaiWater + Open-Meteo + GISDRA + AlphaEarth history |
| Vulnerable registry | ⚠️ Self-registration via Orca as primary. National disability registry requires formal application. รพ.สต. health records require MOU (6–12 months). |
| Hospital network status | ❌ No unified API. Requires manual partnership per hospital — Phase 2. |
| Offline route via LINE | ✅ Achievable once route data is computed |
| GISDRA obstruction data | ⚠️ Data confirmed available — integration pipeline needs to be built |
| Collaborative Filter | ⚠️ Requires sufficient accumulated user data. Not functional at MVP scale — Phase 2. |
| SMS fallback | ⚠️ Requires paid SMS gateway agreement — Phase 2. |
| Buddy matching | ⚠️ Requires sufficient registered volunteers in area — Phase 2. |

---

## Roadmap

### Phase 1 — MVP (Hackathon Demo)
- Fuzzy Logic routing engine: slope (QGIS) + water level + obstruction (GISDRA) + mobility profile
- Thailand contour line data processed in QGIS for Hat Yai pilot area
- GISDRA obstruction layer integrated as routing constraint
- Flood risk classifier: ThaiWater + Open-Meteo + AlphaEarth historical
- Vulnerable registry via Orca LINE onboarding (facilitated by อสม.)
- Offline route package: pre-pushed before internet fails
- Emergency Mapping dashboard with vulnerability priority queue
- Orca weekly check-in: 3 questions, อสม. summary, auto-alerts
- Infrastructure crowdsource reporting via Orca อสม. mode

### Phase 2 — Extension
- Sidewalk width data: field survey + continued crowdsourcing in Hat Yai
- Hospital routing via direct partnership with Hat Yai Hospital
- Collaborative Filter: persona-based route confidence (requires data accumulation)
- Buddy matching via KNN with user-triggered GPS consent
- SMS fallback via DTAC / True Business SMS gateway
- Policy report dashboard for local government

### Phase 3 — ASEAN Scale
- Multi-language: Thai, Burmese, Khmer, Vietnamese, Bahasa Indonesia
- Multi-hazard: typhoon, earthquake, heatwave (same engine, different hazard inputs)
- AHA Centre integration (ASEAN Coordinating Centre for Humanitarian Assistance)
- National disability registry partnership (formal government MOU)

---

## Team

**Pichaporn Ruamkonthong (Prae)**
B.Sc. Statistics — Information Technology for Business, Chulalongkorn University

**AI Engineering:** Supervised fine-tuning of language models · Computer vision (YOLOv8, YOLOv12) · Time-series forecasting (LSTM, Prophet, ARIMA) · XGBoost gradient boosting · RAG multi-agent systems · Vector similarity search · Reinforcement learning

**Experience:** AI Engineer Intern — AltoTech Global · Data Science Intern — Reckitt Benckiser · Ranked 15th nationally, ICPC competitive programming

**Awards:** Winner — CBS Financial Solution Challenge (UOB) · Winner — CAI Camp Gen 6 (CP All) · Finalist — KBTG × Samsung Cybersecurity Hackathon · Honorable Mention — Thaivivat Innovation Camp 2025

---

## Resources

- **QGIS Thailand Community:** Facebook group — practical Thai terrain and flood simulation examples
- **YouTube TI34:** QGIS tutorials for Thai terrain and flood modeling
- **Thailand contour line data:** Provided by สวทช. mentor (pending file transfer)
- **GISDRA:** `gistda.or.th` — official flood zone and obstruction data
- **ThaiWater:** `thaiwater.net` — standard API, free, hourly water levels
- **AlphaEarth GEE:** `GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL` via `earthengine.google.com`
- **OpenRouteService:** `openrouteservice.org` — wheelchair routing profile, free API
- **HDX Thailand:** `data.humdata.org/group/tha` — 133 humanitarian datasets

---

*"A system that works for the most vulnerable works for everyone — because the curb cut was built for wheelchairs, but it serves us all."*
