import { http } from './http'

export const christmasApi = {
  status: () => http.get('/api/christmas/status'),
  claim: (eventId, giftId) => http.post('/api/christmas/claim', { event_id: eventId, gift_id: giftId }),
  adminStatus: (id) => http.get(`/api/admin/users/${id}/christmas`),
}
