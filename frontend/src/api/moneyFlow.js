import { getJSON } from './http'

export const getSectorMoneyFlow = (code) => getJSON(`/api/sectors/${code}/money-flow`)
export const getSectorFlowHistory = (code, params) =>
  getJSON(`/api/sectors/${code}/money-flow/history`, params)
export const getStockMoneyFlow = (code, params) =>
  getJSON(`/api/stocks/${code}/money-flow`, params)
