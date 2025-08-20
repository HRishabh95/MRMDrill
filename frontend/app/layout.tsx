/**
 * Root layout for MRM Drill application.
 */
import type { Metadata } from 'next'
import { Inter } from 'next/font/google'
import './globals.css'

const inter = Inter({ subsets: ['latin'] })

export const metadata: Metadata = {
  title: 'MRM Drill - Model Risk Management Audit Simulator',
  description: 'Comprehensive simulator for Model Risk Management (MRM) reviews following SR 11-7 guidelines',
  keywords: 'MRM, Model Risk Management, SR 11-7, Banking, Risk Assessment, Audit',
  authors: [{ name: 'MRM Drill Team' }],
  viewport: 'width=device-width, initial-scale=1',
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <html lang="en" suppressHydrationWarning>
      <body className={inter.className}>
        <div className="min-h-screen bg-background">
          {children}
        </div>
      </body>
    </html>
  )
}
