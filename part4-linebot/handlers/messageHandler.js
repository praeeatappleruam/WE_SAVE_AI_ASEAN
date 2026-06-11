/**
 * WE SAVE — Main Message Handler
 * Routes all incoming LINE events to the correct response.
 */

const messages = require('../utils/messages');
const { SessionState, getSession, updateSession, updateProfile, isRegistered } = require('../utils/session');
const backend = require('../utils/backendApi');

/**
 * Handle all incoming LINE events.
 * @param {Object} event - LINE webhook event
 * @param {Object} client - LINE bot client
 */
async function handleEvent(event, client) {
  const { type, source, replyToken } = event;
  const lineUserId = source.userId;

  const reply = (msgs) => client.replyMessage({ replyToken, messages: msgs });
  const push  = (msgs) => client.pushMessage({ to: lineUserId, messages: msgs });

  try {
    // ── FOLLOW (user adds bot) ──────────────────────────────
    if (type === 'follow') {
      updateSession(lineUserId, { state: SessionState.NEW });
      return reply(messages.welcome());
    }

    // ── TEXT MESSAGE ────────────────────────────────────────
    if (type === 'message' && event.message.type === 'text') {
      return handleText(event, lineUserId, reply, client);
    }

    // ── POSTBACK (button taps) ──────────────────────────────
    if (type === 'postback') {
      return handlePostback(event, lineUserId, reply, client);
    }

  } catch (err) {
    console.error('handleEvent error:', err);
    return reply([{ type: 'text', text: '🐋 Sorry, something went wrong. Please try again.' }]);
  }
}

// ── TEXT HANDLER ─────────────────────────────────────────────
async function handleText(event, lineUserId, reply, client) {
  const text = event.message.text.toLowerCase().trim();
  const session = getSession(lineUserId);

  // During onboarding — capture name
  if (session.state === SessionState.ONBOARDING_NAME) {
    updateProfile(lineUserId, { name: event.message.text.trim() });
    updateSession(lineUserId, { state: SessionState.ONBOARDING_MOBILITY });
    return reply(messages.askMobility());
  }

  // Keywords
  if (['hi', 'hello', 'start', 'help', 'menu', '?'].includes(text)) {
    if (!isRegistered(lineUserId)) {
      return reply(messages.welcome());
    }
    return reply(messages.helpMenu());
  }

  if (['route', 'my route', 'safe route', 'evacuate', 'evacuation'].some(k => text.includes(k))) {
    return handleRouteRequest(lineUserId, reply, session);
  }

  if (text === 'sos' || text.includes('help me') || text.includes('emergency')) {
    return handleSOS(lineUserId, reply, session, null);
  }

  if (['checkin', 'check in', 'check-in'].some(k => text.includes(k))) {
    updateSession(lineUserId, { state: SessionState.CHECKIN_Q1 });
    return reply(messages.weeklyCheckin(session.profile.name));
  }

  // Default
  if (!isRegistered(lineUserId)) {
    return reply(messages.welcome());
  }
  return reply(messages.helpMenu());
}

// ── POSTBACK HANDLER ─────────────────────────────────────────
async function handlePostback(event, lineUserId, reply, client) {
  const data = event.postback.data;
  const session = getSession(lineUserId);
  const params = Object.fromEntries(data.split('&').map(p => p.split('=')));

  // ── Onboarding ──────────────────────────────────────────
  if (params.mobility) {
    updateProfile(lineUserId, { mobility_type: params.mobility });
    updateSession(lineUserId, { state: SessionState.ONBOARDING_LIVING });
    return reply(messages.askLivingAlone());
  }

  if (params.living) {
    updateProfile(lineUserId, { living_alone: params.living === 'alone' });
    updateSession(lineUserId, { state: SessionState.REGISTERED });
    console.log(`✅ User registered: ${lineUserId}`, session.profile);
    return reply(messages.registrationComplete(session.profile.name));
  }

  // ── Weekly check-in ─────────────────────────────────────
  if (params.checkin_q1) {
    updateSession(lineUserId, {
      state: SessionState.CHECKIN_Q2,
      checkin: { q1: params.checkin_q1 },
    });
    if (params.checkin_q1 === 'unwell') {
      // Flag immediately
      console.log(`⚠️  User ${lineUserId} flagged as unwell`);
    }
    return reply(messages.checkinQ2());
  }

  if (params.checkin_q2) {
    const checkin = { ...session.checkin, q2: params.checkin_q2 };
    updateSession(lineUserId, { state: SessionState.CHECKIN_Q3, checkin });
    return reply(messages.checkinQ3());
  }

  if (params.checkin_q3) {
    const checkin = { ...session.checkin, q3: params.checkin_q3, completedAt: new Date().toISOString() };
    updateSession(lineUserId, { state: SessionState.REGISTERED, checkin });
    console.log(`📋 Check-in complete for ${lineUserId}:`, checkin);
    // If mobility got worse — update confidence
    if (params.checkin_q3 === 'much_worse') {
      updateProfile(lineUserId, { confidence_level: Math.max(1, (session.profile.confidence_level || 5) - 2) });
      console.log(`⚠️  Confidence level reduced for ${lineUserId}`);
    }
    return reply(messages.checkinComplete());
  }

  // ── Actions ──────────────────────────────────────────────
  if (params.action === 'sos') {
    return handleSOS(lineUserId, reply, session, null);
  }

  if (params.action === 'route') {
    return handleRouteRequest(lineUserId, reply, session);
  }

  if (params.action === 'evacuating') {
    console.log(`🚶 User ${lineUserId} confirmed evacuating`);
    return reply([{
      type: 'text',
      text: '🐋 Great — stay on your route and contact 1784 if you need rescue assistance. You\'ve got this! 💪',
    }]);
  }

  if (params.action === 'showmap') {
    const liffUrl = process.env.LIFF_URL || 'https://liff.line.me/your_liff_id';
    return reply([{
      type: 'text',
      text: `🗺️ Open your route map here:\n${liffUrl}/map`,
    }]);
  }

  if (params.action === 'update') {
    updateSession(lineUserId, { state: SessionState.ONBOARDING_MOBILITY });
    return reply(messages.askMobility());
  }

  if (params.action === 'shelter') {
    return handleShelterRequest(lineUserId, reply, session);
  }
}

