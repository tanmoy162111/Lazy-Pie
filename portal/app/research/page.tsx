import { ResearchDashboard } from '@/components/ResearchDashboard'

export default function ResearchPage() {
  return (
    <main className="min-h-screen bg-bg">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header className="mb-8">
          <h1 className="font-heading text-3xl font-bold tracking-tight text-text">
            Research & Improvements
          </h1>
          <p className="mt-1 text-sm text-muted">
            Auto-research runs continuously, findings trigger improvements
          </p>
        </header>

        <ResearchDashboard />
      </div>
    </main>
  )
}