import axios from 'axios'

const client = axios.create({ baseURL: '/api' })

export interface Crawler {
  id: number
  name: string
  type: string
  config: Record<string, any>
  created_at: string
  updated_at: string
}

export interface Parser {
  id: number
  name: string
  type: string
  rules: Record<string, any>
  script?: string | null
  created_at: string
  updated_at: string
}

export interface Sinker {
  id: number
  name: string
  type: string
  conn_config: Record<string, any>
  target: string
  field_map: Record<string, any>
  created_at: string
  updated_at: string
}

export interface Pipeline {
  id: number
  name: string
  url: string
  request: Record<string, any>
  crawler_id: number
  parser_id: number
  sinker_id: number
  schedule_type: string
  schedule_expr: string
  enabled: boolean
  created_at: string
  updated_at: string
}

export interface Task {
  id: number
  pipeline_id: number
  status: string
  stage: string
  payload: Record<string, any>
  request: Record<string, any>
  parent_task_id?: number | null
  error?: string | null
  retry_count: number
  created_at: string
  updated_at: string
}

export interface TypeInfo {
  crawler: string[]
  parser: string[]
  sinker: string[]
}

// 通用 CRUD 工厂
function crud<T>(resource: string) {
  return {
    list: () => client.get<T[]>(`/${resource}`).then((r) => r.data),
    get: (id: number) => client.get<T>(`/${resource}/${id}`).then((r) => r.data),
    create: (body: Partial<T>) => client.post<T>(`/${resource}`, body).then((r) => r.data),
    update: (id: number, body: Partial<T>) =>
      client.put<T>(`/${resource}/${id}`, body).then((r) => r.data),
    remove: (id: number) => client.delete(`/${resource}/${id}`).then((r) => r.data),
  }
}

export const crawlersApi = crud<Crawler>('crawlers')
export const parsersApi = crud<Parser>('parsers')
export const sinkersApi = crud<Sinker>('sinkers')
export const pipelinesApi = crud<Pipeline>('pipelines')

export const metaApi = {
  types: () => client.get<TypeInfo>('/meta/types').then((r) => r.data),
}

export const pipelineActions = {
  enable: (id: number) => client.post(`/pipelines/${id}/enable`).then((r) => r.data),
  disable: (id: number) => client.post(`/pipelines/${id}/disable`).then((r) => r.data),
  run: (id: number, request?: Record<string, any>) =>
    client.post(`/pipelines/${id}/run`, { request: request || {} }).then((r) => r.data),
}

export const tasksApi = {
  list: (params?: { pipeline_id?: number; status?: string; limit?: number }) =>
    client.get<Task[]>('/tasks', { params }).then((r) => r.data),
  get: (id: number) => client.get<Task>(`/tasks/${id}`).then((r) => r.data),
  create: (body: { pipeline_id: number; request?: Record<string, any>; parent_task_id?: number }) =>
    client.post('/tasks', body).then((r) => r.data),
  retry: (id: number) => client.post(`/tasks/${id}/retry`).then((r) => r.data),
}

export default client
