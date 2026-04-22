'use client'

import { Project } from '@/lib/api'

interface StatusCardProps {
  project: Project
}

const PHASE_LABELS: Record<Project['status'], string> = {
  brief: 'Brief',
  prd: 'PRD',
  code: 'Writing Code',
  review: 'Review',
  qa: 'QA Tests',
  devops: 'DevOps',
  deploy: 'Deploy',
  marketing: 'Marketing',
  done: 'Complete',
}

const PHASE_COLORS: Record<Project['status'], string> = {
  brief: 'text-muted',
  prd: 'text-primary',
  code: 'text-primary',
  review: 'text-warning',
  qa: 'text-warning',
  devops: 'text-primary',
  deploy: 'text-accent',
  marketing: 'text-accent',
  done: 'text-accent',
}

export function StatusCard({ project }: StatusCardProps) {
  const phaseLabel = PHASE_LABELS[project.status]
  const phaseColor = PHASE_COLORS[project.status]

  return (
    <div className="rounded-lg border border-border bg-surface p-4 motion-safe:transition-shadow hover:shadow-md">
      <div className="flex items-start justify-between">
        <div>
          <h3 className="font-heading text-lg font-semibold text-text">
            {project.name}
          </h3>
          <p className="mt-1 text-sm text-muted">#{project.slug}</p>
        </div>
        <span className={`text-sm font-medium ${phaseColor}`}>{phaseLabel}</span>
      </div>

      <div className="mt-4 flex items-center justify-between text-sm">
        <span className="text-muted">
          Updated {new Date(project.updatedAt).toLocaleDateString()}
        </span>
      </div>
    </div>
  )
}