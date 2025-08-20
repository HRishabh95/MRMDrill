/**
 * UploadCard component for model card file upload with drag-and-drop.
 * Supports YAML and JSON files with preview functionality.
 */
'use client'

import React, { useState, useCallback, useEffect } from 'react'
import { useDropzone } from 'react-dropzone'
import { Upload, FileText, AlertCircle, CheckCircle, X, Trash2, Play } from 'lucide-react'
import yaml from 'js-yaml'

import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { cn, formatFileSize, getFileExtension } from '@/lib/utils'
import { api, validateModelCard, readFileAsText } from '@/lib/api'
import { useAppStore } from '@/lib/store'

interface UploadCardProps {
  className?: string
}

export function UploadCard({ className }: UploadCardProps) {
  const [file, setFile] = useState<File | null>(null)
  const [fileContent, setFileContent] = useState<string>('')
  const [parsedData, setParsedData] = useState<any>(null)
  const [validationErrors, setValidationErrors] = useState<string[]>([])
  const [isUploading, setIsUploading] = useState(false)
  const [uploadError, setUploadError] = useState<string | null>(null)
  const [existingCards, setExistingCards] = useState<any[]>([])
  const [isLoadingCards, setIsLoadingCards] = useState(false)
  const [deleteError, setDeleteError] = useState<string | null>(null)
  
  const { addModelCard, removeModelCard, setCurrentCard, setActiveTab } = useAppStore()

  // Load existing cards on component mount
  useEffect(() => {
    loadExistingCards()
  }, [])

  const loadExistingCards = async () => {
    setIsLoadingCards(true)
    try {
      const response = await api.listModelCards()
      setExistingCards(response.cards || [])
    } catch (error) {
      console.error('Failed to load existing cards:', error)
    } finally {
      setIsLoadingCards(false)
    }
  }

  const handleDeleteCard = async (cardId: string, modelName: string) => {
    if (!confirm(`Are you sure you want to delete "${modelName}"? This will also delete all associated simulations and reports.`)) {
      return
    }

    setDeleteError(null)
    try {
      await api.deleteModelCard(cardId)
      
      // Remove from local state
      setExistingCards(cards => cards.filter(card => card.card_id !== cardId))
      
      // Remove from store
      removeModelCard(cardId)
      
      // Reload cards to ensure consistency
      await loadExistingCards()
      
    } catch (error) {
      setDeleteError(`Failed to delete ${modelName}: ${error instanceof Error ? error.message : 'Unknown error'}`)
    }
  }

  const handleSelectCard = (card: any) => {
    setCurrentCard({
      card_id: card.card_id,
      model_name: card.model_name,
      model_type: card.model_type,
      owner: card.owner,
      business_unit: card.business_unit
    })
    setActiveTab('simulate')
  }

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const uploadedFile = acceptedFiles[0]
    if (!uploadedFile) return

    setFile(uploadedFile)
    setUploadError(null)
    setValidationErrors([])
    setParsedData(null)

    try {
      // Read file content
      const content = await readFileAsText(uploadedFile)
      setFileContent(content)

      // Parse based on file extension
      const extension = getFileExtension(uploadedFile.name)
      let parsed: any

      if (extension === 'json') {
        parsed = JSON.parse(content)
      } else if (extension === 'yaml' || extension === 'yml') {
        parsed = yaml.load(content)
      } else {
        throw new Error('Unsupported file format')
      }

      setParsedData(parsed)

      // Validate model card structure
      const errors = validateModelCard(parsed)
      setValidationErrors(errors)

    } catch (error) {
      setUploadError(`Failed to parse file: ${error instanceof Error ? error.message : 'Unknown error'}`)
    }
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/json': ['.json'],
      'application/x-yaml': ['.yaml', '.yml'],
      'text/yaml': ['.yaml', '.yml'],
    },
    maxFiles: 1,
    maxSize: 5 * 1024 * 1024, // 5MB
  })

  const handleUpload = async () => {
    if (!file || validationErrors.length > 0) return

    setIsUploading(true)
    setUploadError(null)

    try {
      const result = await api.uploadModelCard(file)
      
      // Add to store
      addModelCard({
        card_id: result.card_id,
        model_name: result.model_name,
        model_type: result.model_type,
        owner: result.owner,
        business_unit: result.business_unit,
      })

      // Clear form
      setFile(null)
      setFileContent('')
      setParsedData(null)
      setValidationErrors([])
      
      // Reload existing cards
      await loadExistingCards()
      
      // Switch to simulate tab
      setActiveTab('simulate')
      
    } catch (error) {
      setUploadError(error instanceof Error ? error.message : 'Upload failed')
    } finally {
      setIsUploading(false)
    }
  }

  const clearFile = () => {
    setFile(null)
    setFileContent('')
    setParsedData(null)
    setValidationErrors([])
    setUploadError(null)
  }

  const isValid = file && validationErrors.length === 0 && parsedData

  return (
    <Card className={cn('w-full', className)}>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Upload className="h-5 w-5" />
          Upload Model Card
        </CardTitle>
        <CardDescription>
          Upload a YAML or JSON model card file to start the MRM audit simulation.
          The file will be validated against the required schema.
        </CardDescription>
      </CardHeader>
      
      <CardContent className="space-y-6">
        {/* Upload Area */}
        <div
          {...getRootProps()}
          className={cn(
            'file-upload-area cursor-pointer',
            isDragActive && 'dragover',
            file && 'border-solid border-green-300 bg-green-50'
          )}
        >
          <input {...getInputProps()} />
          
          {file ? (
            <div className="flex flex-col items-center space-y-2">
              <FileText className="h-12 w-12 text-green-600" />
              <div className="text-center">
                <p className="font-medium text-green-800">{file.name}</p>
                <p className="text-sm text-green-600">
                  {formatFileSize(file.size)} • {getFileExtension(file.name).toUpperCase()}
                </p>
              </div>
              <Button
                variant="outline"
                size="sm"
                onClick={(e) => {
                  e.stopPropagation()
                  clearFile()
                }}
                className="mt-2"
              >
                <X className="h-4 w-4 mr-1" />
                Remove
              </Button>
            </div>
          ) : (
            <div className="flex flex-col items-center space-y-4">
              <Upload className="h-12 w-12 text-gray-400" />
              <div className="text-center">
                <p className="text-lg font-medium">
                  {isDragActive ? 'Drop the file here' : 'Drag & drop a model card'}
                </p>
                <p className="text-sm text-gray-500">
                  or click to browse • Supports JSON, YAML files
                </p>
              </div>
            </div>
          )}
        </div>

        {/* Validation Results */}
        {file && (
          <div className="space-y-4">
            {/* Validation Status */}
            <div className="flex items-center gap-2">
              {validationErrors.length === 0 ? (
                <>
                  <CheckCircle className="h-5 w-5 text-green-600" />
                  <span className="text-green-800 font-medium">Validation passed</span>
                </>
              ) : (
                <>
                  <AlertCircle className="h-5 w-5 text-red-600" />
                  <span className="text-red-800 font-medium">
                    {validationErrors.length} validation error(s)
                  </span>
                </>
              )}
            </div>

            {/* Validation Errors */}
            {validationErrors.length > 0 && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <h4 className="font-medium text-red-800 mb-2">Validation Errors:</h4>
                <ul className="space-y-1">
                  {validationErrors.map((error, index) => (
                    <li key={index} className="text-sm text-red-700 flex items-start gap-2">
                      <AlertCircle className="h-4 w-4 mt-0.5 flex-shrink-0" />
                      {error}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Upload Error */}
            {uploadError && (
              <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                <div className="flex items-start gap-2">
                  <AlertCircle className="h-5 w-5 text-red-600 mt-0.5" />
                  <div>
                    <h4 className="font-medium text-red-800">Upload Error</h4>
                    <p className="text-sm text-red-700 mt-1">{uploadError}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Model Card Preview */}
            {parsedData && (
              <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
                <h4 className="font-medium text-gray-800 mb-3">Model Card Preview</h4>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="font-medium text-gray-600">Model Name:</span>
                    <p className="text-gray-800">{parsedData.model_name || 'N/A'}</p>
                  </div>
                  <div>
                    <span className="font-medium text-gray-600">Version:</span>
                    <p className="text-gray-800">{parsedData.model_version || 'N/A'}</p>
                  </div>
                  <div>
                    <span className="font-medium text-gray-600">Type:</span>
                    <p className="text-gray-800">{parsedData.model_type || 'N/A'}</p>
                  </div>
                  <div>
                    <span className="font-medium text-gray-600">Owner:</span>
                    <p className="text-gray-800">{parsedData.owner || 'N/A'}</p>
                  </div>
                  <div className="md:col-span-2">
                    <span className="font-medium text-gray-600">Business Unit:</span>
                    <p className="text-gray-800">{parsedData.business_unit || 'N/A'}</p>
                  </div>
                  <div className="md:col-span-2">
                    <span className="font-medium text-gray-600">Description:</span>
                    <p className="text-gray-800 line-clamp-3">{parsedData.description || 'N/A'}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Upload Button */}
            <div className="flex justify-end">
              <Button
                onClick={handleUpload}
                disabled={!isValid || isUploading}
                className="min-w-[120px]"
              >
                {isUploading ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2" />
                    Uploading...
                  </>
                ) : (
                  <>
                    <Upload className="h-4 w-4 mr-2" />
                    Upload & Continue
                  </>
                )}
              </Button>
            </div>
          </div>
        )}

        {/* Existing Model Cards Section */}
        <div className="mt-8">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-800">Existing Model Cards</h3>
            <Button
              variant="outline"
              size="sm"
              onClick={loadExistingCards}
              disabled={isLoadingCards}
            >
              {isLoadingCards ? 'Loading...' : 'Refresh'}
            </Button>
          </div>

          {/* Delete Error */}
          {deleteError && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
              <div className="flex items-start gap-2">
                <AlertCircle className="h-5 w-5 text-red-600 mt-0.5" />
                <div>
                  <h4 className="font-medium text-red-800">Delete Error</h4>
                  <p className="text-sm text-red-700 mt-1">{deleteError}</p>
                </div>
              </div>
            </div>
          )}

          {/* Cards List */}
          {isLoadingCards ? (
            <div className="text-center py-8 text-gray-500">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-gray-300 mx-auto mb-4" />
              <p>Loading existing cards...</p>
            </div>
          ) : existingCards.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              <FileText className="h-12 w-12 mx-auto mb-4 text-gray-300" />
              <p>No model cards found</p>
              <p className="text-sm">Upload your first model card to get started</p>
            </div>
          ) : (
            <div className="grid gap-4">
              {existingCards.map((card) => (
                <div
                  key={card.card_id}
                  className="bg-white border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h4 className="font-medium text-gray-800 mb-1">{card.model_name}</h4>
                      <div className="grid grid-cols-2 gap-4 text-sm text-gray-600 mb-3">
                        <div>
                          <span className="font-medium">Type:</span> {card.model_type}
                        </div>
                        <div>
                          <span className="font-medium">Owner:</span> {card.owner}
                        </div>
                        <div>
                          <span className="font-medium">Business Unit:</span> {card.business_unit}
                        </div>
                        <div>
                          <span className="font-medium">Created:</span>{' '}
                          {card.created_at ? new Date(card.created_at).toLocaleDateString() : 'N/A'}
                        </div>
                      </div>
                    </div>
                    
                    <div className="flex gap-2 ml-4">
                      <Button
                        size="sm"
                        onClick={() => handleSelectCard(card)}
                        className="min-w-[100px]"
                      >
                        <Play className="h-4 w-4 mr-2" />
                        Simulate
                      </Button>
                      <Button
                        size="sm"
                        variant="destructive"
                        onClick={() => handleDeleteCard(card.card_id, card.model_name)}
                      >
                        <Trash2 className="h-4 w-4" />
                      </Button>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </CardContent>
    </Card>
  )
}
