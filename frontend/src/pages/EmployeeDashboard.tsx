import { useUser } from '@clerk/clerk-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { User, Shield, TrendingUp, CheckCircle, AlertCircle, Info, RefreshCw, Clock, Activity, ChevronLeft, ChevronRight, Lock, Eye, Smartphone, Wifi } from 'lucide-react'
import { useApi } from '@/hooks/use-api'
import { useEffect, useState } from 'react'
import { MyRiskScore } from '@/lib/api'

// Security Tips Carousel Component
function SecurityTipsCarousel() {
  const [currentTip, setCurrentTip] = useState(0)

  const securityTips = [
    {
      icon: Lock,
      title: "Strong Passwords",
      description: "Use unique, complex passwords for all accounts",
      detail: "Enable 2FA where available"
    },
    {
      icon: Eye,
      title: "Email Vigilance",
      description: "Verify sender identity before clicking links",
      detail: "Report suspicious emails immediately"
    },
    {
      icon: Smartphone,
      title: "Device Security",
      description: "Keep all devices updated with latest patches",
      detail: "Use device lock screens and encryption"
    },
    {
      icon: Wifi,
      title: "Network Safety",
      description: "Avoid public WiFi for sensitive activities",
      detail: "Use VPN when working remotely"
    },
    {
      icon: Shield,
      title: "Data Protection",
      description: "Follow company data handling policies",
      detail: "Encrypt sensitive files and communications"
    }
  ]

  const nextTip = () => {
    setCurrentTip((prev) => (prev + 1) % securityTips.length)
  }

  const prevTip = () => {
    setCurrentTip((prev) => (prev - 1 + securityTips.length) % securityTips.length)
  }

  // Auto-rotate tips every 5 seconds
  useEffect(() => {
    const interval = setInterval(nextTip, 5000)
    return () => clearInterval(interval)
  }, [])

  const tip = securityTips[currentTip]
  const IconComponent = tip.icon

  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          <Shield className="h-5 w-5 text-green-600" />
          Security Tips
        </CardTitle>
        <CardDescription>
          Rotating security best practices to keep you safe
        </CardDescription>
      </CardHeader>
      <CardContent>
        <div className="space-y-4">
          <div className="flex items-start gap-3">
            <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center flex-shrink-0">
              <IconComponent className="h-5 w-5 text-green-600" />
            </div>
            <div className="flex-1">
              <p className="font-medium text-sm">{tip.title}</p>
              <p className="text-sm text-muted-foreground mb-1">{tip.description}</p>
              <p className="text-xs text-muted-foreground">{tip.detail}</p>
            </div>
          </div>

          <div className="flex items-center justify-between">
            <div className="flex gap-1">
              {securityTips.map((_, index) => (
                <div
                  key={index}
                  className={`w-2 h-2 rounded-full transition-colors ${index === currentTip ? 'bg-green-600' : 'bg-gray-300'
                    }`}
                />
              ))}
            </div>
            <div className="flex gap-1">
              <Button variant="ghost" size="sm" onClick={prevTip}>
                <ChevronLeft className="h-4 w-4" />
              </Button>
              <Button variant="ghost" size="sm" onClick={nextTip}>
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  )
}

