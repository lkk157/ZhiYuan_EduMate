export const MASTERY_LEVEL_META = {
  unobserved: { label: '未评估', type: 'info' },
  weak: { label: '待加强', type: 'danger' },
  medium: { label: '巩固中', type: 'warning' },
  strong: { label: '已掌握', type: 'success' },
}

export function masteryLevelLabel(level) {
  return MASTERY_LEVEL_META[level]?.label || '未评估'
}

export function masteryLevelType(level) {
  return MASTERY_LEVEL_META[level]?.type || 'info'
}

export function masteryBarColor(level) {
  if (level === 'weak') return '#f56c6c'
  if (level === 'medium') return '#e6a23c'
  if (level === 'strong') return '#67c23a'
  return '#c0c4cc'
}

export function formatMastery(value) {
  if (value === null || value === undefined) return '—'
  const number = Number(value)
  if (Number.isNaN(number)) return '—'
  return `${Math.round(number * 100)}%`
}
