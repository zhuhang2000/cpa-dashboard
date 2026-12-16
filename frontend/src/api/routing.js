import { http } from './http'

export const routingApi = {
  adminGetRouting: () => http.get('/api/admin/routing'),
}
