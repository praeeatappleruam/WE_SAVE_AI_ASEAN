/**
 * WE SAVE — Orca LINE Bot Server
 * ================================
 * น้องออร์ก้า — Elderly companion and disaster navigator
 *
 * Setup:
 *   1. cp .env.example .env
 *   2. Fill in LINE_CHANNEL_ACCESS_TOKEN and LINE_CHANNEL_SECRET
 *   3. npm install
 *   4. npm start
 *   5. Expose port 3000 with ngrok: ngrok http 3000
 *   6. Set webhook URL in LINE Developers Console:
 *      https://your-ngrok-url.ngrok.io/webhook
 */

require('dotenv').config();
const express = require('express');
const line    = require('@line/bot-sdk');
const { handleEvent, broadcastFloodAlert } = require('./handlers/messageHandler');
const { getAllSessions } = require('./utils/session');

const app  = express();
const PORT = process.env.PORT || 3000;

// ── LINE client config ────────────────────────────────────────
const lineConfig = {
  channelAccessToken: process.env.LINE_CHANNEL_ACCESS_TOKEN || 'DEMO_TOKEN',
  channelSecret:      process.env.LINE_CHANNEL_SECRET       || 'DEMO_SECRET',
};
const client = new line.messagingApi.MessagingApiClient(lineConfig);

// ── Middleware ────────────────────────────────────────────────
app.use('/webhook', line.middleware(lineConfig));
app.use(express.json());

// ── Webhook endpoint ──────────────────────────────────────────
app.post('/webhook', async (req, res) => {
  const events = req.body.events;
  if (!events || events.length === 0) {
    return res.status(200).send('OK');
  }
  try {
    await Promise.all(events.map(event => handleEvent(event, client)));
    res.status(200).send('OK');
  } catch (err) {
    console.error('Webhook error:', err);
    res.status(500).send('Error');
  }
});

// ── Health check ──────────────────────────────────────────────
app.get('/', (req, res) => {
  res.json({
    service: 'WE SAVE — Orca LINE Bot',
    mascot: 'น้องออร์ก้า 🐋',
    status: 'running',
    sessions: getAllSessions().length,
    registered: getAllSessions().filter(s => s.state === 'registered').length,
    webhook: `POST /webhook`,
    docs: {
      setup: 'See README.md',
      line_console: 'https://developers.line.biz/console/',
      ngrok: 'ngrok http 3000',
    },
  });
});

// ── Admin: trigger flood alert broadcast ─────────────────────
app.post('/admin/flood-alert', async (req, res) => {
  const { zone, lead_time_hours = 6, predicted_depth_cm = 40 } = req.body;

  // Demo users (in production: fetch from backend API)
  const demoUsers = [
    { line_user_id: null, name_en: 'Khun Yai Somsri Thongdi', mobility_type: 'wheelchair_manual' },
  ];

  const alertData = { zone, lead_time_hours, predicted_depth_cm };
  const results = await broadcastFloodAlert(client, demoUsers, alertData);

  res.json({
    message: 'Flood alert broadcast triggered',
    zone,
    lead_time_hours,
    results,
  });
});

// ── Admin: get all sessions ───────────────────────────────────
app.get('/admin/sessions', (req, res) => {
  res.json({
    total: getAllSessions().length,
    sessions: getAllSessions().map(s => ({
      lineUserId: s.lineUserId,
      state: s.state,
      name: s.profile?.name,
      mobility: s.profile?.mobility_type,
      createdAt: s.createdAt,
    })),
  });
});

// ── Admin: send test message ──────────────────────────────────
app.post('/admin/test-message', async (req, res) => {
  const { userId, type = 'welcome' } = req.body;
  if (!userId) return res.status(400).json({ error: 'userId required' });

  const msgs = require('./utils/messages');
  const msgMap = {
    welcome: msgs.welcome(),
    checkin: msgs.weeklyCheckin('Test User'),
    help: msgs.helpMenu(),
  };

  try {
    await client.pushMessage({ to: userId, messages: msgMap[type] || msgMap.welcome });
    res.json({ sent: true, type });
  } catch (err) {
    res.status(500).json({ error: err.message });
  }
});

// ── Start server ──────────────────────────────────────────────
app.listen(PORT, () => {
  console.log('');
  console.log('🐋 WE SAVE — Orca LINE Bot');
  console.log('═══════════════════════════════');
  console.log(`  Server:   http://localhost:${PORT}`);
  console.log(`  Webhook:  http://localhost:${PORT}/webhook`);
  console.log(`  Admin:    http://localhost:${PORT}/admin/sessions`);
  console.log('');
  console.log('  Next steps:');
  console.log('  1. Run: ngrok http ' + PORT);
  console.log('  2. Copy ngrok HTTPS URL');
  console.log('  3. Set webhook in LINE Console:');
  console.log('     https://your-ngrok-url/webhook');
  console.log('');

  if (!process.env.LINE_CHANNEL_ACCESS_TOKEN) {
    console.log('  ⚠️  No LINE credentials in .env');
    console.log('  Copy .env.example to .env and fill in values');
    console.log('');
  }
});

module.exports = app;
