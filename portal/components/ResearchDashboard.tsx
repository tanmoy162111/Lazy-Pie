'use client'

import { useEffect, useState } from 'react'

interface ResearchReport {
  id: string
  type: string
  topic: string
  summary: string
  created_at: string
}

interface ImprovementTask {
  id: string
  type: string
  target: string
  description: string
  priority: string
  status: string
  created_at: string
  completed_at: string | null
}

interface ResearchStats {
  reports: ResearchReport[]
}

export function ResearchDashboard() {
  const [reports, setReports] = useState<ResearchReport[]>([])
  const [tasks, setTasks] = useState<ImprovementTask[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
    const interval = setInterval(fetchData, 60000)
    return () => clearInterval(interval)
  }, [])

  async function fetchData() {
    try {
      const [researchRes, tasksRes] = await Promise.all([
        fetch('/api/agents/research/reports?limit=10'),
        fetch('/api/agents/improvements/tasks?limit=20'),
      ])

      if (researchRes.ok) {
        const data = await researchRes.json()
        setReports(data.reports || [])
      }
      if (tasksRes.ok) {
        const data = await tasksRes.json()
        setTasks(data.tasks || [])
      }
    } catch (e) {
      console.error('Failed to fetch research data:', e)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <div className="text-muted">Loading research data...</div>
  }

  const recentReports = reports.slice(0, 5)
  const pendingTasks = tasks.filter((t) => t.status === 'pending')
  const completedTasks = tasks.filter((t) => t.status === 'completed').slice(0, 5)

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Research Reports</p>
          <p className="text-2xl font-bold text-text">{reports.length}</p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Pending Improvements</p>
          <p className="text-2xl font-bold text-warning">{pendingTasks.length}</p>
        </div>
        <div className="rounded-lg border border-border bg-surface p-4">
          <p className="text-sm text-muted">Completed Improvements</p>
          <p className="text-2xl font-bold text-accent">
            {tasks.filter((t) => t.status === 'completed').length}
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-border bg-surface p-4">
          <h3 className="mb-4 font-heading text-lg font-semibold text-text">
            Recent Research
          </h3>
          {recentReports.length > 0 ? (
            <div className="space-y-3">
              {recentReports.map((report) => (
                <div
                  key={report.id}
                  className="rounded border border-border p-3"
                >
                  <div className="flex items-start justify-between">
                    <span className="inline-block rounded bg-primary/20 px-2 py-1 text-xs font-medium text-primary">
                      {report.type}
                    </span>
                    <span className="text-xs text-muted">
                      {new Date(report.created_at).toLocaleDateString()}
                    </span>
                  </div>
                  <p className="mt-2 text-sm text-text">{report.topic}</p>
                  <p className="mt-1 text-xs text-muted">{report.summary}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-muted">No research reports yet</p>
          )}
        </div>

        <div className="rounded-lg border border-border bg-surface p-4">
          <h3 className="mb-4 font-heading text-lg font-semibold text-text">
            Improvement Tasks
          </h3>
          {completedTasks.length > 0 ? (
            <div className="space-y-3">
              {completedTasks.map((task) => (
                <div
                  key={task.id}
                  className="flex items-center justify-between rounded border border-border p-3"
                >
                  <div>
                    <p className="text-sm text-text">{task.description}</p>
                    <p className="text-xs text-muted">{task.target}</p>
                  </div>
                  <span
                    className={`inline-block rounded-full px-2 py-1 text-xs font-medium ${
                      task.priority === 'high'
                        ? 'bg-red-900/30 text-red-400'
                        : task.priority === 'medium'
                        ? 'bg-yellow-900/30 text-yellow-400'
                        : 'bg-gray-900/30 text-gray-400'
                    }`}
                  >
                    {task.priority}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-muted">No completed tasks yet</p>
          )}
        </div>
      </div>

      {pendingTasks.length > 0 && (
        <div className="rounded-lg border border-warning/30 bg-warning/10 p-4">
          <h3 className="mb-3 font-heading text-lg font-semibold text-warning">
            Pending Improvements
          </h3>
          <div className="space-y-2">
            {pendingTasks.map((task) => (
              <div
                key={task.id}
                className="flex items-center justify-between rounded border border-border p-2"
              >
                <span className="text-sm text-text">{task.description}</span>
                <span className="text-xs text-muted">{task.type}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}