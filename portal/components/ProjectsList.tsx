'use client'

import { Project } from '@/lib/api'
import { StatusCard } from './StatusCard'

interface ProjectsListProps {
  projects: Project[]
}

export function ProjectsList({ projects }: ProjectsListProps) {
  if (projects.length === 0) {
    return (
      <div className="mt-4 rounded-lg border border-border bg-surface p-8 text-center">
        <p className="text-muted">No projects yet</p>
        <p className="mt-1 text-sm text-muted">
          Start a new project via opencode to see it here
        </p>
      </div>
    )
  }

  return (
    <ul
      role="list"
      className="mt-4 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3"
    >
      {projects.map((project) => (
        <li key={project.id}>
          <StatusCard project={project} />
        </li>
      ))}
    </ul>
  )
}