// ── ROUTE REQUEST ─────────────────────────────────────────────
async function handleRouteRequest(lineUserId, reply, session) {
  // Try backend first
  let routeData = null;

  if (session.profile.user_id) {
    routeData = await backend.getRoute(session.profile.user_id);
  }

  // Fallback: calculate with profile
  if (!routeData && session.profile.mobility_type) {
    routeData = await backend.calculateAnonymousRoute({
      mobility_type: session.profile.mobility_type,
      confidence_level: session.profile.confidence_level || 5,
      health_conditions: session.profile.health_conditions || [],
      living_alone: session.profile.living_alone || false,
      lat: session.profile.lat || 7.001,
      lon: session.profile.lon || 100.470,
    });
  }

  if (!routeData) {
    // Static fallback route (works offline)
    return reply([{
      type: 'text',
      text: '🗺️ Safe route to nearest shelter:\n\n1. Walk to the end of your street\n2. Turn toward higher ground\n3. Follow the main road north\n4. Arrive at Hat Yai Wittayalai School\n\n📴 Saved — works without internet\n\n☎️ Emergency: 1784',
    }]);
  }

  return reply(messages.safeRoute(session.profile, routeData));
}

// ── SOS HANDLER ───────────────────────────────────────────────
async function handleSOS(lineUserId, reply, session, coords) {
  console.log(`🆘 SOS from ${lineUserId}`);

  const sosResult = await backend.sendSOS(
    session.profile.user_id || lineUserId,
    coords?.lat || session.profile.lat || 7.001,
    coords?.lon || session.profile.lon || 100.470,
    'SOS via LINE bot',
  );

  const score = sosResult?.vulnerability_score || 80;
  const name = session.profile.name || '';

  return reply(messages.sosConfirmed(name, score));
}

// ── SHELTER REQUEST ───────────────────────────────────────────
async function handleShelterRequest(lineUserId, reply, session) {
  const data = await backend.getNearestShelters();
  const shelters = data?.shelters || [];
  const isWheelchair = ['wheelchair_manual','wheelchair_electric','bedridden']
    .includes(session.profile.mobility_type);

  const compatible = shelters.filter(s =>
    s.status === 'operational' && (!isWheelchair || s.wheelchair_accessible)
  ).slice(0, 3);

  if (!compatible.length) {
    return reply([{ type: 'text', text: '🏠 Hat Yai Wittayalai School — nearest shelter\n📞 074-273-200' }]);
  }

  const lines = compatible.map((s, i) =>
    `${i+1}. ${s.name_en}\n   ${s.wheelchair_accessible ? '♿ Wheelchair OK' : '—'} · ${s.has_medical ? '🏥 Medical' : '—'} · ${s.capacity} capacity`
  ).join('\n\n');

  return reply([{
    type: 'text',
    text: `🏠 Nearest compatible shelters:\n\n${lines}\n\n📞 Emergency: 1784`,
  }]);
}

// ── FLOOD ALERT BROADCAST (called externally) ─────────────────
async function broadcastFloodAlert(client, users, alertData) {
  console.log(`📢 Broadcasting flood alert to ${users.length} users`);
  const results = [];

  for (const user of users) {
    if (!user.line_user_id) continue;
    try {
      const steps = [
        `1. Walk along main road — 200m ⚠️ Shallow water`,
        `2. Turn toward nearest shelter`,
        `3. Arrive: Hat Yai Wittayalai School ✅`,
      ];
      const msgs = messages.floodAlert(
        user.name_en?.split(' ')[0] || 'there',
        alertData.lead_time_hours,
        steps,
        'Hat Yai Wittayalai School',
        ['wheelchair_manual','wheelchair_electric'].includes(user.mobility_type),
      );
      await client.pushMessage({ to: user.line_user_id, messages: msgs });
      results.push({ userId: user.line_user_id, status: 'sent' });
      console.log(`  ✅ Alert sent to ${user.name_en}`);
    } catch (err) {
      console.error(`  ❌ Failed to send to ${user.line_user_id}:`, err.message);
      results.push({ userId: user.line_user_id, status: 'failed', error: err.message });
    }
  }
  return results;
}

module.exports = { handleEvent, broadcastFloodAlert };
