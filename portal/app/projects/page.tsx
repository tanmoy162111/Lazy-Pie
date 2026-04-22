import { getProjects } from '@/lib/api'
import { ProjectsList } from '@/components/ProjectsList'
import { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'Projects | Solo AI Company',
}

export default async function ProjectsPage() {
  const projects = await getProjects().catch(() => [])

  return (
    <main className="min-h-screen bg-bg">
      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:px-8">
        <header className="mb-8">
          <h1 className="font-heading text-2xl font-bold text-text">Projects</h1>
        </header>
        <ProjectsList projects={projects} />
      </div>
    </main>
  )
}