/**
 * SimulateAudit component for running MRM audit simulations.
 * Handles WebSocket connections and real-time agent interactions.
 */
'use client'

import React, { useState, useRef, useEffect } from 'react'
import { Play, Square, RotateCcw, Wifi, WifiOff, AlertCircle, CheckCircle, ChevronDown, ChevronUp } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { api, type SimulationMessage } from '@/lib/api'
import { useAppStore, useSimulationState, useCurrentCard } from '@/lib/store'

interface SimulateAuditProps {
  className?: string
}

export function SimulateAudit({ className }: SimulateAuditProps) {
  const [numRounds, setNumRounds] = useState(3)
  const [modelCardCollapsed, setModelCardCollapsed] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)
  
  const currentCard = useCurrentCard()
  const {
    isSimulating,
    status,
    simulation,
    transcript,
    wsConnected,
    wsError
  } = useSimulationState()
  
  const {
    startSimulation,
    completeSimulation,
    resetSimulation,
    addMessage,
    setSimulationStatus,
    setWsConnected,
    setWsError,
    setActiveTab
  } = useAppStore()

  // Cleanup WebSocket on unmount
  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close()
      }
    }
  }, [])

  // Auto-scroll transcript to bottom
  useEffect(() => {
    const transcriptElement = document.getElementById('transcript-container')
    if (transcriptElement) {
      transcriptElement.scrollTop = transcriptElement.scrollHeight
    }
  }, [transcript])

  const handleStartSimulation = async () => {
    if (!currentCard) return

    try {
      setWsError(null)
      startSimulation(currentCard.card_id)
      
      // Create WebSocket connection
      wsRef.current = api.createSimulationWebSocket(
        currentCard.card_id,
        numRounds,
        handleWebSocketMessage,
        handleWebSocketError,
        handleWebSocketClose
      )

      // Update connection status when WebSocket opens
      wsRef.current.onopen = () => {
        setWsConnected(true)
        setSimulationStatus('running')
      }

    } catch (error) {
      setWsError(error instanceof Error ? error.message : 'Failed to start simulation')
      setSimulationStatus('error')
    }
  }

  const handleStopSimulation = () => {
    if (wsRef.current) {
      wsRef.current.close()
    }
    resetSimulation()
  }

  const handleResetSimulation = () => {
    handleStopSimulation()
  }

  const handleWebSocketMessage = (message: SimulationMessage) => {
    console.log('WebSocket message:', message)
    
    switch (message.type) {
      case 'connection':
        setWsConnected(true)
        setWsError(null)
        break
        
      case 'simulation_start':
        setSimulationStatus('running')
        addMessage({
          timestamp: new Date().toISOString(),
          role: 'auditor',
          content: `🚀 Starting MRM audit simulation for "${message.model_name}" with ${message.num_rounds} rounds...`,
          message_type: 'system'
        })
        break
        
      case 'agent_message':
        if (message.role && message.content && message.timestamp) {
          addMessage({
            timestamp: message.timestamp,
            role: message.role as any,
            content: message.content,
            message_type: message.message_type || 'text',
            metadata: message.metadata
          })
        }
        break
        
      case 'simulation_complete':
        setSimulationStatus('completed')
        addMessage({
          timestamp: new Date().toISOString(),
          role: 'auditor',
          content: `✅ Simulation completed! Overall Score: ${message.overall_score || 'N/A'}, Risk Rating: ${message.risk_rating || 'N/A'}`,
          message_type: 'system'
        })
        
        if (message.simulation_id) {
          completeSimulation({
            simulation_id: message.simulation_id,
            card_id: currentCard?.card_id || '',
            overall_score: message.overall_score,
            risk_rating: message.risk_rating,
            status: 'completed',
            num_messages: message.num_messages || transcript.length
          })
        }
        
        // Auto-switch to report tab after a short delay
        setTimeout(() => {
          setActiveTab('report')
        }, 2000)
        break
        
      case 'error':
        setWsError(message.message || 'Simulation error occurred')
        setSimulationStatus('error')
        break
    }
  }

  const handleWebSocketError = (error: Event) => {
    console.error('WebSocket error:', error)
    setWsError('Connection error occurred')
    setWsConnected(false)
    setSimulationStatus('error')
  }

  const handleWebSocketClose = (event: CloseEvent) => {
    console.log('WebSocket closed:', event.code, event.reason)
    setWsConnected(false)
    
    if (event.code !== 1000 && status === 'running') {
      // Unexpected closure
      setWsError('Connection lost unexpectedly')
      setSimulationStatus('error')
    }
  }

  const getStatusDisplay = () => {
    switch (status) {
      case 'connecting':
        return { text: 'Connecting...', color: 'yellow', icon: Wifi }
      case 'running':
        return { text: 'Simulation Running', color: 'blue', icon: Play }
      case 'completed':
        return { text: 'Completed', color: 'green', icon: CheckCircle }
      case 'error':
        return { text: 'Error', color: 'red', icon: AlertCircle }
      default:
        return { text: 'Ready', color: 'gray', icon: WifiOff }
    }
  }

  const statusDisplay = getStatusDisplay()
  const StatusIcon = statusDisplay.icon

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <CardTitle className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Play className="h-5 w-5" />
            MRM Audit Simulation
          </div>
          
          {/* Status Indicator */}
          <div className={cn(
            'simulation-status',
            statusDisplay.color === 'yellow' && 'running',
            statusDisplay.color === 'green' && 'completed',
            statusDisplay.color === 'red' && 'failed'
          )}>
            <StatusIcon className="h-3 w-3 mr-1" />
            {statusDisplay.text}
          </div>
        </CardTitle>
        
        <CardDescription>
          {currentCard 
            ? `Run an MRM audit simulation for "${currentCard.model_name}"`
            : 'Please upload a model card first to start simulation'
          }
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {/* Collapsible Model Card Info */}
        {currentCard && (
          <div className="bg-gray-50 border border-gray-200 rounded-lg">
            <button
              onClick={() => setModelCardCollapsed(!modelCardCollapsed)}
              className="w-full p-4 flex items-center justify-between hover:bg-gray-100 transition-colors"
            >
              <h4 className="font-medium text-gray-800">Selected Model Card</h4>
              {modelCardCollapsed ? (
                <ChevronDown className="h-4 w-4 text-gray-600" />
              ) : (
                <ChevronUp className="h-4 w-4 text-gray-600" />
              )}
            </button>
            {!modelCardCollapsed && (
              <div className="px-4 pb-4">
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="font-medium text-gray-600">Model:</span>
                    <p className="text-gray-800">{currentCard.model_name}</p>
                  </div>
                  <div>
                    <span className="font-medium text-gray-600">Type:</span>
                    <p className="text-gray-800">{currentCard.model_type}</p>
                  </div>
                  <div>
                    <span className="font-medium text-gray-600">Owner:</span>
                    <p className="text-gray-800">{currentCard.owner}</p>
                  </div>
                  <div>
                    <span className="font-medium text-gray-600">Business Unit:</span>
                    <p className="text-gray-800">{currentCard.business_unit}</p>
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {/* Simulation Controls */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <label htmlFor="numRounds" className="text-sm font-medium">
              Rounds:
            </label>
            <select
              id="numRounds"
              value={numRounds}
              onChange={(e) => setNumRounds(Number(e.target.value))}
              disabled={isSimulating}
              className="px-3 py-1 border border-gray-300 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-primary"
            >
              <option value={1}>1 Round</option>
              <option value={2}>2 Rounds</option>
              <option value={3}>3 Rounds</option>
              <option value={4}>4 Rounds</option>
              <option value={5}>5 Rounds</option>
            </select>
          </div>

          <div className="flex gap-2 ml-auto">
            {!isSimulating ? (
              <Button
                onClick={handleStartSimulation}
                disabled={!currentCard}
                className="min-w-[120px]"
              >
                <Play className="h-4 w-4 mr-2" />
                Start Simulation
              </Button>
            ) : (
              <Button
                onClick={handleStopSimulation}
                variant="destructive"
                className="min-w-[120px]"
              >
                <Square className="h-4 w-4 mr-2" />
                Stop
              </Button>
            )}
            
            <Button
              onClick={handleResetSimulation}
              variant="outline"
              disabled={isSimulating}
            >
              <RotateCcw className="h-4 w-4 mr-2" />
              Reset
            </Button>
          </div>
        </div>

        {/* WebSocket Error */}
        {wsError && (
          <div className="bg-red-50 border border-red-200 rounded-lg p-4">
            <div className="flex items-start gap-2">
              <AlertCircle className="h-5 w-5 text-red-600 mt-0.5" />
              <div>
                <h4 className="font-medium text-red-800">Connection Error</h4>
                <p className="text-sm text-red-700 mt-1">{wsError}</p>
              </div>
            </div>
          </div>
        )}

        {/* Live Transcript - Enhanced and Bigger */}
        {transcript.length > 0 && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h4 className="font-medium text-gray-800 text-lg">🎙️ Live Transcript</h4>
              <span className="text-sm text-gray-500">{transcript.length} messages</span>
            </div>
            <div
              id="transcript-container"
              className="h-[70vh] min-h-[600px] overflow-y-auto border border-white/30 rounded-xl p-6 space-y-6 scrollbar-thin bg-white/40 backdrop-blur-lg shadow-inner"
            >
              {transcript.map((message, index) => (
                <div
                  key={index}
                  className={cn(
                    'agent-message',
                    message.role === 'mrm_validator' && 'mrm-validator',
                    message.role === 'model_owner' && 'model-owner',
                    message.role === 'auditor' && 'auditor'
                  )}
                >
                  <div className="flex items-start gap-4">
                    <div className="flex-shrink-0">
                      <div className="w-10 h-10 rounded-full bg-gradient-to-br from-blue-100 to-blue-200 flex items-center justify-center">
                        <span className="text-xl">
                          {message.role === 'mrm_validator' && '🔍'}
                          {message.role === 'model_owner' && '👤'}
                          {message.role === 'auditor' && '⚖️'}
                        </span>
                      </div>
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 mb-2">
                        <span className="font-semibold text-base">
                          {message.role === 'mrm_validator' && 'MRM Validator'}
                          {message.role === 'model_owner' && 'Model Owner'}
                          {message.role === 'auditor' && 'Auditor'}
                        </span>
                        <span className="text-sm text-gray-500">
                          {new Date(message.timestamp).toLocaleTimeString()}
                        </span>
                      </div>
                      <div className="text-base prose prose-base max-w-none leading-relaxed">
                        <ReactMarkdown
                          components={{
                            // Enhanced styling for larger transcript messages
                            p: ({ children }) => <p className="mb-3 last:mb-0 leading-relaxed">{children}</p>,
                            h1: ({ children }) => <h1 className="text-lg font-bold mb-2 text-gray-800">{children}</h1>,
                            h2: ({ children }) => <h2 className="text-base font-semibold mb-2 text-gray-800">{children}</h2>,
                            h3: ({ children }) => <h3 className="text-base font-medium mb-1 text-gray-700">{children}</h3>,
                            ul: ({ children }) => <ul className="list-disc list-inside mb-3 space-y-1.5 ml-2">{children}</ul>,
                            ol: ({ children }) => <ol className="list-decimal list-inside mb-3 space-y-1.5 ml-2">{children}</ol>,
                            li: ({ children }) => <li className="text-base leading-relaxed">{children}</li>,
                            strong: ({ children }) => <strong className="font-semibold text-gray-900">{children}</strong>,
                            em: ({ children }) => <em className="italic text-gray-700">{children}</em>,
                            code: ({ children }) => (
                              <code className="bg-black/10 px-2 py-1 rounded text-sm font-mono">
                                {children}
                              </code>
                            ),
                            blockquote: ({ children }) => (
                              <blockquote className="border-l-4 border-blue-400 pl-4 italic text-gray-700 my-3 bg-blue-50/50 py-2 rounded-r">
                                {children}
                              </blockquote>
                            ),
                            // Remove table support since they don't render well
                            table: () => null,
                            th: () => null,
                            td: () => null,
                            tr: () => null,
                            thead: () => null,
                            tbody: () => null
                          }}
                        >
                          {message.content}
                        </ReactMarkdown>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
              
              {/* Loading indicator while simulation is running */}
              {isSimulating && status === 'running' && (
                <div className="flex items-center gap-2 text-gray-500 text-sm">
                  <div className="animate-pulse">⏳</div>
                  Waiting for next agent response...
                </div>
              )}
            </div>
          </div>
        )}

        {/* Help Text */}
        {!currentCard && (
          <div className="text-center py-8 text-gray-500">
            <Play className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>Upload a model card to start the simulation</p>
          </div>
        )}
        
        {currentCard && transcript.length === 0 && !isSimulating && (
          <div className="text-center py-8 text-gray-500">
            <p>Click "Start Simulation" to begin the MRM audit process</p>
          </div>
        )}
      </CardContent>
    </Card>
  )
}
