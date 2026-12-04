import { http } from './http'

export const billingApi = {
  listTransactions: (query) => http.get('/api/billing/transactions', query),
  redeem: (body) => http.post('/api/billing/redeem', body),

  adminListTransactions: (userId, query) => http.get(`/api/admin/users/${userId}/billing/transactions`, query),
  adminListAllTransactions: (query) => http.get('/api/admin/billing/transactions', query),
  adminAdjustBalance: (userId, body) => http.post(`/api/admin/users/${userId}/balance`, body),
  adminListCodes: (query) => http.get('/api/admin/codes', query),
  adminCreateCodes: (body) => http.post('/api/admin/codes', body),
  adminDeleteCode: (code) => http.del(`/api/admin/codes/${encodeURIComponent(code)}`),
}
