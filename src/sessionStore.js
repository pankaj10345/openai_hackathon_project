const { v4: uuidv4 } = require("uuid");

class SessionStore {
  constructor() {
    this.sessions = new Map();
  }

  createSession(payload = {}) {
    const id = uuidv4();
    const now = Date.now();
    const session = {
      id,
      createdAt: now,
      updatedAt: now,
      studentId: payload.studentId || null,
      events: [],
      metrics: {
        frustrationResolved: 0,
        totalHighFrustration: 0,
        reasoningToAnswerRatios: [],
        gapClarificationRate: []
      },
      state: {
        lastBreakAt: 0
      }
    };
    this.sessions.set(id, session);
    return session;
  }

  getSession(id) {
    return this.sessions.get(id);
  }

  updateSession(id, updates) {
    const session = this.sessions.get(id);
    if (!session) return null;
    Object.assign(session, updates, { updatedAt: Date.now() });
    return session;
  }

  addEvent(id, event) {
    const session = this.sessions.get(id);
    if (!session) return null;
    session.events.push(event);
    session.updatedAt = Date.now();
    return session;
  }

  endSession(id) {
    const session = this.sessions.get(id);
    if (!session) return null;
    session.endedAt = Date.now();
    return session;
  }
}

module.exports = {
  SessionStore
};
