// 金额/百分比/涨跌格式化。后端统一返回「元」，这里负责换算展示单位。
export const UP_COLOR = '#ef4444'
export const DOWN_COLOR = '#22c55e'

const YI = 1e8
const WAN = 1e4

export function formatMoney(value, { signed = false, digits = 2 } = {}) {
  if (value === null || value === undefined || Number.isNaN(value)) return '--'
  const abs = Math.abs(value)
  let text
  if (abs >= YI) {
    // 万级数据用「亿」两位小数会被舍入成 0.00；按量级动态增加小数位
    const d = abs / YI >= 1 ? digits : Math.min(4, digits + 2)
    text = `${(abs / YI).toFixed(d)}亿`
  } else if (abs >= WAN) text = `${(abs / WAN).toFixed(digits)}万`
  else text = abs.toFixed(0)
  if (value < 0) return `-${text}`
  if (signed && value > 0) return `+${text}`
  return text
}

export function formatPct(value, { signed = true, digits = 2 } = {}) {
  if (value === null || value === undefined || Number.isNaN(value)) return '--'
  const text = `${Math.abs(value).toFixed(digits)}%`
  if (value < 0) return `-${text}`
  if (signed && value > 0) return `+${text}`
  return text
}

// A 股习惯：正数红、负数绿
export function trendClass(value) {
  if (value === null || value === undefined) return 'flat'
  if (value > 0) return 'up'
  if (value < 0) return 'down'
  return 'flat'
}

export function formatDateTime(value) {
  if (!value) return '--'
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return String(value)
  const pad = (n) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

export function formatCount(value) {
  if (value === null || value === undefined) return '--'
  return Number(value).toLocaleString('zh-CN')
}
