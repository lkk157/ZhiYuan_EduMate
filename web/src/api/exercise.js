import http from './http'

export function listExercises(params) {
  return http.get('/exercises', { params })
}

export function getExercise(exerciseId) {
  return http.get(`/exercises/${exerciseId}`)
}

export function createExercise(payload) {
  return http.post('/exercises', payload)
}

export function updateExercise(exerciseId, payload) {
  return http.put(`/exercises/${exerciseId}`, payload)
}

export function deleteExercise(exerciseId) {
  return http.delete(`/exercises/${exerciseId}`)
}

export function listPractice(params) {
  return http.get('/exercises/practice', { params })
}

export function listMistakes(params) {
  return http.get('/exercises/mistakes', { params })
}

export function submitExercise(exerciseId, answer) {
  return http.post(`/exercises/${exerciseId}/submit`, { answer })
}

export function getPracticeCourses() {
  return http.get('/exercises/practice/courses')
}

export function getExerciseCourses() {
  return http.get('/exercises/courses')
}

export function previewExerciseImport(formData) {
  return http.post('/exercises/import/preview', formData)
}

export function importExercises(formData) {
  return http.post('/exercises/import', formData)
}

export function downloadExerciseTemplate() {
  return http.get('/exercises/import/template', { responseType: 'blob' })
}
