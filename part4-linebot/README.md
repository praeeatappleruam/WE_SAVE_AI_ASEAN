# Part 4 — Orca LINE Bot (น้องออร์ก้า 🐋)

LINE bot companion for elderly users and อสม. operators.

## Setup

```bash
npm install
cp .env.example .env
# Fill in LINE_CHANNEL_ACCESS_TOKEN and LINE_CHANNEL_SECRET
npm start

# Expose to internet:
ngrok http 3000
# Set webhook in LINE Console: https://your-ngrok-url/webhook
```

## What Orca does

**Normal mode:**
- Onboarding — collects name, mobility type, living situation
- Weekly check-in — 3 questions every Monday
- "route" → personalized safe route via Part 2 backend
- "sos" → triggers SOS to rescue dashboard

**Disaster mode (flood alert):**
- Push flood alert with offline route to all registered users
- SOS → GPS sent to rescue team + dashboard update

## Admin endpoints

```
GET  http://localhost:3000/               Health + session count
GET  http://localhost:3000/admin/sessions All registered users
POST http://localhost:3000/admin/flood-alert  Trigger broadcast
```

## Connects to

- Part 2 backend: `GET /api/route/{user_id}`, `POST /api/alert/sos`
- Part 3 dashboard: receives SOS signals in real time
