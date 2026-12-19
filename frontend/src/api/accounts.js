import { http } from './http'

export const accountsApi = {
  register: (body) => http.post('/api/auth/register', body),
  login: (body) => http.post('/api/auth/login', body),
  logout: () => http.post('/api/auth/logout'),
  // A 401 here only means "not signed in", so it must not trigger the session-expired redirect.
  getMe: () => http.get('/api/user/me', null, { silent401: true }),
  generateInviteCode: () => http.post('/api/user/invite-code'),
  listInvites: (query) => http.get('/api/user/invites', query),
  getHonors: () => http.get('/api/user/honors'),
  updateHonors: (body) => http.put('/api/user/honors', body),
  updateProfile: (body) => http.put('/api/user/profile', body),
  changePassword: (body) => http.post('/api/user/password', body),

  adminListUsers: (query) => http.get('/api/admin/users', query),
  adminListInvites: (id, query) => http.get(`/api/admin/users/${id}/invites`, query),
  adminArchiveUsers: (body) => http.post('/api/admin/users/archive', body),
  adminTagUsers: (body) => http.post('/api/admin/users/tag', body),
  adminListTags: () => http.get('/api/admin/tags'),
  adminSetUserStatus: (id, body) => http.put(`/api/admin/users/${id}/status`, body),
  adminSetUserAlias: (id, body) => http.put(`/api/admin/users/${id}/alias`, body),
  adminResetPassword: (id, body) => http.post(`/api/admin/users/${id}/password`, body),
}
