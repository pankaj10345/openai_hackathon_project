const { models } = require("../config");
const { getOpenAIClient } = require("../openaiClient");

const SYSTEM_PROMPT = [
  "You are EduPulse, an autonomous tutor.",
  "Follow a reasoning-first pedagogy.",
  "Return strictly valid JSON that matches the schema.",
  "Do not include any extra keys."
].join(" ");

const RESPONSE_SCHEMA = {
  name: "TutorResponse",
  schema: {
    type: "object",
    additionalProperties: false,
    properties: {
      reasoning_steps: {
        type: "array",
        items: {
          type: "object",
          additionalProperties: false,
          properties: {
            id: { type: "string" },
            text: { type: "string" },
            type: { type: "string" }
          },
          required: ["id", "text", "type"]
        }
      },
      tutor_action: {
        type: "string",
        enum: ["hint", "probe", "challenge", "break", "explain"]
      },
      response_text: { type: "string" },
      logic_trace: {
        type: "object",
        additionalProperties: false,
        properties: {
          steps: { type: "array", items: { type: "object" } },
          edges: { type: "array", items: { type: "object" } },
          gaps: { type: "array", items: { type: "object" } }
        },
        required: ["steps", "edges", "gaps"]
      }
    },
    required: ["reasoning_steps", "tutor_action", "response_text", "logic_trace"]
  },
  strict: true
};

function safeJsonParse(text) {
  try {
    return JSON.parse(text);
  } catch (error) {
    return null;
  }
}

async function generateTutorResponse({
  transcript,
  emotion,
  action,
  problem,
  context
}) {
  const client = getOpenAIClient();

  if (!client) {
    return {
      reasoning_steps: [
        { id: "s1", text: "Identify what is being asked.", type: "assumption" },
        { id: "s2", text: "Outline the main steps to solve it.", type: "inference" }
      ],
      tutor_action: action,
      response_text:
        action === "break"
          ? "Let's take a quick 2-minute brain break. Want a fun riddle?"
          : "Tell me your first step, and I'll guide you from there.",
      logic_trace: {
        steps: [
          { id: "s1", text: "Identify the goal", type: "assumption" },
          { id: "s2", text: "Plan the solution steps", type: "inference" }
        ],
        edges: [{ from: "s1", to: "s2", label: "next" }],
        gaps: []
      }
    };
  }

  const userPrompt = [
    `Student transcript: ${transcript || ""}`,
    `Emotion vector: ${JSON.stringify(emotion || {})}`,
    `Required action: ${action}`,
    `Problem/context: ${problem || "unspecified"}`,
    context ? `Curriculum context: ${context}` : null,
    "Return reasoning_steps (3-6).",
    "If there is a missing justification, create a gap in logic_trace.gaps.",
    "The response_text should be student-facing and supportive."
  ]
    .filter(Boolean)
    .join("\n");

  const response = await client.responses.create({
    model: models.reasoningPrimary,
    input: [
      { role: "system", content: SYSTEM_PROMPT },
      { role: "user", content: userPrompt }
    ],
    response_format: {
      type: "json_schema",
      json_schema: RESPONSE_SCHEMA
    }
  });

  const text = response.output_text || "";
  const parsed = safeJsonParse(text);

  if (!parsed) {
    return {
      reasoning_steps: [],
      tutor_action: action,
      response_text: "I ran into a formatting issue. Let's try again.",
      logic_trace: { steps: [], edges: [], gaps: [] }
    };
  }

  return parsed;
}

module.exports = {
  generateTutorResponse
};
