/**
 * TranscriptViewer component for displaying agent conversation transcript.
 * Shows the complete history of MRM Validator, Model Owner, and Auditor interactions.
 */
'use client'

import React, { useEffect, useRef } from 'react'
import { MessageSquare, Download, Copy, CheckCircle } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { cn, formatDateTime, getAgentName, getAgentEmoji } from '@/lib/utils'
import { downloadFile, copyToClipboard } from '@/lib/api'
import { useSimulationState } from '@/lib/store'
import type { AgentMessage } from '@/lib/store'

interface TranscriptViewerProps {
  className?: string
  messages?: AgentMessage[]
  autoScroll?: boolean
}

export function TranscriptViewer({ 
  className, 
  messages: externalMessages,
  autoScroll = true 
}: TranscriptViewerProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [copySuccess, setCopySuccess] = React.useState(false)
  
  const { transcript } = useSimulationState()
  const messages = externalMessages || transcript

  // Auto-scroll to bottom when new messages arrive
  useEffect(() => {
    if (autoScroll && containerRef.current) {
      containerRef.current.scrollTop = containerRef.current.scrollHeight
    }
  }, [messages, autoScroll])

  const handleDownloadTranscript = () => {
    const transcriptText = messages
      .map(msg => {
        const timestamp = formatDateTime(msg.timestamp)
        const role = getAgentName(msg.role)
        return `[${timestamp}] ${role}:\n${msg.content}\n`
      })
      .join('\n')
    
    const filename = `mrm_transcript_${new Date().toISOString().split('T')[0]}.txt`
    downloadFile(transcriptText, filename, 'text/plain')
  }

  const handleCopyTranscript = async () => {
    const transcriptText = messages
      .map(msg => {
        const role = getAgentName(msg.role)
        return `${role}: ${msg.content}`
      })
      .join('\n\n')
    
    try {
      await copyToClipboard(transcriptText)
      setCopySuccess(true)
      setTimeout(() => setCopySuccess(false), 2000)
    } catch (error) {
      console.error('Failed to copy transcript:', error)
    }
  }

  const getMessageStats = () => {
    const stats = {
      total: messages.length,
      mrm_validator: 0,
      model_owner: 0,
      auditor: 0
    }
    
    messages.forEach(msg => {
      if (msg.role in stats) {
        stats[msg.role as keyof typeof stats]++
      }
    })
    
    return stats
  }

  const stats = getMessageStats()

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <MessageSquare className="h-5 w-5" />
              Simulation Transcript
            </CardTitle>
            <CardDescription>
              Complete conversation history between agents ({stats.total} messages)
            </CardDescription>
          </div>
          
          {messages.length > 0 && (
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={handleCopyTranscript}
                disabled={copySuccess}
              >
                {copySuccess ? (
                  <>
                    <CheckCircle className="h-4 w-4 mr-2" />
                    Copied!
                  </>
                ) : (
                  <>
                    <Copy className="h-4 w-4 mr-2" />
                    Copy
                  </>
                )}
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={handleDownloadTranscript}
              >
                <Download className="h-4 w-4 mr-2" />
                Download
              </Button>
            </div>
          )}
        </div>
        
        {/* Message Statistics */}
        {messages.length > 0 && (
          <div className="flex gap-4 pt-2 text-xs text-gray-600">
            <span className="flex items-center gap-1">
              🔍 MRM Validator: {stats.mrm_validator}
            </span>
            <span className="flex items-center gap-1">
              👤 Model Owner: {stats.model_owner}
            </span>
            <span className="flex items-center gap-1">
              ⚖️ Auditor: {stats.auditor}
            </span>
          </div>
        )}
      </CardHeader>
      
      <CardContent>
        {messages.length === 0 ? (
          <div className="text-center py-12 text-gray-500">
            <MessageSquare className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>No messages yet</p>
            <p className="text-sm">Start a simulation to see the conversation transcript</p>
          </div>
        ) : (
          <div
            ref={containerRef}
            className="h-96 overflow-y-auto border border-white/30 rounded-xl p-6 space-y-4 scrollbar-thin bg-white/40 backdrop-blur-lg shadow-inner"
          >
            {messages.map((message, index) => (
              <TranscriptMessage
                key={index}
                message={message}
                isLast={index === messages.length - 1}
              />
            ))}
          </div>
        )}
      </CardContent>
    </Card>
  )
}