// Score Trend Visualization Component
function ScoreTrendVisualization({ currentScore }: { currentScore: number }) {
  // Simulate historical data (in a real app, this would come from API)
  const generateHistoricalData = (current: number) => {
    const data = []
    const baseScore = current

    // Generate 7 days of mock historical data
    for (let i = 6; i >= 0; i--) {
      const date = new Date()
      date.setDate(date.getDate() - i)

      // Add some realistic variation
      const variation = (Math.random() - 0.5) * 6 // ±3 points variation
      const score = Math.max(5, Math.min(50, baseScore + variation))

      data.push({
        date: date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' }),
        score: Math.round(score)
      })
    }

    // Ensure the last point is the current score
    data[data.length - 1].score = current

    return data
  }

  const historicalData = generateHistoricalData(currentScore)
  const maxScore = Math.max(...historicalData.map(d => d.score))
  const minScore = Math.min(...historicalData.map(d => d.score))

  return (
    <div className="space-y-4">
      {/* Simple trend visualization */}
      <div className="relative h-32 bg-gray-50 rounded-lg p-4">
        <div className="flex items-end justify-between h-full">
          {historicalData.map((point, index) => {
            const height = ((point.score - minScore) / (maxScore - minScore || 1)) * 80 + 20
            const isToday = index === historicalData.length - 1

            return (
              <div key={index} className="flex flex-col items-center gap-2">
                <div className="text-xs font-medium text-gray-600">
                  {point.score}
                </div>
                <div
                  className={`w-6 rounded-t transition-all ${isToday
                    ? 'bg-blue-500'
                    : point.score <= 15
                      ? 'bg-green-400'
                      : point.score <= 35
                        ? 'bg-yellow-400'
                        : 'bg-red-400'
                    }`}
                  style={{ height: `${height}%` }}
                />
                <div className="text-xs text-gray-500">
                  {point.date}
                </div>
              </div>
            )
          })}
        </div>
      </div>

      {/* Trend summary */}
      <div className="flex items-center justify-between text-sm">
        <div className="flex items-center gap-2">
          <div className="w-3 h-3 bg-blue-500 rounded-full" />
          <span className="text-muted-foreground">Current Score</span>
        </div>
        <div className="text-muted-foreground">
          7-day trend: {currentScore >= historicalData[0].score ? '↗️ Improving' : '↘️ Declining'}
        </div>
      </div>

      <div className="text-xs text-muted-foreground">
        * Historical data shown for demonstration. Actual trend tracking will be available after multiple assessments.
      </div>
    </div>
  )
}

