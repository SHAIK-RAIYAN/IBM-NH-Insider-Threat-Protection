import { getApiUrl } from './utils'
import { securityLogger } from './security-logger'

export interface ApiResponse<T = any> {
  error: boolean
  message: string
  data: T
  timestamp: string
}

export interface UserRiskSummary {
  id: string
  email: string
  name: string | null
  role: string
  risk_score: number | null
  last_updated: string | null
  created_at: string
  total_emails_sent: number | null
  total_external_emails: number | null
  total_attachments: number | null
  avg_email_size: number | null
}

export interface UserDetail {
  id: string
  email: string
  name: string | null
  role: string
  risk_assessment: {
    score: number | null
    top_risk_factors: string[]
    recommendations: string[]
    last_updated: string | null
  }
}

export interface MyRiskScore {
  score: number | null
  risk_level: string
  generic_recommendations: string[]
  last_updated: string | null
  status: string
  score_interpretation?: string
}

export interface UserFeature {
  id: string
  user_id: string
  user_email: string
  user_name: string | null
  O: number
  C: number
  E: number
  A: number
  N: number
  total_external_emails: number
  total_emails_sent: number
  total_attachments: number
  avg_email_size: number
  created_at: string
  updated_at: string
}

export interface UserFeatureUpdateRequest {
  O: number
  C: number
  E: number
  A: number
  N: number
  total_external_emails: number
  total_emails_sent: number
  total_attachments: number
  avg_email_size: number
}

export interface PageVisitRequest {
  page_path: string
}

interface TokenCache {
  token: string | null
  retrievedAt: Date
  expiresAt: Date
}

export class ApiClient {
  private baseUrl: string
  private getAuthToken: () => string | null | Promise<string | null>
  private tokenCache: TokenCache | null = null
  private readonly CACHE_DURATION_MS = 5 * 60 * 1000 // 5 minutes

  constructor(getAuthToken: () => string | null | Promise<string | null>) {
    this.baseUrl = getApiUrl()
    this.getAuthToken = this.createRobustTokenGetter(getAuthToken)
  }

  private createRobustTokenGetter(
    originalGetter: () => string | null | Promise<string | null>
  ): () => Promise<string | null> {
    return async () => {
      try {
        // Check cache first
        if (this.tokenCache && this.isTokenCacheValid()) {
          securityLogger.logAccess('token_cache_hit', 'api_client')
          return this.tokenCache.token
        }

        // Get fresh token
        const tokenResult = originalGetter()
        const token = tokenResult instanceof Promise ? await tokenResult : tokenResult

        if (!token) {
          securityLogger.logAuth('token_retrieval_failed', undefined, undefined, false)
          return null
        }

        // Cache the token
        const now = new Date()
        this.tokenCache = {
          token,
          retrievedAt: now,
          expiresAt: new Date(now.getTime() + this.CACHE_DURATION_MS)
        }

        securityLogger.logAuth('token_retrieved_successfully', undefined, undefined, true)
        return token

      } catch (error) {
        securityLogger.logError('token_getter_error', error instanceof Error ? error.message : 'Unknown error', {
          timestamp: new Date().toISOString()
        })
        return null
      }
    }
  }

  private isTokenCacheValid(): boolean {
    if (!this.tokenCache) return false
    return new Date() < this.tokenCache.expiresAt
  }

  private clearTokenCache(): void {
    this.tokenCache = null
  }

