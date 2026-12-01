import { getJSON } from './http'

export const getStats = () => getJSON('/api/system/stats')
export const getFreshness = () => getJSON('/api/system/freshness')
export const getJobs = (limit = 20) => getJSON('/api/system/jobs', { limit })