export default function EmployeeDashboard() {
  const { user, isLoaded: userLoaded } = useUser()
  const {
    apiClient,
    isInitialized,
    isReady,
    tokenVerified,
    error: authError,
    retry: retryAuth,
    isVerifying
  } = useApi()

  const [riskData, setRiskData] = useState<MyRiskScore | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const fetchRiskScore = async () => {
    // Ensure authentication is fully ready before making API calls
    if (!isReady || !tokenVerified || !apiClient) {
      console.log('API client not ready for request:', {
        isReady,
        tokenVerified,
        hasApiClient: !!apiClient,
        authError
      })
      return
    }

    try {
      setError(null)
      console.log('Fetching risk score with verified authentication...')
      const response = await apiClient.getMyScore()

      if (response.error) {
        throw new Error(response.message)
      }

      setRiskData(response.data)
      console.log('Risk score fetched successfully:', response.data)
    } catch (err) {
      console.error('Error fetching risk score:', err)
      const errorMessage = err instanceof Error ? err.message : 'Failed to fetch risk score'

      // Check if it's an authentication error
      if (errorMessage.includes('Authentication required') || errorMessage.includes('401')) {
        setError('Authentication expired. Please try refreshing or sign in again.')
      } else {
        setError(errorMessage)
      }
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const handleRefresh = async () => {
    setRefreshing(true)

    // If there's an auth error, try to retry authentication first
    if (authError && !isReady) {
      console.log('Retrying authentication before data refresh...')
      await retryAuth()
      // fetchRiskScore will be called by the useEffect when auth is ready
    } else {
      await fetchRiskScore()
    }
  }

  const handleAuthRetry = async () => {
    console.log('Manual authentication retry initiated...')
    setError(null)
    await retryAuth()
  }

  useEffect(() => {
    console.log('EmployeeDashboard useEffect - Auth State:', {
      userLoaded,
      isInitialized,
      isReady,
      tokenVerified,
      isVerifying,
      hasApiClient: !!apiClient,
      authError,
      userEmail: user?.primaryEmailAddress?.emailAddress
    })

    // Reset loading state when auth state changes
    if (!isReady && !isVerifying) {
      setLoading(true)
    }

    // Only fetch when authentication is fully verified and ready
    if (userLoaded && isReady && tokenVerified && apiClient && !authError) {
      console.log('All conditions met, fetching risk score...')
      fetchRiskScore()
    } else if (authError) {
      // Handle authentication errors
      setLoading(false)
      setError(`Authentication failed: ${authError}`)
    }
  }, [userLoaded, isReady, tokenVerified, apiClient, authError, isVerifying])

  const getRiskLevelInfo = (level: string) => {
    switch (level.toLowerCase()) {
      case 'low':
        return { color: 'bg-green-100 text-green-800', icon: CheckCircle, description: 'Your security posture is excellent' }
      case 'medium':
        return { color: 'bg-yellow-100 text-yellow-800', icon: AlertCircle, description: 'Some areas could use attention' }
      case 'high':
        return { color: 'bg-red-100 text-red-800', icon: AlertCircle, description: 'Please review security recommendations' }
      default:
        return { color: 'bg-gray-100 text-gray-800', icon: Info, description: 'Assessment pending' }
    }
  }

  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'Never'
    return new Date(dateString).toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
              <User className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                My Security Dashboard
              </h1>
              <p className="text-gray-600">
                Welcome, {user?.firstName || user?.emailAddresses?.[0]?.emailAddress || 'User'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Badge variant="outline" className="border-blue-200 text-blue-700">
              Employee Access
            </Badge>
            <Button onClick={handleRefresh} disabled={refreshing || loading} variant="outline" size="sm">
              <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </div>
      </div>

      {!userLoaded || !isReady || isVerifying ? (
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground">
              {!userLoaded
                ? 'Loading user information...'
                : isVerifying
                  ? 'Verifying authentication...'
                  : 'Initializing secure connection...'}
            </p>
            {import.meta.env.DEV && (
              <div className="mt-4 text-xs text-gray-500 space-y-1">
                <div>User Loaded: {userLoaded ? '✓' : '✗'}</div>
                <div>Auth Ready: {isReady ? '✓' : '✗'}</div>
                <div>Token Verified: {tokenVerified ? '✓' : '✗'}</div>
                <div>Verifying: {isVerifying ? '✓' : '✗'}</div>
                {authError && <div className="text-red-500">Auth Error: {authError}</div>}
              </div>
            )}
          </div>
        </div>
      ) : loading ? (
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground">Loading your security assessment...</p>
          </div>
        </div>
      ) : error ? (
        <Card className="mb-8 border-red-200 bg-red-50">
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <AlertCircle className="h-5 w-5 text-red-600" />
              <div className="flex-1">
                <p className="font-medium text-red-800">Failed to load your security data</p>
                <p className="text-sm text-red-600">{error}</p>
                {authError && (
                  <p className="text-xs text-red-500 mt-1">
                    Authentication issue detected. Try the auth retry button.
                  </p>
                )}
              </div>
            </div>
            <div className="mt-4 flex gap-2">
              <Button onClick={handleRefresh} variant="outline" disabled={refreshing}>
                <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                Retry Data
              </Button>
              {authError && (
                <Button onClick={handleAuthRetry} variant="outline">
                  <Shield className="h-4 w-4 mr-2" />
                  Retry Auth
                </Button>
              )}
            </div>
            {import.meta.env.DEV && (
              <div className="mt-4 p-3 bg-gray-100 rounded text-xs">
                <div className="font-medium mb-2">Debug Info:</div>
                <div>Auth Error: {authError || 'None'}</div>
                <div>Data Error: {error}</div>
                <div>Is Ready: {isReady ? 'Yes' : 'No'}</div>
                <div>Token Verified: {tokenVerified ? 'Yes' : 'No'}</div>
              </div>
            )}
          </CardContent>
        </Card>
      ) : (
        <>
          {/* Main Risk Score Card */}
          <Card className="mb-8 border-2 shadow-lg">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-xl flex items-center gap-2">
                    <TrendingUp className="h-5 w-5" />
                    Your Security Risk Score
                  </CardTitle>
                  <CardDescription>
                    Your current security assessment based on behavioral analysis
                  </CardDescription>
                </div>
                <div className="text-right">
                  <div className="text-4xl font-bold text-gray-900 mb-2">
                    {riskData?.score !== null ? `${riskData?.score}/50` : 'N/A'}
                  </div>
                  {riskData?.risk_level && (
                    <Badge className={getRiskLevelInfo(riskData.risk_level).color}>
                      {riskData.risk_level} Risk
                    </Badge>
                  )}
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {riskData?.score !== null ? (
                <div className="space-y-4">
                  <div className="flex items-center gap-3">
                    {(() => {
                      const IconComponent = getRiskLevelInfo(riskData?.risk_level || 'Unknown').icon
                      return <IconComponent className="h-5 w-5 text-muted-foreground" />
                    })()}
                    <p className="text-muted-foreground">
                      {getRiskLevelInfo(riskData?.risk_level || 'Unknown').description}
                    </p>
                  </div>

                  {riskData?.score_interpretation && (
                    <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
                      <p className="text-sm text-blue-800">{riskData.score_interpretation}</p>
                    </div>
                  )}

                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Clock className="h-4 w-4" />
                    <span>Last updated: {formatDate(riskData?.last_updated || null)}</span>
                  </div>
                </div>
              ) : (
                <div className="text-center py-8">
                  <Activity className="h-12 w-12 mx-auto mb-4 text-muted-foreground opacity-50" />
                  <p className="text-lg font-medium mb-2 text-muted-foreground">No Risk Assessment Available</p>
                  <p className="text-sm text-muted-foreground">
                    Your risk assessment will be available after behavioral data is processed.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Information Cards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
            {/* Account Status */}
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Info className="h-5 w-5 text-blue-600" />
                  Account Information
                </CardTitle>
                <CardDescription>
                  Your account status and recent activity
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-sm">Account Status</span>
                  <Badge className="bg-green-100 text-green-800">
                    Active
                  </Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm">Assessment Status</span>
                  <Badge variant="outline">
                    {riskData?.status || 'Pending'}
                  </Badge>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm">Last Risk Assessment</span>
                  <span className="text-sm text-muted-foreground">
                    {formatDate(riskData?.last_updated || null)}
                  </span>
                </div>
                <div className="flex items-center justify-between">
                  <span className="text-sm">Security Training</span>
                  <Badge variant="outline">
                    Up to Date
                  </Badge>
                </div>
              </CardContent>
            </Card>

            {/* Security Tips Carousel */}
            <SecurityTipsCarousel />
          </div>

          {/* Score Trend Visualization */}
          {riskData?.score !== null && (
            <Card className="mb-8">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5 text-blue-600" />
                  Risk Score Trend
                </CardTitle>
                <CardDescription>
                  Historical view of your security risk assessment
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ScoreTrendVisualization currentScore={riskData?.score || 0} />
              </CardContent>
            </Card>
          )}

          {/* Personalized Recommendations */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-amber-600" />
                Security Recommendations
              </CardTitle>
              <CardDescription>
                Personalized security recommendations based on your profile
              </CardDescription>
            </CardHeader>
            <CardContent>
              {riskData?.generic_recommendations && riskData.generic_recommendations.length > 0 ? (
                <ul className="space-y-4">
                  {riskData.generic_recommendations.map((recommendation, index) => (
                    <li key={index} className="flex items-start gap-3">
                      <div className="w-6 h-6 bg-amber-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                        <span className="text-xs font-medium text-amber-600">{index + 1}</span>
                      </div>
                      <p className="text-sm leading-relaxed">{recommendation}</p>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <CheckCircle className="h-12 w-12 mx-auto mb-4 opacity-50 text-green-500" />
                  <p className="text-lg font-medium mb-2">Great Security Posture!</p>
                  <p className="text-sm">
                    No specific recommendations at this time. Keep following security best practices.
                  </p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Help Section */}
          <Card className="mt-8 border-blue-200 bg-blue-50">
            <CardContent className="pt-6">
              <div className="flex items-start gap-3">
                <Info className="h-5 w-5 text-blue-600 mt-0.5 flex-shrink-0" />
                <div className="text-sm">
                  <p className="font-medium text-blue-800 mb-1">
                    Need Help?
                  </p>
                  <p className="text-blue-700 mb-2">
                    If you have questions about your security score or need assistance with security practices,
                    don't hesitate to reach out to our support team.
                  </p>
                  <a
                    href="mailto:security@company.com"
                    className="text-blue-600 hover:text-blue-800 font-medium"
                  >
                    Contact Security Team →
                  </a>
                </div>
              </div>
            </CardContent>
          </Card>
        </>
      )}
    </div>
  )
}