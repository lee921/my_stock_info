import { getJSON } from './http'

export const rankInflow = (params) => getJSON('/api/sectors/ranking/inflow', params)
export const rankOutflow = (params) => getJSON('/api/sectors/ranking/outflow', params)
export const rankAcceleration = (params) => getJSON('/api/sectors/ranking/acceleration', params)
export const rankChange = (params) => getJSON('/api/sectors/ranking/change', params)
export const rankRatio = (params) => getJSON('/api/sectors/ranking/ratio', params)
export const rankAmount = (params) => getJSON('/api/sectors/ranking/amount', params)
