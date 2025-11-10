import { securityLogger } from './security-logger'

export interface ValidationResult {
  isValid: boolean
  errors: string[]
  sanitizedValue?: any
}

export class InputValidator {
  // Email validation
  static validateEmail(email: string): ValidationResult {
    const errors: string[] = []
    
    if (!email || typeof email !== 'string') {
      errors.push('Email is required')
      return { isValid: false, errors }
    }

    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/
    if (!emailRegex.test(email)) {
      errors.push('Invalid email format')
    }

    if (email.length > 254) {
      errors.push('Email is too long')
    }

    const isValid = errors.length === 0
    if (!isValid) {
      securityLogger.logError('input_validation_failed', 'Email validation failed', { email: email.substring(0, 10) + '...' })
    }

    return {
      isValid,
      errors,
      sanitizedValue: isValid ? email.toLowerCase().trim() : undefined
    }
  }

  // User ID validation (UUID format)
  static validateUserId(userId: string): ValidationResult {
    const errors: string[] = []
    
    if (!userId || typeof userId !== 'string') {
      errors.push('User ID is required')
      return { isValid: false, errors }
    }

    const uuidRegex = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i
    if (!uuidRegex.test(userId)) {
      errors.push('Invalid user ID format')
    }

    const isValid = errors.length === 0
    if (!isValid) {
      securityLogger.logError('input_validation_failed', 'User ID validation failed', { userId: userId.substring(0, 8) + '...' })
    }

    return {
      isValid,
      errors,
      sanitizedValue: isValid ? userId.toLowerCase() : undefined
    }
  }

  // Generic string sanitization
  static sanitizeString(input: string, maxLength: number = 1000): ValidationResult {
    const errors: string[] = []
    
    if (typeof input !== 'string') {
      errors.push('Input must be a string')
      return { isValid: false, errors }
    }

    if (input.length > maxLength) {
      errors.push(`Input exceeds maximum length of ${maxLength} characters`)
    }

    // Remove potentially dangerous characters
    const sanitized = input
      .replace(/<script\b[^<]*(?:(?!<\/script>)<[^<]*)*<\/script>/gi, '') // Remove script tags
      .replace(/javascript:/gi, '') // Remove javascript: protocol
      .replace(/on\w+\s*=/gi, '') // Remove event handlers
      .trim()

    const isValid = errors.length === 0

    return {
      isValid,
      errors,
      sanitizedValue: sanitized
    }
  }

  // Validate search/filter parameters
  static validateSearchParams(params: Record<string, any>): ValidationResult {
    const errors: string[] = []
    const sanitizedParams: Record<string, any> = {}

    for (const [key, value] of Object.entries(params)) {
      // Validate key names (only allow alphanumeric and underscore)
      if (!/^[a-zA-Z_][a-zA-Z0-9_]*$/.test(key)) {
        errors.push(`Invalid parameter name: ${key}`)
        continue
      }

      // Sanitize string values
      if (typeof value === 'string') {
        const result = this.sanitizeString(value, 100)
        if (!result.isValid) {
          errors.push(`Invalid value for ${key}: ${result.errors.join(', ')}`)
        } else {
          sanitizedParams[key] = result.sanitizedValue
        }
      } else if (typeof value === 'number' && isFinite(value)) {
        sanitizedParams[key] = value
      } else if (typeof value === 'boolean') {
        sanitizedParams[key] = value
      } else {
        errors.push(`Unsupported parameter type for ${key}`)
      }
    }

    const isValid = errors.length === 0
    if (!isValid) {
      securityLogger.logError('input_validation_failed', 'Search params validation failed', { paramCount: Object.keys(params).length })
    }

    return {
      isValid,
      errors,
      sanitizedValue: sanitizedParams
    }
  }
}

// Utility function for quick validation
export function validateAndSanitize<T>(
  value: T,
  validator: (value: T) => ValidationResult
): T {
  const result = validator(value)
  
  if (!result.isValid) {
    throw new Error(`Validation failed: ${result.errors.join(', ')}`)
  }
  
  return result.sanitizedValue as T
}