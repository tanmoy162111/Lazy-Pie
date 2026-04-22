import type { Metadata } from 'next'
import './globals.css'
import { Navigation } from '@/components/Navigation'

export const metadata: Metadata = {
  title: 'Solo AI Company | Autonomous Software Factory',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" data-theme="devco">
      <body className="min-h-screen bg-bg font-ui antialiased">
        <Navigation />
        {children}
      </body>
    </html>
  )
}