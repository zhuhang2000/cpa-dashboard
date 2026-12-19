import { http } from './http'

export const eventsApi = {
  status: (eventId) => http.get(`/api/events/${encodeURIComponent(eventId)}/status`),
  claim: (eventId, giftId) => http.post(`/api/events/${encodeURIComponent(eventId)}/claim`, { gift_id: giftId }),
  adminStatus: (userId, eventId) => http.get(`/api/admin/users/${userId}/events/${encodeURIComponent(eventId)}`),
}
