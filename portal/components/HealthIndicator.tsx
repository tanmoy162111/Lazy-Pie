'use client'

import { Health } from '@/lib/api'

interface HealthIndicatorProps {
  health: Health | null
}

const STATUS_CONFIG = {
  healthy: { label: 'Healthy', color: 'text-accent', bg: 'bg-accent/10' },
  degraded: { label: 'Degraded', color: 'text-warning', bg: 'bg-warning/10' },
  unhealthy: { label: 'Unhealthy', color: 'text-error', bg: 'bg-error/10' },
}

export function HealthIndicator({ health }: HealthIndicatorProps) {
  if (!health) {
    return (
      <div className="rounded-lg border border-border bg-surface p-4">
        <p className="text-muted">Loading health status...</p>
      </div>
    )
  }

  const status = STATUS_CONFIG[health.status]
  const ramPercent = ((health.ram.usedGB / (health.ram.usedGB + health.ram.availableGB)) * 100).toFixed(0)

  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <span
            className={`h-3 w-3 rounded-full ${status.bg}`}
            style={{ backgroundColor: 'currentColor' }}
            aria-hidden
          />
          <span className={`font-medium ${status.color}`}>{status.label}</span>
        </div>

        <div className="flex items-center gap-6 text-sm">
          <div className="flex items-center gap-2">
            <span className="text-muted">RAM:</span>
            <span className="text-text">{health.ram.usedGB.toFixed(1)}GB / {(health.ram.usedGB + health.ram.availableGB).toFixed(1)}GB</span>
            <div
              role="progressbar"
              aria-valuenow={health.ram.usedGB}
              aria-valuemin={0}
              aria-valuemax={health.ram.usedGB + health.ram.availableGB}
              className="h-2 w-20 overflow-hidden rounded-full bg-border"
            >
              <div
                className="h-full bg-primary motion-safe:transition-all motion-safe:duration-300"
                style={{ width: `${ramPercent}%` }}
              />
            </div>
          </div>

          {health.models.length > 0 && (
            <div className="flex items-center gap-2">
              <span className="text-muted">Models:</span>
              <div className="flex gap-1">
                {health.models.map((model) => (
                  <span
                    key={model}
                    className="rounded bg-border px-2 py-0.5 text-xs text-text"
                  >
                    {model}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}