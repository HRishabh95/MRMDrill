/**
 * Main page for MRM Drill application.
 * Integrates all components in a comprehensive dashboard layout.
 */
'use client'

import React, { useEffect } from 'react'
import { 
  FileText, 
  Play, 
  BarChart3, 
  Menu, 
  X, 
  Upload,
  Settings,
  HelpCircle,
  Github
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { UploadCard } from '@/components/UploadCard'
import { SimulateAudit } from '@/components/SimulateAudit'
import { TranscriptViewer } from '@/components/TranscriptViewer'
import { MarkdownReport } from '@/components/MarkdownReport'
import { cn } from '@/lib/utils'
import { useAppStore, useUI, useCurrentCard, useModelCards } from '@/lib/store'
import { api } from '@/lib/api'

export default function HomePage() {
  const { activeTab, sidebarOpen } = useUI()
  const { setActiveTab, setSidebarOpen, setModelCards } = useAppStore()
  const currentCard = useCurrentCard()
  const modelCards = useModelCards()

  // Load existing model cards on mount
  useEffect(() => {
    const loadModelCards = async () => {
      try {
        const response = await api.listModelCards()
        setModelCards(response.cards || [])
      } catch (error) {
        console.error('Failed to load model cards:', error)
      }
    }
    
    loadModelCards()
  }, [setModelCards])

  const tabs = [
    { id: 'upload', label: 'Upload', icon: Upload, description: 'Upload model card' },
    { id: 'simulate', label: 'Simulate', icon: Play, description: 'Run MRM audit', disabled: !currentCard },
    { id: 'report', label: 'Report', icon: BarChart3, description: 'View audit report', disabled: !currentCard },
  ] as const

  return (
    <div className="h-screen flex overflow-hidden">
      {/* Sidebar */}
      <div className={cn(
        'flex flex-col bg-white/70 backdrop-blur-xl border-r border-white/20 transition-all duration-300 shadow-xl',
        sidebarOpen ? 'w-80' : 'w-16'
      )}>
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-200">
          {sidebarOpen && (
            <div>
              <h1 className="text-xl font-bold text-gray-900">MRM Drill</h1>
              <p className="text-sm text-gray-500">Model Risk Management</p>
            </div>
          )}
          <Button
            variant="ghost"
            size="icon"
            onClick={() => setSidebarOpen(!sidebarOpen)}
          >
            {sidebarOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-2">
          {tabs.map((tab) => {
            const Icon = tab.icon
            const isActive = activeTab === tab.id
            const isDisabled = tab.disabled
            
            return (
              <Button
                key={tab.id}
                variant={isActive ? 'default' : 'ghost'}
                className={cn(
                  'w-full justify-start',
                  !sidebarOpen && 'justify-center px-2',
                  isDisabled && 'opacity-50 cursor-not-allowed'
                )}
                onClick={() => !isDisabled && setActiveTab(tab.id as any)}
                disabled={isDisabled}
              >
                <Icon className={cn('h-5 w-5', sidebarOpen && 'mr-3')} />
                {sidebarOpen && (
                  <div className="text-left">
                    <div className="font-medium">{tab.label}</div>
                    <div className="text-xs text-gray-500">{tab.description}</div>
                  </div>
                )}
              </Button>
            )
          })}
        </nav>

        {/* Model Cards List */}
        {sidebarOpen && (
          <div className="border-t border-gray-200 p-4">
            <h3 className="text-sm font-medium text-gray-900 mb-3">Recent Cards</h3>
            <div className="space-y-2 max-h-40 overflow-y-auto">
              {modelCards.slice(0, 5).map((card) => (
                <div
                  key={card.card_id}
                  className={cn(
                    'p-2 rounded-lg border cursor-pointer transition-colors',
                    currentCard?.card_id === card.card_id 
                      ? 'border-primary bg-primary/5' 
                      : 'border-gray-200 hover:border-gray-300'
                  )}
                  onClick={() => useAppStore.getState().setCurrentCard(card)}
                >
                  <div className="text-sm font-medium truncate">{card.model_name}</div>
                  <div className="text-xs text-gray-500">{card.model_type}</div>
                </div>
              ))}
              {modelCards.length === 0 && (
                <p className="text-sm text-gray-500">No cards uploaded yet</p>
              )}
            </div>
          </div>
        )}

        {/* Footer */}
        {sidebarOpen && (
          <div className="border-t border-gray-200 p-4">
            <div className="flex gap-2">
              <Button variant="ghost" size="icon" className="h-8 w-8">
                <Settings className="h-4 w-4" />
              </Button>
              <Button variant="ghost" size="icon" className="h-8 w-8">
                <HelpCircle className="h-4 w-4" />
              </Button>
              <Button 
                variant="ghost" 
                size="icon" 
                className="h-8 w-8"
                onClick={() => window.open('https://github.com', '_blank')}
              >
                <Github className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </div>

      {/* Main Content */}
      <div className="flex-1 flex flex-col overflow-hidden">
        {/* Top Bar */}
        <div className="bg-white/60 backdrop-blur-xl border-b border-white/20 px-6 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-2xl font-bold text-gray-900">
                {tabs.find(t => t.id === activeTab)?.label || 'Dashboard'}
              </h2>
              {currentCard && (
                <p className="text-sm text-gray-500 mt-1">
                  Current: {currentCard.model_name} ({currentCard.model_type})
                </p>
              )}
            </div>
            
            <div className="flex items-center gap-2">
              {/* Status indicators could go here */}
            </div>
          </div>
        </div>

        {/* Content Area */}
        <div className="flex-1 overflow-auto p-6">
          {activeTab === 'upload' && (
            <div className="max-w-4xl mx-auto">
              <UploadCard />
            </div>
          )}
          
          {activeTab === 'simulate' && (
            <div className="max-w-7xl mx-auto">
              <SimulateAudit />
            </div>
          )}
          
          {activeTab === 'report' && (
            <div className="max-w-5xl mx-auto">
              <MarkdownReport />
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
