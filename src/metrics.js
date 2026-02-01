function countWords(text) {
  if (!text) return 0;
  return String(text).trim().split(/\s+/).filter(Boolean).length;
}

function reasoningToAnswerRatio({ reasoningText, answerText, transcript }) {
  if (reasoningText || answerText) {
    const reasoningCount = countWords(reasoningText);
    const answerCount = countWords(answerText);
    const total = reasoningCount + answerCount;
    return total === 0 ? 0 : reasoningCount / total;
  }

  const total = countWords(transcript);
  if (!total) return 0;
  return Math.min(1, Math.max(0, total ? 0.7 : 0));
}

function gapClarificationRate(logicTrace) {
  if (!logicTrace || !Array.isArray(logicTrace.gaps)) return 0;
  const gaps = logicTrace.gaps.length;
  const steps = Array.isArray(logicTrace.steps) ? logicTrace.steps.length : 0;
  if (!steps) return 0;
  return Math.max(0, 1 - gaps / Math.max(1, steps));
}

module.exports = {
  countWords,
  reasoningToAnswerRatio,
  gapClarificationRate
};
