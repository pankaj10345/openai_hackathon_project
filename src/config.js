const dotenv = require("dotenv");

dotenv.config();

const models = {
  reasoningPrimary: process.env.MODEL_REASONING_PRIMARY || "gpt-4.1",
  reasoningFast: process.env.MODEL_REASONING_FAST || "gpt-4.1-mini",
  realtimePrimary: process.env.MODEL_REALTIME_PRIMARY || "gpt-4o-realtime-preview",
  realtimeFast: process.env.MODEL_REALTIME_FAST || "gpt-4o-mini-realtime-preview",
  tts: process.env.MODEL_TTS || "gpt-4o-mini-tts",
  moderation: process.env.MODEL_MODERATION || "omni-moderation-latest",
  embeddings: process.env.MODEL_EMBEDDINGS || "text-embedding-3-large"
};

const policy = {
  frustrationHigh: 0.7,
  frustrationWindowSeconds: 180,
  breakCooldownSeconds: 120,
  challengeConfidence: 0.7,
  challengeEngagement: 0.7
};

module.exports = {
  models,
  policy,
  port: Number(process.env.PORT || 8080)
};
