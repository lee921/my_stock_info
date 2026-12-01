import { getJSON } from './http'

export const getStock = (code, params) => getJSON(`/api/stocks/${code}`, params)
export const getStockSectors = (code, params) => getJSON(`/api/stocks/${code}/sectors`, params)
export const getSharedConstituents = (codes) =>
  getJSON('/api/stocks/cons/intersection', { codes })
