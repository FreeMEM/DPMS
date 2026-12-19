import axiosWrapper from '../utils/AxiosWrapper';

// Get axios instance with token
const getAxios = () => {
  const client = axiosWrapper();
  const token = localStorage.getItem('token');
  if (token) {
    client.defaults.headers.common['Authorization'] = `Token ${token}`;
  }
  return client;
};

// Editions API
export const editionsAPI = {
  list: (params) => getAxios().get('/api/editions/', { params }),
  get: (id) => getAxios().get(`/api/editions/${id}/`),
  create: (data) => getAxios().post('/api/editions/', data),
  update: (id, data) => getAxios().put(`/api/editions/${id}/`, data),
  delete: (id) => getAxios().delete(`/api/editions/${id}/`),
  getCompos: (id) => getAxios().get(`/api/editions/${id}/compos/`),
  getProductions: (id, params) => getAxios().get(`/api/editions/${id}/productions/`, { params }),
  sendContact: (data) => getAxios().post('/api/editions/contact/', data),
};

// Compos API
export const composAPI = {
  list: () => getAxios().get('/api/compos/'),
  get: (id) => getAxios().get(`/api/compos/${id}/`),
  create: (data) => getAxios().post('/api/compos/', data),
  update: (id, data) => getAxios().put(`/api/compos/${id}/`, data),
  delete: (id) => getAxios().delete(`/api/compos/${id}/`),
  getProductions: (id, params) => getAxios().get(`/api/compos/${id}/productions/`, { params }),
};

// Productions API
export const productionsAPI = {
  list: (params) => getAxios().get('/api/productions/', { params }),
  get: (id) => getAxios().get(`/api/productions/${id}/`),
  create: (data) => getAxios().post('/api/productions/', data),
  update: (id, data) => getAxios().put(`/api/productions/${id}/`, data),
  delete: (id) => getAxios().delete(`/api/productions/${id}/`),
  myProductions: () => getAxios().get('/api/productions/my_productions/'),
};

// Files API
export const filesAPI = {
  list: () => getAxios().get('/api/files/'),
  get: (id) => getAxios().get(`/api/files/${id}/`),
  upload: (formData) => getAxios().post('/api/files/', formData),
  update: (id, data) => getAxios().put(`/api/files/${id}/`, data),
  delete: (id) => getAxios().delete(`/api/files/${id}/`),
  download: (id) => getAxios().get(`/api/files/${id}/download/`, { responseType: 'blob' }),
};

// HasCompos API
export const hasComposAPI = {
  list: (params) => getAxios().get('/api/hascompos/', { params }),
  get: (id) => getAxios().get(`/api/hascompos/${id}/`),
  create: (data) => getAxios().post('/api/hascompos/', data),
  update: (id, data) => getAxios().put(`/api/hascompos/${id}/`, data),
  delete: (id) => getAxios().delete(`/api/hascompos/${id}/`),
};

// Gallery API
export const galleryAPI = {
  list: (params) => getAxios().get('/api/gallery/', { params }),
  get: (id) => getAxios().get(`/api/gallery/${id}/`),
  upload: (formData) => getAxios().post('/api/gallery/', formData),
  update: (id, data) => getAxios().put(`/api/gallery/${id}/`, data),
  delete: (id) => getAxios().delete(`/api/gallery/${id}/`),
  myImages: (params) => getAxios().get('/api/gallery/my_images/', { params }),
  byEdition: (editionId) => getAxios().get(`/api/gallery/by-edition/${editionId}/`),
  editionsWithImages: () => getAxios().get('/api/gallery/editions_with_images/'),
};

// Sponsors API
export const sponsorsAPI = {
  list: (params) => getAxios().get('/api/sponsors/', { params }),
  get: (id) => getAxios().get(`/api/sponsors/${id}/`),
  create: (formData) => getAxios().post('/api/sponsors/', formData),
  update: (id, formData) => getAxios().put(`/api/sponsors/${id}/`, formData),
  patch: (id, formData) => getAxios().patch(`/api/sponsors/${id}/`, formData),
  delete: (id) => getAxios().delete(`/api/sponsors/${id}/`),
  byEdition: (editionId) => getAxios().get('/api/sponsors/by_edition/', { params: { edition: editionId } }),
};

// Voting API
export const votingAPI = {
  myVotes: (editionId) => getAxios().get('/api/votes/my_votes/', { params: { edition: editionId } }),
  vote: (data) => getAxios().post('/api/votes/', data),
  updateVote: (id, data) => getAxios().patch(`/api/votes/${id}/`, data),
  deleteVote: (id) => getAxios().delete(`/api/votes/${id}/`),
  currentPeriods: () => getAxios().get('/api/voting-periods/current/'),
  getConfig: (editionId) => getAxios().get('/api/voting-config/', { params: { edition: editionId } }),
  myVerification: (editionId) => getAxios().get('/api/attendee-verification/me/', { params: { edition: editionId } }),
  useAttendanceCode: (code) => getAxios().post('/api/attendance-codes/use/', { code }),
};

// Voting Results API
export const votingResultsAPI = {
  editionResults: (editionId) => getAxios().get('/api/voting-results/edition_results/', { params: { edition: editionId } }),
};

// Attendance API (RSVP)
export const attendanceAPI = {
  mine: (editionId) => getAxios().get('/api/attendances/me/', { params: { edition: editionId } }),
  save: (data) => getAxios().post('/api/attendances/', data),
  remove: (id) => getAxios().delete(`/api/attendances/${id}/`),
  adminList: (editionId) => getAxios().get('/api/attendances/', { params: { edition: editionId } }),
  count: (editionId) => getAxios().get('/api/attendances/count/', { params: { edition: editionId } }),
};

// Users API (admin-facing list including attendance flag)
export const usersAPI = {
  adminList: (editionId) => getAxios().get('/api/users/admin-list/', {
    params: editionId ? { edition: editionId } : {},
  }),
};
