export const EXERCISE_TYPE_META = {
  single: { label: '单选题', type: 'primary' },
  multiple: { label: '多选题', type: 'success' },
  judge: { label: '判断题', type: 'warning' },
  short: { label: '简答题', type: 'info' },
}

export const EXERCISE_TYPE_OPTIONS = Object.entries(EXERCISE_TYPE_META).map(
  ([value, meta]) => ({ value, label: meta.label }),
)

export const JUDGE_OPTIONS = [
  { key: 'true', text: '正确' },
  { key: 'false', text: '错误' },
]

export const MAX_OPTIONS = 6

export function exerciseTypeLabel(type) {
  return EXERCISE_TYPE_META[type]?.label || type
}

export function exerciseTypeType(type) {
  return EXERCISE_TYPE_META[type]?.type || 'info'
}

export function optionKey(index) {
  return String.fromCharCode(65 + index)
}

export function parseKeywords(text) {
  return String(text || '')
    .split(/[,，、\n]+/)
    .map((item) => item.trim())
    .filter(Boolean)
}

export function formatJudgeAnswer(value) {
  return value === 'true' ? '正确' : '错误'
}

export function formatAnswer(item, answer) {
  if (answer === null || answer === undefined) return '—'
  if (item.type === 'multiple') {
    return Array.isArray(answer) ? answer.join('、') : String(answer)
  }
  if (item.type === 'judge') return formatJudgeAnswer(answer)
  return String(answer)
}

export function formatCorrectAnswer(item) {
  if (!item) return '—'
  if (item.type === 'multiple') {
    return Array.isArray(item.correct_answer)
      ? item.correct_answer.join('、')
      : String(item.correct_answer || '')
  }
  if (item.type === 'judge') return formatJudgeAnswer(item.correct_answer)
  return String(item.correct_answer || '')
}

export function resultMeta(item) {
  if (!item?.answered) return { label: '未作答', type: 'info' }
  if (item.is_correct) {
    return { label: `回答正确 · ${item.my_score} 分`, type: 'success' }
  }
  if (item.my_score > 0) {
    return { label: `部分正确 · ${item.my_score} 分`, type: 'warning' }
  }
  return { label: '回答错误 · 0 分', type: 'danger' }
}
