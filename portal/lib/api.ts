const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

export interface Project {
  id: string
  slug: string
  name: string
  status: 'brief' | 'prd' | 'code' | 'review' | 'qa' | 'devops' | 'deploy' | 'marketing' | 'done'
  phase: string
  createdAt: string
  updatedAt: string
}

export interface Task {
  id: string
  projectId: string
  taskType: string
  status: 'pending' | 'running' | 'completed' | 'failed'
  result?: string
  error?: string
  createdAt: string
  updatedAt: string
}

export interface Health {
  status: 'healthy' | 'degraded' | 'unhealthy'
  ram: { usedGB: number; availableGB: number }
  models: string[]
}

export async function getProjects(): Promise<Project[]> {
  const res = await fetch(`${API_URL}/projects`, { next: { revalidate: 30 } })
  if (!res.ok) throw new Error(`Failed to fetch projects: ${res.status}`)
  return res.json()
}

export async function getProject(slug: string): Promise<Project> {
  const res = await fetch(`${API_URL}/projects/${slug}`, { next: { revalidate: 30 } })
  if (!res.ok) throw new Error(`Failed to fetch project: ${res.status}`)
  return res.json()
}

export async function getProjectTasks(projectId: string): Promise<Task[]> {
  const res = await fetch(`${API_URL}/tasks/${projectId}`, { next: { revalidate: 30 } })
  if (!res.ok) throw new Error(`Failed to fetch tasks: ${res.status}`)
  return res.json()
}

export async function getHealth(): Promise<Health> {
  const res = await fetch(`${API_URL}/health`, { next: { revalidate: 10 } })
  if (!res.ok) throw new Error(`Failed to fetch health: ${res.status}`)
  return res.json()
}