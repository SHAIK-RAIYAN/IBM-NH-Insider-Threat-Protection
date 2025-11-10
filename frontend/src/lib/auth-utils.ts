/**
 * Authentication utilities for handling Clerk token verification and retry logic
 */

import { securityLogger } from './security-logger'

export enum AuthError {
    CLERK_NOT_LOADED = 'clerk_not_loaded',
    USER_NOT_SIGNED_IN = 'user_not_signed_in',
    TOKEN_RETRIEVAL_FAILED = 'token_retrieval_failed',
    TOKEN_EXPIRED = 'token_expired',
    NETWORK_ERROR = 'network_error',
    TIMEOUT_ERROR = 'timeout_error',
    UNKNOWN_ERROR = 'unknown_error'
}

export interface AuthErrorDetails {
    type: AuthError
    message: string
    timestamp: Date
    retryable: boolean
    context?: Record<string, any>
}

export interface TokenVerificationResult {
    success: boolean
    token: string | null
    error: string | null
    timestamp: Date
    errorDetails?: AuthErrorDetails
}

export interface RetryConfig {
    maxAttempts: number
    baseDelay: number
    maxDelay: number
    backoffMultiplier: number
}

const DEFAULT_RETRY_CONFIG: RetryConfig = {
    maxAttempts: 3,
    baseDelay: 1000, // 1 second
    maxDelay: 8000, // 8 seconds
    backoffMultiplier: 2
}

/**
 * Creates a promise that rejects after the specified timeout
 */
function createTimeoutPromise(timeoutMs: number): Promise<never> {
    return new Promise((_, reject) => {
        setTimeout(() => {
            reject(new Error(`Operation timed out after ${timeoutMs}ms`))
        }, timeoutMs)
    })
}

/**
 * Implements exponential backoff retry logic for authentication operations
 */
export async function retryWithBackoff<T>(
    operation: () => Promise<T>,
    config: RetryConfig = DEFAULT_RETRY_CONFIG
): Promise<T> {
    let lastError: Error | null = null

    for (let attempt = 1; attempt <= config.maxAttempts; attempt++) {
        try {
            return await operation()
        } catch (error) {
            lastError = error instanceof Error ? error : new Error(String(error))

            // Don't retry on the last attempt
            if (attempt === config.maxAttempts) {
                break
            }

            // Calculate delay with exponential backoff
            const delay = Math.min(
                config.baseDelay * Math.pow(config.backoffMultiplier, attempt - 1),
                config.maxDelay
            )

            console.warn(`Auth operation failed (attempt ${attempt}/${config.maxAttempts}), retrying in ${delay}ms:`, lastError.message)

            // Wait before retrying
            await new Promise(resolve => setTimeout(resolve, delay))
        }
    }

    throw lastError || new Error('All retry attempts failed')
}

/**
 * Verifies that Clerk's getToken function is available and returns a valid token
 */
export async function verifyTokenAvailability(
    getToken: () => Promise<string | null>,
    timeoutMs: number = 5000
): Promise<TokenVerificationResult> {
    const timestamp = new Date()
    const startTime = Date.now()

    // Log token verification attempt
    securityLogger.logTokenEvent('verification_start', true, { timeoutMs })

    try {
        // Race between token retrieval and timeout
        const token = await Promise.race([
            getToken(),
            createTimeoutPromise(timeoutMs)
        ])

        const duration = Date.now() - startTime

        if (!token) {
            const errorDetails: AuthErrorDetails = {
                type: AuthError.TOKEN_RETRIEVAL_FAILED,
                message: 'Token retrieval returned null or undefined',
                timestamp,
                retryable: true,
                context: { timeoutMs, duration }
            }

            securityLogger.logAuthTiming('token_verification', duration, false, {
                error: errorDetails.message,
                timeoutMs
            })

            return {
                success: false,
                token: null,
                error: errorDetails.message,
                timestamp,
                errorDetails
            }
        }

        // Validate token format (should be a non-empty string)
        if (typeof token !== 'string' || token.trim().length === 0) {
            const errorDetails: AuthErrorDetails = {
                type: AuthError.TOKEN_RETRIEVAL_FAILED,
                message: 'Token is not a valid string',
                timestamp,
                retryable: true,
                context: { tokenType: typeof token, tokenLength: token?.length, duration }
            }

            securityLogger.logAuthTiming('token_verification', duration, false, {
                error: errorDetails.message,
                tokenType: typeof token
            })

            return {
                success: false,
                token: null,
                error: errorDetails.message,
                timestamp,
                errorDetails
            }
        }

        // Log successful token verification
        securityLogger.logAuthTiming('token_verification', duration, true, {
            tokenLength: token.length,
            timeoutMs
        })

        securityLogger.logTokenEvent('verification_success', true, {
            duration,
            tokenLength: token.length
        })

        return {
            success: true,
            token,
            error: null,
            timestamp
        }

    } catch (error) {
        const duration = Date.now() - startTime
        const errorMessage = error instanceof Error ? error.message : String(error)
        let errorType = AuthError.UNKNOWN_ERROR

        if (errorMessage.includes('timed out')) {
            errorType = AuthError.TIMEOUT_ERROR
        } else if (errorMessage.includes('network') || errorMessage.includes('fetch')) {
            errorType = AuthError.NETWORK_ERROR
        } else if (errorMessage.includes('expired')) {
            errorType = AuthError.TOKEN_EXPIRED
        }

        const errorDetails: AuthErrorDetails = {
            type: errorType,
            message: errorMessage,
            timestamp,
            retryable: errorType !== AuthError.TOKEN_EXPIRED,
            context: { timeoutMs, originalError: errorMessage, duration }
        }

        securityLogger.logAuthTiming('token_verification', duration, false, {
            error: errorMessage,
            errorType,
            timeoutMs
        })

        securityLogger.logTokenEvent('verification_failed', false, {
            error: errorMessage,
            errorType,
            duration
        })

        return {
            success: false,
            token: null,
            error: errorMessage,
            timestamp,
            errorDetails
        }
    }
}

/**
 * Verifies token availability with retry logic
 */
export async function verifyTokenWithRetry(
    getToken: () => Promise<string | null>,
    retryConfig: RetryConfig = DEFAULT_RETRY_CONFIG,
    timeoutMs: number = 5000
): Promise<TokenVerificationResult> {
    try {
        return await retryWithBackoff(
            () => verifyTokenAvailability(getToken, timeoutMs),
            retryConfig
        )
    } catch (error) {
        const errorMessage = error instanceof Error ? error.message : String(error)
        const errorDetails: AuthErrorDetails = {
            type: AuthError.TOKEN_RETRIEVAL_FAILED,
            message: `Token verification failed after ${retryConfig.maxAttempts} attempts: ${errorMessage}`,
            timestamp: new Date(),
            retryable: false,
            context: { retryConfig, timeoutMs, finalError: errorMessage }
        }

        return {
            success: false,
            token: null,
            error: errorDetails.message,
            timestamp: new Date(),
            errorDetails
        }
    }
}

/**
 * Development-only logging utility for authentication debugging
 */
export function logAuthDebug(message: string, data?: any) {
    if (import.meta.env.DEV) {
        console.log(`[AUTH DEBUG] ${message}`, data || '')
    }
}

/**
 * Development-only authentication state dump for debugging
 */
export function dumpAuthState(state: Record<string, any>) {
    if (import.meta.env.DEV) {
        console.group('[AUTH STATE DUMP]')
        Object.entries(state).forEach(([key, value]) => {
            console.log(`${key}:`, value)
        })
        console.groupEnd()
    }
}