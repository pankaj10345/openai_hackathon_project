const { policy } = require("./config");

function averageEmotions(events, windowSeconds) {
  const now = Date.now();
  const cutoff = now - windowSeconds * 1000;
  const recent = events.filter((event) => event.timestamp >= cutoff);
  if (!recent.length) return null;

  const sums = {
    valence: 0,
    arousal: 0,
    confusion: 0,
    frustration: 0,
    engagement: 0,
    confidence: 0
  };

  for (const event of recent) {
    const e = event.emotion;
    for (const key of Object.keys(sums)) {
      sums[key] += Number(e[key] || 0);
    }
  }

  const averages = {};
  for (const key of Object.keys(sums)) {
    averages[key] = sums[key] / recent.length;
  }

  return averages;
}

function highFrustrationDuration(events, threshold, windowSeconds) {
  const now = Date.now();
  const cutoff = now - windowSeconds * 1000;
  const recent = events
    .filter((event) => event.timestamp >= cutoff)
    .sort((a, b) => a.timestamp - b.timestamp);

  if (recent.length < 2) return 0;

  let durationMs = 0;
  for (let i = 1; i < recent.length; i += 1) {
    const prev = recent[i - 1];
    const current = recent[i];
    const delta = Math.max(0, current.timestamp - prev.timestamp);
    const isHigh =
      Number(prev.emotion.frustration || 0) >= threshold &&
      Number(current.emotion.frustration || 0) >= threshold;
    if (isHigh) durationMs += delta;
  }

  return durationMs / 1000;
}

function determineTutorAction({ events, logicTrace, lastBreakAt }) {
  const averages = averageEmotions(events, policy.frustrationWindowSeconds);
  const frustrationDuration = highFrustrationDuration(
    events,
    policy.frustrationHigh,
    policy.frustrationWindowSeconds
  );

  const now = Date.now();
  const breakReady = now - (lastBreakAt || 0) >= policy.breakCooldownSeconds * 1000;

  if (averages && frustrationDuration >= policy.frustrationWindowSeconds && breakReady) {
    return { action: "break", averages, frustrationDuration };
  }

  const gaps = logicTrace && Array.isArray(logicTrace.gaps) ? logicTrace.gaps : [];
  if (gaps.length > 0) {
    return { action: "probe", averages, frustrationDuration };
  }

  if (
    averages &&
    averages.confidence >= policy.challengeConfidence &&
    averages.engagement >= policy.challengeEngagement
  ) {
    return { action: "challenge", averages, frustrationDuration };
  }

  return { action: "hint", averages, frustrationDuration };
}

module.exports = {
  averageEmotions,
  highFrustrationDuration,
  determineTutorAction
};
