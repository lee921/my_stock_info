import { getJSON } from './http'

export const getSectorMoneyFlow = (code) => getJSON(`/api/sectors/${code}/money-flow`)
export const getSectorFlowHistory = (code, params) =>
  getJSON(`/api/sectors/${code}/money-flow/history`, params)
export const getStockMoneyFlow = (code, params) =>
  getJSON(`/api/stocks/${code}/money-flow`, params)

export const getSectorTrend = (code, granularity) =>
  getJSON(`/api/sectors/${code}/trend`, { granularity })
export const getIntradayAvailability = () => getJSON('/api/sectors/intraday/availability')
