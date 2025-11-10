import { useAuth, useUser } from '@clerk/clerk-react'
import { useEffect, useState, useCallback } from 'react'
import { createApiClient, getApiClient, type ApiClient } from '@/lib/api'
import {
  verifyTokenWithRetry,
  logAuthDebug,
  dumpAuthState,
  type TokenVerificationResult
} from '@/lib/auth-utils'

interface UseApiState {
  apiClient: ApiClient | null
  isInitialized: boolean
  isReady: boolean
  tokenVerified: boolean
  error: string | null
  retryCount: number
  lastTokenTest: Date | null
  isVerifying: boolean
}

interface UseApiReturn extends UseApiState {
  retry: () => Promise<void>
  getClient: () => ApiClient
}

export function useApi(): UseApiReturn {
  const { getToken, isLoaded: authLoaded, isSignedIn } = useAuth()
  const { isLoaded: userLoaded } = useUser()

  const [state, setState] = useState<UseApiState>({
    apiClient: null,
    isInitialized: false,
    isReady: false,
    tokenVerified: false,
    error: null,
    retryCount: 0,
    lastTokenTest: null,
    isVerifying: false
  })

  const updateState = useCallback((updates: Partial<UseApiState>) => {
    setState(prev => {
      const newState = { ...prev, ...updates }
      logAuthDebug('useApi state update', {
        previous: prev,
        updates,
        new: newState
      })
      return newState
    })
  }, [])

  const verifyAndInitialize = useCallback(async () => {
    if (!authLoaded || !userLoaded || !isSignedIn) {
      logAuthDebug('Skipping verification - auth not ready', {
        authLoaded,
        userLoaded,
        isSignedIn
      })
      updateState({
        apiClient: null,
        isInitialized: false,
        isReady: false,
        tokenVerified: false,
        error: 'Authentication not ready',
        isVerifying: false
      })
      return
    }

    updateState({ isVerifying: true, error: null })

    try {
      logAuthDebug('Starting token verification')

      // Verify token availability with retry logic
      const verificationResult: TokenVerificationResult = await verifyTokenWithRetry(
        () => getToken(),
        { maxAttempts: 3, baseDelay: 1000, maxDelay: 8000, backoffMultiplier: 2 },
        5000 // 5 second timeout
      )

      if (!verificationResult.success) {
        const errorMessage = verificationResult.error || 'Token verification failed'
        logAuthDebug('Token verification failed', verificationResult)

        updateState({
          tokenVerified: false,
          isInitialized: false,
          isReady: false,
          error: errorMessage,
          lastTokenTest: verificationResult.timestamp,
          retryCount: state.retryCount + 1,
          isVerifying: false
        })
        return
      }

      logAuthDebug('Token verification successful', {
        tokenLength: verificationResult.token?.length,
        timestamp: verificationResult.timestamp
      })

      // Create API client with verified token getter
      const client = createApiClient(() => {
        return getToken().catch(error => {
          logAuthDebug('Token retrieval failed in API client', error)
          return null
        })
      })

      updateState({
        apiClient: client,
        isInitialized: true,
        isReady: true,
        tokenVerified: true,
        error: null,
        lastTokenTest: verificationResult.timestamp,
        isVerifying: false
      })

      logAuthDebug('API client initialized successfully')

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : String(error)
      logAuthDebug('Verification process failed', { error: errorMessage })

      updateState({
        tokenVerified: false,
        isInitialized: false,
        isReady: false,
        error: errorMessage,
        lastTokenTest: new Date(),
        retryCount: state.retryCount + 1,
        isVerifying: false
      })
    }
  }, [authLoaded, userLoaded, isSignedIn, getToken, state.retryCount, updateState])

  const retry = useCallback(async () => {
    logAuthDebug('Manual retry initiated')
    await verifyAndInitialize()
  }, [verifyAndInitialize])

  // Main effect for authentication state changes
  useEffect(() => {
    logAuthDebug('useApi effect triggered', {
      authLoaded,
      userLoaded,
      isSignedIn,
      currentState: state
    })

    // Reset state when user signs out
    if (authLoaded && !isSignedIn) {
      updateState({
        apiClient: null,
        isInitialized: false,
        isReady: false,
        tokenVerified: false,
        error: null,
        retryCount: 0,
        lastTokenTest: null,
        isVerifying: false
      })
      return
    }

    // Only proceed if not already verifying and conditions are met
    if (!state.isVerifying && authLoaded && userLoaded && isSignedIn && !state.isReady) {
      verifyAndInitialize()
    }
  }, [authLoaded, userLoaded, isSignedIn, state.isVerifying, state.isReady, verifyAndInitialize, updateState])

  // Debug state dump in development
  useEffect(() => {
    if (import.meta.env.DEV) {
      dumpAuthState({
        'Clerk Auth Loaded': authLoaded,
        'User Loaded': userLoaded,
        'Is Signed In': isSignedIn,
        'Token Verified': state.tokenVerified,
        'API Client Ready': state.isReady,
        'Is Verifying': state.isVerifying,
        'Error': state.error,
        'Retry Count': state.retryCount,
        'Last Token Test': state.lastTokenTest?.toISOString()
      })
    }
  }, [authLoaded, userLoaded, isSignedIn, state])

  return {
    ...state,
    retry,
    getClient: () => {
      if (!state.isInitialized || !state.apiClient) {
        throw new Error('API client not initialized. Check isReady before calling getClient.')
      }
      return state.apiClient
    }
  }
}

// Hook for getting the API client (assumes it's already initialized)
export function useApiClient(): ApiClient {
  try {
    return getApiClient()
  } catch (error) {
    throw new Error('API client not initialized. Make sure to call useApi() first.')
  }
}