import { currentUser } from './user.ts'

export type Influence = 'light' | 'balanced' | 'full'
export type Origin = 'seed' | 'user' | 'agent'

export interface AvatarFields {
  name: string
  emoji?: string
  when_to_use: string
  stance: string
  voice: string
  cares_about: string[]
  ignores: string[]
  influence: Influence
  example_opening: string
}

export interface Avatar extends AvatarFields {
  emoji: string
  slug: string
  origin: Origin
  owner: string | null
  archived_at: string | null
  created_at: string
  updated_at: string
}

/** A note the user's feedback left on an avatar (saved by the agent); only that user sees it. */
export interface Memory {
  id: number
  slug: string
  note: string
  created_at: string
}

export interface User {
  username: string
  created_at: string
}

export interface AgentUser {
  user: string | null
  error: string | null
}

export class ApiError extends Error {}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const user = currentUser()
  const res = await fetch(path, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...(user && { 'X-Avatar-User': user }), ...init?.headers },
  })
  if (!res.ok) {
    const body = await res.json().catch(() => null)
    throw new ApiError(formatError(body) ?? `Request failed (${res.status})`)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

function formatError(body: unknown): string | null {
  if (!body || typeof body !== 'object' || !('detail' in body)) return null
  const detail = (body as { detail: unknown }).detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail
      .map((d: { loc?: unknown[]; msg?: string }) => `${(d.loc ?? []).slice(1).join('.')}: ${d.msg}`)
      .join('\n')
  }
  return null
}

export const api = {
  list: () => request<Avatar[]>('/api/avatars'),
  listArchived: () => request<Avatar[]>('/api/avatars?archived=true'),
  get: (slug: string) => request<Avatar>(`/api/avatars/${slug}`),
  prompt: (slug: string) => request<{ prompt: string }>(`/api/avatars/${slug}/prompt`),
  create: (data: AvatarFields) =>
    request<Avatar>('/api/avatars', { method: 'POST', body: JSON.stringify(data) }),
  update: (slug: string, data: Partial<AvatarFields>) =>
    request<Avatar>(`/api/avatars/${slug}`, { method: 'PATCH', body: JSON.stringify(data) }),
  archive: (slug: string) => request<Avatar>(`/api/avatars/${slug}/archive`, { method: 'POST' }),
  restore: (slug: string) => request<Avatar>(`/api/avatars/${slug}/restore`, { method: 'POST' }),
  remove: (slug: string) => request<void>(`/api/avatars/${slug}`, { method: 'DELETE' }),
  memories: (slug: string) => request<Memory[]>(`/api/avatars/${slug}/memories`),
  forgetMemory: (slug: string, id: number) =>
    request<void>(`/api/avatars/${slug}/memories/${id}`, { method: 'DELETE' }),
  users: () => request<User[]>('/api/users'),
  signUp: (username: string) => request<User>('/api/users', { method: 'POST', body: JSON.stringify({ username }) }),
  agentUser: () => request<AgentUser>('/api/agent'),
}

export const INFLUENCE_HELP: Record<Influence, string> = {
  light: 'Keeps a normal answer and adds this avatar’s emphasis.',
  balanced: 'Answers through its priorities and voice, still complete.',
  full: 'Fully inhabits it: voice, structure and what it leaves out.',
}

export const ORIGIN_LABEL: Record<Origin, string> = {
  seed: 'shared starter',
  user: 'created by you',
  agent: 'created by your agent',
}