interface TranscriptMessageProps {
  message: AgentMessage
  isLast?: boolean
}

function TranscriptMessage({ message, isLast }: TranscriptMessageProps) {
  const agentName = getAgentName(message.role)
  const agentEmoji = getAgentEmoji(message.role)
  
  return (
    <div
      className={cn(
        'agent-message transition-all duration-300',
        message.role === 'mrm_validator' && 'mrm-validator',
        message.role === 'model_owner' && 'model-owner',
        message.role === 'auditor' && 'auditor',
        isLast && 'ring-2 ring-blue-200'
      )}
    >
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0">
          <span className="text-lg" title={agentName}>
            {agentEmoji}
          </span>
        </div>
        
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className="font-medium text-sm">
              {agentName}
            </span>
            <span className="text-xs text-gray-500">
              {formatDateTime(message.timestamp)}
            </span>
            {message.message_type && message.message_type !== 'text' && (
              <span className="text-xs bg-gray-200 px-2 py-0.5 rounded">
                {message.message_type}
              </span>
            )}
          </div>
          
          <div className="text-sm prose prose-sm max-w-none leading-relaxed">
            <ReactMarkdown
              components={{
                // Inline styling for transcript messages
                p: ({ children }) => <p className="mb-2 last:mb-0">{children}</p>,
                h1: ({ children }) => <h1 className="text-base font-semibold mb-1">{children}</h1>,
                h2: ({ children }) => <h2 className="text-sm font-semibold mb-1">{children}</h2>,
                h3: ({ children }) => <h3 className="text-sm font-medium mb-1">{children}</h3>,
                ul: ({ children }) => <ul className="list-disc list-inside mb-2 space-y-1">{children}</ul>,
                ol: ({ children }) => <ol className="list-decimal list-inside mb-2 space-y-1">{children}</ol>,
                li: ({ children }) => <li className="text-sm">{children}</li>,
                strong: ({ children }) => <strong className="font-semibold">{children}</strong>,
                em: ({ children }) => <em className="italic">{children}</em>,
                code: ({ children }) => (
                  <code className="bg-black/10 px-1 py-0.5 rounded text-xs font-mono">
                    {children}
                  </code>
                ),
                blockquote: ({ children }) => (
                  <blockquote className="border-l-2 border-gray-400 pl-2 italic text-gray-700 my-2">
                    {children}
                  </blockquote>
                ),
                table: ({ children }) => (
                  <div className="overflow-x-auto rounded border border-white/30 bg-white/20 my-2">
                    <table className="min-w-full text-xs">{children}</table>
                  </div>
                ),
                th: ({ children }) => (
                  <th className="px-2 py-1 bg-white/30 text-left font-semibold border-b border-white/30">
                    {children}
                  </th>
                ),
                td: ({ children }) => (
                  <td className="px-2 py-1 border-b border-white/20">
                    {children}
                  </td>
                )
              }}
            >
              {message.content}
            </ReactMarkdown>
          </div>
          
          {/* Metadata */}
          {message.metadata && Object.keys(message.metadata).length > 0 && (
            <details className="mt-2">
              <summary className="text-xs text-gray-500 cursor-pointer hover:text-gray-700">
                Show metadata
              </summary>
              <pre className="text-xs bg-gray-100 p-2 rounded mt-1 overflow-x-auto">
                {JSON.stringify(message.metadata, null, 2)}
              </pre>
            </details>
          )}
        </div>
      </div>
    </div>
  )
}
