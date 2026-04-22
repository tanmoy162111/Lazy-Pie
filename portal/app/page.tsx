import { getProjects, getHealth } from '@/lib/api'
import { StatusCard } from '@/components/StatusCard'
import { ProjectsList } from '@/components/ProjectsList'
import { HealthIndicator } from '@/components/HealthIndicator'

export default async function DashboardPage() {
  const [projects, health] = await Promise.all([
    getProjects().catch(() => []),
    getHealth().catch(() => null),
  ])

  return (
    <main className="min-h-screen bg-bg">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header className="mb-8">
          <h1 className="font-heading text-3xl font-bold tracking-tight text-text">
            Solo AI Company
          </h1>
          <p className="mt-1 text-sm text-muted">Autonomous software factory</p>
        </header>

        {health && (
          <section className="mb-8" aria-label="System Health">
            <HealthIndicator health={health} />
          </section>
        )}

        <section aria-label="Projects">
          <h2 className="font-heading text-xl font-semibold text-text">Projects</h2>
          <ProjectsList projects={projects} />
        </section>
      </div>
    </main>
  )
}