interface SecurityEvent {
  type: 'access' | 'error' | 'auth' | 'data_access'
  action: string
  userId?: string
  userEmail?: string
  resource?: string
  details?: Record<string, any>
  timestamp: string
  userAgent: string
  ipAddress?: string
}

class SecurityLogger {
  private events: SecurityEvent[] = []
  private maxEvents = 1000 // Keep last 1000 events in memory

  private createEvent(
    type: SecurityEvent['type'],
    action: string,
    details?: Record<string, any>
  ): SecurityEvent {
    return {
      type,
      action,
      details,
      timestamp: new Date().toISOString(),
      userAgent: navigator.userAgent,
      // Note: IP address would typically be logged server-side
    }
  }

  logAccess(action: string, resource?: string, userId?: string, userEmail?: string) {
    const event = this.createEvent('access', action, {
      resource,
      userId,
      userEmail
    })

    this.addEvent(event)
    console.log('[SECURITY] Access:', event)
  }

  logError(action: string, error: string, details?: Record<string, any>) {
    const event = this.createEvent('error', action, {
      error,
      ...details
    })

    this.addEvent(event)
    console.error('[SECURITY] Error:', event)
  }

  logAuth(action: string, userId?: string, userEmail?: string, success: boolean = true, details?: Record<string, any>) {
    const event = this.createEvent('auth', action, {
      userId,
      userEmail,
      success,
      ...details
    })

    this.addEvent(event)
    console.log('[SECURITY] Auth:', event)
  }

  logAuthTiming(action: string, duration: number, success: boolean, details?: Record<string, any>) {
    const event = this.createEvent('auth', `${action}_timing`, {
      duration,
      success,
      performance: {
        duration,
        timestamp: Date.now()
      },
      ...details
    })

    this.addEvent(event)
    console.log('[SECURITY] Auth Timing:', event)
  }

  logTokenEvent(action: string, success: boolean, details?: Record<string, any>) {
    const event = this.createEvent('auth', `token_${action}`, {
      success,
      tokenRelated: true,
      ...details
    })

    this.addEvent(event)
    console.log('[SECURITY] Token Event:', event)
  }

  logDataAccess(resource: string, action: string, userId?: string, userEmail?: string) {
    const event = this.createEvent('data_access', action, {
      resource,
      userId,
      userEmail
    })

    this.addEvent(event)
    console.log('[SECURITY] Data Access:', event)
  }

  private addEvent(event: SecurityEvent) {
    this.events.push(event)

    // Keep only the last maxEvents
    if (this.events.length > this.maxEvents) {
      this.events = this.events.slice(-this.maxEvents)
    }

    // In a production environment, you would send this to a logging service
    this.sendToLoggingService(event)
  }

  private async sendToLoggingService(event: SecurityEvent) {
    // In production, this would send to your logging infrastructure
    // For now, we'll just store in localStorage for demonstration
    try {
      const existingLogs = JSON.parse(localStorage.getItem('security_logs') || '[]')
      existingLogs.push(event)

      // Keep only last 100 events in localStorage
      const recentLogs = existingLogs.slice(-100)
      localStorage.setItem('security_logs', JSON.stringify(recentLogs))
    } catch (error) {
      console.error('Failed to store security log:', error)
    }
  }

  getRecentEvents(limit: number = 50): SecurityEvent[] {
    return this.events.slice(-limit)
  }

  getEventsByType(type: SecurityEvent['type'], limit: number = 50): SecurityEvent[] {
    return this.events
      .filter(event => event.type === type)
      .slice(-limit)
  }

  clearEvents() {
    this.events = []
    localStorage.removeItem('security_logs')
  }
}

// Create singleton instance
export const securityLogger = new SecurityLogger()

// Export types for use in other files
export type { SecurityEvent }