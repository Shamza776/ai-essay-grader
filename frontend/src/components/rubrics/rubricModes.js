export const MODES = [
  {
    value: 'hybrid',
    label: 'Marking scheme + AI',
    badge: 'Hybrid',
    help: 'AI grades against your level descriptors; your marking scheme scores alongside it. Big gaps are flagged for you to review.',
  },
  {
    value: 'scheme',
    label: 'Marking scheme only',
    badge: 'Scheme',
    help: 'No AI. Scores come only from your keywords, key points or model answer. The same essay always gets the same score.',
  },
  {
    value: 'ai',
    label: 'AI only',
    badge: 'AI',
    help: 'AI grades against your criteria and level descriptors, with quoted evidence and three independent passes.',
  },
];

export const modeBadge = (mode) =>
  (MODES.find((m) => m.value === (mode === 'model_answer' ? 'scheme' : mode)) || MODES[0]).badge;
