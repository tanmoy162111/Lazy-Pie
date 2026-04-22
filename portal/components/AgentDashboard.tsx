'use client'

import { useEffect, useState } from 'react'

interface Agent {
  id: string
  name: string
  status: string
  capabilities: string[]
  tasks_completed: number
  performance_score: number
}

interface Skill {
  id: string
  name: string
  category: string
  status: string
  version: string
  usage_count: number
  success_rate: number
}

interface SystemStatus {
  running: boolean
  uptime: number
  agents: {
    total: number
    idle: number
    busy: number
  }
  skills: {
    total: number
    active: number
    performance: {
      total_skills: number
      average_success_rate: number
    }
  }
}

export function AgentDashboard() {
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [agents, setAgents] = useState<Agent[]>([])
  const [skills, setSkills] = useState<Skill[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 30000)
    return () => clearInterval(interval)
  }, [])

  async function fetchData() {
    try {
      const [statusRes, agentsRes, skillsRes] = await Promise.all([
        fetch('/api/agents/status'),
        fetch('/api/agents/agents'),
        fetch('/api/agents/skills'),
      ])

      if (statusRes.ok) setStatus(await statusRes.json())
      if (agentsRes.ok) {
        const data = await agentsRes.json()
        setAgents(data.agents || [])
      }
      if (skillsRes.ok) {
        const data = await skillsRes.json()
        setSkills(data.skills || [])
      }
    } catch (e) {
      console.error('Failed to fetch agent data:', e)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <div className="text-muted">Loading agent system...</div>
  }

  if (!status?.running) {
    return (
      <div className="rounded-lg border border-border bg-surface p-6">
        <p className="text-muted">Agent system is not running</p>
      </div>
    )
  }

  const formatUptime = (seconds: number) => {
    const hours = Math.floor(seconds / 3600)
    const minutes = Math.floor((seconds % 3600) / 60)
    return `${hours}h ${minutes}m`
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Uptime</p>
          <p className="text-2xl font-bold text-text">{formatUptime(status.uptime)}</p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Agents</p>
          <p className="text-2xl font-bold text-text">
            {status.agents.idle}/{status.agents.total}
          </p>
          <p className="text-xs text-muted">idle / total</p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Skills</p>
          <p className="text-2xl font-bold text-text">{status.skills.active}</p>
          <p className="text-xs text-muted">active skills</p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Success Rate</p>
          <p className="text-2xl font-bold text-accent">
            {(status.skills.performance?.average_success_rate * 100).toFixed(1)}%
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-surface p-4">
          <h3 className="mb-4 font-heading text-lg font-semibold text-text">Agents</h3>
          <div className="space-y-3">
            {agents.map((agent) => (
              <div
                key={agent.id}
                className="flex items-center justify-between rounded border border-border p-3"
              >
                <div>
                  <p className="font-medium text-text">{agent.name}</p>
                  <p className="text-xs text-muted">{agent.capabilities.join(', ')}</p>
                </div>
                <div className="text-right">
                  <span
                    className={`inline-block rounded-full px-2 py-1 text-xs font-medium ${
                      agent.status === 'idle'
                        ? 'bg-green-900/30 text-green-400'
                        : 'bg-yellow-900/30 text-yellow-400'
                    }`}
                  >
                    {agent.status}
                  </span>
                  <p className="mt-1 text-xs text-muted">
                    {agent.tasks_completed} tasks
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-border bg-surface p-4">
          <h3 className="mb-4 font-heading text-lg font-semibold text-text">Skills</h3>
          <div className="space-y-3">
            {skills.slice(0, 6).map((skill) => (
              <div
                key={skill.id}
                className="flex items-center justify-between rounded border border-border p-3"
              >
                <div>
                  <p className="font-medium text-text">{skill.name}</p>
                  <p className="text-xs text-muted">{skill.category}</p>
                </div>
                <div className="text-right">
                  <span
                    className={`inline-block rounded-full px-2 py-1 text-xs font-medium ${
                      skill.status === 'active'
                        ? 'bg-green-900/30 text-green-400'
                        : 'bg-gray-900/30 text-gray-400'
                    }`}
                  >
                    v{skill.version}
                  </span>
                  <p className="mt-1 text-xs text-muted">
                    {(skill.success_rate * 100).toFixed(0)}% success
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}