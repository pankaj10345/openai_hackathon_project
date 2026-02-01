function normalizeLogicTrace(trace) {
  if (!trace || typeof trace !== "object") {
    return { steps: [], edges: [], gaps: [] };
  }

  const steps = Array.isArray(trace.steps) ? trace.steps : [];
  const edges = Array.isArray(trace.edges) ? trace.edges : [];
  const gaps = Array.isArray(trace.gaps) ? trace.gaps : [];

  return { steps, edges, gaps };
}

function deriveLogicTraceFromReasoning(reasoningSteps = []) {
  const steps = reasoningSteps.map((step, index) => ({
    id: step.id || `s${index + 1}`,
    text: step.text || step,
    type: step.type || "inference"
  }));

  const edges = steps.slice(1).map((step, index) => ({
    from: steps[index].id,
    to: step.id,
    label: "next"
  }));

  return { steps, edges, gaps: [] };
}

module.exports = {
  normalizeLogicTrace,
  deriveLogicTraceFromReasoning
};
