import { getJSON } from './http'

export const listSectors = (params) => getJSON('/api/sectors', params)
export const getSector = (code) => getJSON(`/api/sectors/${code}`)
export const getSectorStocks = (code) => getJSON(`/api/sectors/${code}/stocks`)
export const getSectorQuote = (code) => getJSON(`/api/sectors/${code}/quote`)
