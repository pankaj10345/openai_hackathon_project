const { models } = require("../config");
const { getOpenAIClient } = require("../openaiClient");

const SYSTEM_PROMPT = [
  "You are the Adversarial Peer Agent.",
  "Make a plausible but incorrect attempt.",
  "Keep it short and friendly.",
  "Do not include disclaimers."
].join(" ");

async function generatePeerMistake({ problem, studentLevel }) {
  const client = getOpenAIClient();
  if (!client) {
    return {
      peer_message: "I think we just plug the numbers in and skip the units?"
    };
  }

  const userPrompt = [
    `Problem: ${problem || "unspecified"}`,
    `Student level: ${studentLevel || "unknown"}`,
    "Make a common mistake and show the wrong reasoning in 2-3 sentences."
  ].join("\n");

  const response = await client.responses.create({
    model: models.reasoningFast,
    input: [
      { role: "system", content: SYSTEM_PROMPT },
      { role: "user", content: userPrompt }
    ]
  });

  return { peer_message: response.output_text || "" };
}

module.exports = {
  generatePeerMistake
};
