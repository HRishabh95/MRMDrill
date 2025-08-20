/**
 * MarkdownReport component for displaying audit reports.
 * Renders markdown content with syntax highlighting and download functionality.
 */
'use client'

import React, { useState, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import { FileText, Download, Copy, CheckCircle, Eye, Code, RefreshCw } from 'lucide-react'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { cn } from '@/lib/utils'
import { api, downloadFile, copyToClipboard } from '@/lib/api'
import { useCurrentCard, useReport } from '@/lib/store'

interface MarkdownReportProps {
  className?: string
  reportContent?: string
}

export function MarkdownReport({ className, reportContent: externalContent }: MarkdownReportProps) {
  const [viewMode, setViewMode] = useState<'rendered' | 'source'>('rendered')
  const [copySuccess, setCopySuccess] = useState(false)
  const [isRegenerating, setIsRegenerating] = useState(false)
  
  const currentCard = useCurrentCard()
  const { report, isGenerating } = useReport()
  const reportContent = externalContent || report

  useEffect(() => {
    // Auto-generate report if we have a current card but no report
    if (currentCard && !reportContent && !isGenerating) {
      handleGenerateReport()
    }
  }, [currentCard, reportContent, isGenerating])

  const handleGenerateReport = async () => {
    if (!currentCard) return
    
    setIsRegenerating(true)
    try {
      const response = await api.getReport(currentCard.card_id, 'json')
      // The report will be updated through the store
    } catch (error) {
      console.error('Failed to generate report:', error)
    } finally {
      setIsRegenerating(false)
    }
  }

  const handleDownloadReport = () => {
    if (!reportContent || !currentCard) return
    
    const filename = `mrm_audit_report_${currentCard.model_name.replace(/\s+/g, '_')}_${currentCard.card_id.slice(0, 8)}.md`
    downloadFile(reportContent, filename, 'text/markdown')
  }

  const handleCopyReport = async () => {
    if (!reportContent) return
    
    try {
      await copyToClipboard(reportContent)
      setCopySuccess(true)
      setTimeout(() => setCopySuccess(false), 2000)
    } catch (error) {
      console.error('Failed to copy report:', error)
    }
  }

  const getReportStats = () => {
    if (!reportContent) return null
    
    const lines = reportContent.split('\n').length
    const words = reportContent.split(/\s+/).filter(word => word.length > 0).length
    const chars = reportContent.length
    
    return { lines, words, chars }
  }

  const stats = getReportStats()

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <FileText className="h-5 w-5" />
              Audit Report
            </CardTitle>
            <CardDescription>
              {currentCard 
                ? `MRM audit report for "${currentCard.model_name}"`
                : 'Model audit report'
              }
            </CardDescription>
          </div>
          
          {reportContent && (
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setViewMode(viewMode === 'rendered' ? 'source' : 'rendered')}
              >
                {viewMode === 'rendered' ? (
                  <>
                    <Code className="h-4 w-4 mr-2" />
                    Source
                  </>
                ) : (
                  <>
                    <Eye className="h-4 w-4 mr-2" />
                    Preview
                  </>
                )}
              </Button>
              
              <Button
                variant="outline"
                size="sm"
                onClick={handleCopyReport}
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
                onClick={handleDownloadReport}
              >
                <Download className="h-4 w-4 mr-2" />
                Download
              </Button>
              
              {currentCard && (
                <Button
                  variant="outline"
                  size="sm"
                  onClick={handleGenerateReport}
                  disabled={isRegenerating}
                >
                  {isRegenerating ? (
                    <>
                      <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <RefreshCw className="h-4 w-4 mr-2" />
                      Regenerate
                    </>
                  )}
                </Button>
              )}
            </div>
          )}
        </div>
        
        {/* Report Statistics */}
        {stats && (
          <div className="flex gap-4 pt-2 text-xs text-gray-600">
            <span>{stats.lines} lines</span>
            <span>{stats.words} words</span>
            <span>{stats.chars} characters</span>
          </div>
        )}
      </CardHeader>
      
      <CardContent>
        {isGenerating ? (
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-primary mx-auto mb-4" />
            <p className="text-gray-500">Generating audit report...</p>
          </div>
        ) : !reportContent ? (
          <div className="text-center py-12 text-gray-500">
            <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
            <p>No report available</p>
            {currentCard ? (
              <div className="mt-4">
                <p className="text-sm mb-4">Complete a simulation to generate an audit report</p>
                <Button
                  onClick={handleGenerateReport}
                  disabled={isRegenerating}
                  size="sm"
                >
                  {isRegenerating ? (
                    <>
                      <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                      Generating...
                    </>
                  ) : (
                    <>
                      <FileText className="h-4 w-4 mr-2" />
                      Generate Report
                    </>
                  )}
                </Button>
              </div>
            ) : (
              <p className="text-sm">Upload a model card and run a simulation first</p>
            )}
          </div>
        ) : (
          <div className="space-y-4">
            {viewMode === 'rendered' ? (
              <div className="prose prose-sm max-w-none bg-white/60 backdrop-blur-lg rounded-xl p-6 border border-white/30 shadow-lg">
                <ReactMarkdown
                  components={{
                    // Custom components for better styling
                    h1: ({ children }) => (
                      <h1 className="text-2xl font-bold text-gray-900 mb-4 pb-2 border-b border-white/30 bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
                        {children}
                      </h1>
                    ),
                    h2: ({ children }) => (
                      <h2 className="text-xl font-semibold text-gray-800 mb-3 mt-6 bg-gradient-to-r from-indigo-600 to-blue-600 bg-clip-text text-transparent">
                        {children}
                      </h2>
                    ),
                    h3: ({ children }) => (
                      <h3 className="text-lg font-medium text-gray-700 mb-2 mt-4">
                        {children}
                      </h3>
                    ),
                    table: ({ children }) => (
                      <div className="overflow-x-auto rounded-lg border border-white/30 bg-white/40 backdrop-blur-sm">
                        <table className="min-w-full divide-y divide-white/30">
                          {children}
                        </table>
                      </div>
                    ),
                    th: ({ children }) => (
                      <th className="px-6 py-3 bg-gradient-to-r from-blue-50/80 to-indigo-50/80 text-left text-xs font-medium text-gray-700 uppercase tracking-wider border-b border-white/30">
                        {children}
                      </th>
                    ),
                    td: ({ children }) => (
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-800 border-b border-white/20 bg-white/20">
                        {children}
                      </td>
                    ),
                    blockquote: ({ children }) => (
                      <blockquote className="border-l-4 border-blue-300/60 pl-4 italic text-gray-700 my-4 bg-blue-50/40 py-2 rounded-r-lg backdrop-blur-sm">
                        {children}
                      </blockquote>
                    ),
                    code: ({ children, className }) => {
                      const isInline = !className
                      if (isInline) {
                        return (
                          <code className="bg-white/60 px-1.5 py-0.5 rounded text-sm font-mono border border-white/30 text-purple-700">
                            {children}
                          </code>
                        )
                      }
                      return (
                        <pre className="bg-gray-800/90 text-gray-100 p-4 rounded-lg overflow-x-auto backdrop-blur-lg border border-white/20">
                          <code>{children}</code>
                        </pre>
                      )
                    },
                    ul: ({ children }) => (
                      <ul className="list-disc list-inside space-y-1 ml-4">
                        {children}
                      </ul>
                    ),
                    ol: ({ children }) => (
                      <ol className="list-decimal list-inside space-y-1 ml-4">
                        {children}
                      </ol>
                    ),
                  }}
                >
                  {reportContent}
                </ReactMarkdown>
              </div>
            ) : (
              <div className="bg-gray-800/90 text-gray-100 p-6 rounded-xl overflow-auto backdrop-blur-lg border border-white/20 shadow-lg">
                <pre className="text-sm whitespace-pre-wrap font-mono leading-relaxed">
                  {reportContent}
                </pre>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  )
}