  private async request<T>(
    endpoint: string,
    options: RequestInit = {}
  ): Promise<ApiResponse<T>> {
    const startTime = Date.now()

    // Log the API request attempt
    securityLogger.logAccess('api_request', endpoint)

    try {
      // Verify token availability before making request
      const token = await this.getAuthToken()

      if (!token) {
        // Clear cache on token failure
        this.clearTokenCache()
        securityLogger.logAuth('authentication_failed', undefined, undefined, false)
        throw new Error('Authentication required. No valid token available.')
      }

      const response = await fetch(`${this.baseUrl}${endpoint}`, {
        ...options,
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
          ...options.headers,
        },
      })

      const duration = Date.now() - startTime

      if (!response.ok) {
        // Clear token cache on 401 errors
        if (response.status === 401) {
          this.clearTokenCache()
        }

        // Try to get error details from response
        let errorMessage = `Request failed with status ${response.status}`

        try {
          const errorData = await response.json()
          errorMessage = errorData.message || errorData.detail || errorMessage
        } catch {
          // If we can't parse the error response, use status text
          errorMessage = response.statusText || errorMessage
        }

        // Log the error with security context
        securityLogger.logError('api_request_failed', errorMessage, {
          endpoint,
          status: response.status,
          duration,
          hasAuth: !!token
        })

        if (response.status === 401) {
          securityLogger.logAuth('authentication_failed', undefined, undefined, false)
          throw new Error('Authentication required. Please sign in again.')
        }
        if (response.status === 403) {
          securityLogger.logAccess('access_denied', endpoint)
          throw new Error('Access denied. You do not have permission to access this resource.')
        }
        if (response.status === 404) {
          throw new Error('The requested resource was not found.')
        }
        if (response.status >= 500) {
          throw new Error('Server error. Please try again later.')
        }

        throw new Error(errorMessage)
      }

      // Log successful request
      securityLogger.logAccess('api_request_success', endpoint, undefined, undefined)

      const data = await response.json()
      return data
    } catch (error) {
      const duration = Date.now() - startTime

      // Handle network errors
      if (error instanceof TypeError && error.message.includes('fetch')) {
        securityLogger.logError('network_error', 'Network connectivity issue', {
          endpoint,
          duration
        })
        throw new Error('Network error. Please check your connection and try again.')
      }

      // Log other errors
      securityLogger.logError('api_request_error', error instanceof Error ? error.message : 'Unknown error', {
        endpoint,
        duration
      })

      // Re-throw other errors
      throw error
    }
  }

  async getAllUsers(): Promise<ApiResponse<{
    users: UserRiskSummary[]
    total_count: number
    admin_count: number
    employee_count: number
    users_with_scores: number
  }>> {
    securityLogger.logDataAccess('all_users', 'read')
    return this.request('/api/all_users')
  }

  async getUserDetail(userId: string): Promise<ApiResponse<UserDetail>> {
    securityLogger.logDataAccess(`user_detail/${userId}`, 'read')
    return this.request(`/api/user_detail/${userId}`)
  }

  async getMyScore(): Promise<ApiResponse<MyRiskScore>> {
    securityLogger.logDataAccess('my_score', 'read')
    return this.request('/api/my_score')
  }

  async getHealthStatus(): Promise<ApiResponse<any>> {
    return this.request('/health')
  }

  async getDetailedHealth(): Promise<ApiResponse<any>> {
    return this.request('/api/health/detailed')
  }

  async getJobHistory(limit: number = 50): Promise<ApiResponse<{
    jobs: any[]
    total_count: number
  }>> {
    return this.request(`/api/monitoring/jobs?limit=${limit}`)
  }

  async logPageVisit(visitData: PageVisitRequest): Promise<ApiResponse<any>> {
    securityLogger.logAccess('page_visit', visitData.page_path)
    return this.request('/api/log_page_visit', {
      method: 'POST',
      body: JSON.stringify(visitData)
    })
  }

  async getUserFeatures(limit: number = 100, offset: number = 0): Promise<ApiResponse<{
    features: UserFeature[]
    total_count: number
    limit: number
    offset: number
    has_more: boolean
  }>> {
    securityLogger.logDataAccess('db_admin_features', 'read')
    return this.request(`/api/db_admin/features?limit=${limit}&offset=${offset}`)
  }

  async updateUserFeature(featureId: string, updateData: UserFeatureUpdateRequest): Promise<ApiResponse<any>> {
    securityLogger.logDataAccess(`db_admin_features/${featureId}`, 'update')
    return this.request(`/api/db_admin/features/${featureId}`, {
      method: 'PUT',
      body: JSON.stringify(updateData)
    })
  }

  async deleteUserFeature(featureId: string): Promise<ApiResponse<any>> {
    securityLogger.logDataAccess(`db_admin_features/${featureId}`, 'delete')
    return this.request(`/api/db_admin/features/${featureId}`, {
      method: 'DELETE'
    })
  }

  // Alert Management Methods
  async getAlerts(params: {
    status?: string
    severity?: string
    alert_type?: string
    limit?: number
    offset?: number
  } = {}): Promise<ApiResponse<any>> {
    securityLogger.logDataAccess('alerts', 'read')

    const searchParams = new URLSearchParams()
    if (params.status) searchParams.append('status', params.status)
    if (params.severity) searchParams.append('severity', params.severity)
    if (params.alert_type) searchParams.append('alert_type', params.alert_type)
    if (params.limit) searchParams.append('limit', params.limit.toString())
    if (params.offset) searchParams.append('offset', params.offset.toString())

    const queryString = searchParams.toString()
    const endpoint = queryString ? `/api/alerts?${queryString}` : '/api/alerts'

    return this.request(endpoint)
  }

  async getAlertCounts(): Promise<ApiResponse<any>> {
    securityLogger.logDataAccess('alert_counts', 'read')
    return this.request('/api/alerts/counts')
  }

  async getAlertDetails(alertId: string): Promise<ApiResponse<any>> {
    securityLogger.logDataAccess(`alert_details/${alertId}`, 'read')
    return this.request(`/api/alerts/${alertId}`)
  }

  async acknowledgeAlert(alertId: string): Promise<ApiResponse<any>> {
    securityLogger.logAccess('alert_acknowledged', alertId)
    return this.request(`/api/alerts/${alertId}/acknowledge`, {
      method: 'PUT'
    })
  }

  async resolveAlert(alertId: string): Promise<ApiResponse<any>> {
    securityLogger.logAccess('alert_resolved', alertId)
    return this.request(`/api/alerts/${alertId}/resolve`, {
      method: 'PUT'
    })
  }
}

// Create a singleton instance that will be configured with auth token
let apiClient: ApiClient | null = null

export function createApiClient(getAuthToken: () => string | null | Promise<string | null>): ApiClient {
  // Always create a new client to ensure fresh token getter
  apiClient = new ApiClient(getAuthToken)
  return apiClient
}

export function getApiClient(): ApiClient {
  if (!apiClient) {
    throw new Error('API client not initialized. Call createApiClient first.')
  }
  return apiClient
}