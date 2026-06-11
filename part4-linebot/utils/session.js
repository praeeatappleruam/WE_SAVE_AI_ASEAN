/**
 * WE SAVE — Session Store
 * Tracks per-user state during onboarding and check-in flows.
 * In production: replace with Redis or PostgreSQL.
 */

const sessions = new Map();

const SessionState = {
  NEW:              'new',
  ONBOARDING_NAME:  'onboarding_name',
  ONBOARDING_MOBILITY: 'onboarding_mobility',
  ONBOARDING_LIVING:   'onboarding_living',
  ONBOARDING_CONTACT:  'onboarding_contact',
  REGISTERED:       'registered',
  CHECKIN_Q1:       'checkin_q1',
  CHECKIN_Q2:       'checkin_q2',
  CHECKIN_Q3:       'checkin_q3',
};

function getSession(lineUserId) {
  if (!sessions.has(lineUserId)) {
    sessions.set(lineUserId, {
      lineUserId,
      state: SessionState.NEW,
      profile: {},
      checkin: {},
      createdAt: new Date().toISOString(),
    });
  }
  return sessions.get(lineUserId);
}

function updateSession(lineUserId, updates) {
  const session = getSession(lineUserId);
  Object.assign(session, updates);
  sessions.set(lineUserId, session);
  return session;
}

function updateProfile(lineUserId, profileUpdates) {
  const session = getSession(lineUserId);
  Object.assign(session.profile, profileUpdates);
  sessions.set(lineUserId, session);
  return session;
}

function isRegistered(lineUserId) {
  const session = getSession(lineUserId);
  return session.state === SessionState.REGISTERED;
}

function getAllSessions() {
  return Array.from(sessions.values());
}

module.exports = {
  SessionState,
  getSession,
  updateSession,
  updateProfile,
  isRegistered,
  getAllSessions,
};
