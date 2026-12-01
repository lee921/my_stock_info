// 统一 HTTP 请求封装：错误统一抛出，由调用方决定展示方式。
const BASE = ''

export async function getJSON(path, params = {}) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
  ).toString()
  const url = `${BASE}${path}${query ? `?${query}` : ''}`
  const resp = await fetch(url, { headers: { Accept: 'application/json' } })
  if (!resp.ok) {
    let message = `请求失败 (${resp.status})`
    try {
      const body = await resp.json()
      if (body.detail) message = body.detail
    } catch { /* 忽略非 JSON 错误体 */ }
    throw new Error(message)
  }
  return resp.json()
}
