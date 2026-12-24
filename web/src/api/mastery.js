import http from './http'

export function getMastery(params) {
  return http.get('/mastery', { params })
}
