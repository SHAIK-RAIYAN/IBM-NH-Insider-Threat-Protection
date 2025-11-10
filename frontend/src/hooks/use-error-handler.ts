import { useState, useCallback } from 'react'
import { useToast } from '@/hooks/use-toast'

interface ErrorHandlerOptions {
  maxRetries?: number
  retryDelay?: number
  showToast?: boolean
}

interface ErrorState {
  error: string | null
  isRetrying: boolean
  retryCount: number
}

export function useErrorHandler(options: ErrorHandlerOptions = {}) {
  const { maxRetries = 3, retryDelay = 1000, showToast = true } = options
  const { toast } = useToast()
  
  const [errorState, setErrorState] = useState<ErrorState>({
    error: null,
    isRetrying: false,
    retryCount: 0
  })

  const handleError = useCallback((error: unknown, context?: string) => {
    const errorMessage = error instanceof Error ? error.message : 'An unexpected error occurred'
    
    setErrorState(prev => ({
      ...prev,
      error: errorMessage
    }))

    if (showToast) {
      toast({
        title: 'Error',
        description: context ? `${context}: ${errorMessage}` : errorMessage,
        variant: 'destructive'
      })
    }

    console.error('Error handled:', error, context)
  }, [showToast, toast])

  const retryOperation = useCallback(async <T>(
    operation: () => Promise<T>,
    context?: string
  ): Promise<T | null> => {
    setErrorState(prev => ({ ...prev, isRetrying: true }))

    for (let attempt = 0; attempt <= maxRetries; attempt++) {
      try {
        const result = await operation()
        setErrorState({ error: null, isRetrying: false, retryCount: 0 })
        return result
      } catch (error) {
        if (attempt === maxRetries) {
          handleError(error, context)
          setErrorState(prev => ({ 
            ...prev, 
            isRetrying: false, 
            retryCount: attempt + 1 
          }))
          return null
        }
        
        // Wait before retrying
        await new Promise(resolve => setTimeout(resolve, retryDelay * (attempt + 1)))
      }
    }

    return null
  }, [maxRetries, retryDelay, handleError])

  const clearError = useCallback(() => {
    setErrorState({ error: null, isRetrying: false, retryCount: 0 })
  }, [])

  return {
    error: errorState.error,
    isRetrying: errorState.isRetrying,
    retryCount: errorState.retryCount,
    handleError,
    retryOperation,
    clearError
  }
}