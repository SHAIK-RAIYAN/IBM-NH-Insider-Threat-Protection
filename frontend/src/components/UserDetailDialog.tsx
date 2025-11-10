import { useEffect, useState } from 'react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { useApi } from '@/hooks/use-api'
import { UserDetail } from '@/lib/api'
import { User, Shield, AlertTriangle, RefreshCw, TrendingUp, Clock } from 'lucide-react'

interface UserDetailDialogProps {
  userId: string
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function UserDetailDialog({ userId, open, onOpenChange }: UserDetailDialogProps) {
  const { apiClient } = useApi()
  const [userDetail, setUserDetail] = useState<UserDetail | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const fetchUserDetail = async () => {
    if (!apiClient || !userId) return

    try {
      setLoading(true)
      setError(null)
      const response = await apiClient.getUserDetail(userId)
      
      if (response.error) {
        throw new Error(response.message)
      }

      setUserDetail(response.data)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch user details')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (open && userId) {
      fetchUserDetail()
    }
  }, [open, userId, apiClient])

  const getRiskLevel = (score: number | null): { level: string; color: string } => {
    if (score === null) return { level: 'No Data', color: 'bg-gray-100 text-gray-800' }
    if (score <= 15) return { level: 'Low', color: 'bg-green-100 text-green-800' }
    if (score <= 35) return { level: 'Medium', color: 'bg-yellow-100 text-yellow-800' }
    return { level: 'High', color: 'bg-red-100 text-red-800' }
  }

  const formatDate = (dateString: string | null) => {
    if (!dateString) return 'Never'
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'long',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-2xl max-h-[80vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <User className="h-5 w-5" />
            User Risk Assessment Details
          </DialogTitle>
          <DialogDescription>
            Detailed risk analysis and recommendations for this user
          </DialogDescription>
        </DialogHeader>

        {loading ? (
          <div className="flex items-center justify-center py-12">
            <div className="text-center">
              <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
              <p className="text-muted-foreground">Loading user details...</p>
            </div>
          </div>
        ) : error ? (
          <Card className="border-red-200 bg-red-50">
            <CardContent className="pt-6">
              <div className="flex items-center gap-3">
                <AlertTriangle className="h-5 w-5 text-red-600" />
                <div>
                  <p className="font-medium text-red-800">Failed to load user details</p>
                  <p className="text-sm text-red-600">{error}</p>
                </div>
              </div>
              <Button onClick={fetchUserDetail} className="mt-4" variant="outline" size="sm">
                <RefreshCw className="h-4 w-4 mr-2" />
                Retry
              </Button>
            </CardContent>
          </Card>
        ) : userDetail ? (
          <div className="space-y-6">
            {/* User Info */}
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <User className="h-5 w-5" />
                  User Information
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Name</p>
                    <p className="font-medium">{userDetail.name || 'Unknown'}</p>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Email</p>
                    <p className="font-medium">{userDetail.email}</p>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Role</p>
                    <Badge variant={userDetail.role === 'admin' ? 'default' : 'secondary'}>
                      {userDetail.role}
                    </Badge>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">User ID</p>
                    <p className="font-mono text-sm">{userDetail.id}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Risk Assessment */}
            <Card>
              <CardHeader>
                <CardTitle className="text-lg flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" />
                  Risk Assessment
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Risk Score</p>
                    <div className="flex items-center gap-2">
                      <span className="text-2xl font-bold">
                        {userDetail.risk_assessment.score !== null 
                          ? `${userDetail.risk_assessment.score}/50`
                          : 'N/A'
                        }
                      </span>
                      {userDetail.risk_assessment.score !== null && (
                        <Badge className={getRiskLevel(userDetail.risk_assessment.score).color}>
                          {getRiskLevel(userDetail.risk_assessment.score).level}
                        </Badge>
                      )}
                    </div>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Last Updated</p>
                    <div className="flex items-center gap-2">
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm">
                        {formatDate(userDetail.risk_assessment.last_updated)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Risk Factors */}
                {userDetail.risk_assessment.top_risk_factors.length > 0 && (
                  <div>
                    <p className="text-sm font-medium text-muted-foreground mb-3">Top Risk Factors</p>
                    <div className="flex flex-wrap gap-2">
                      {userDetail.risk_assessment.top_risk_factors.map((factor, index) => (
                        <Badge key={index} variant="outline" className="border-orange-200 text-orange-800">
                          {factor}
                        </Badge>
                      ))}
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Recommendations */}
            {userDetail.risk_assessment.recommendations.length > 0 && (
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Shield className="h-5 w-5" />
                    Security Recommendations
                  </CardTitle>
                  <CardDescription>
                    Actionable steps to mitigate identified risks
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-3">
                    {userDetail.risk_assessment.recommendations.map((recommendation, index) => (
                      <li key={index} className="flex items-start gap-3">
                        <div className="w-6 h-6 bg-blue-100 rounded-full flex items-center justify-center flex-shrink-0 mt-0.5">
                          <span className="text-xs font-medium text-blue-600">{index + 1}</span>
                        </div>
                        <p className="text-sm leading-relaxed">{recommendation}</p>
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            )}

            {/* No Risk Data */}
            {userDetail.risk_assessment.score === null && (
              <Card className="border-amber-200 bg-amber-50">
                <CardContent className="pt-6">
                  <div className="flex items-center gap-3">
                    <AlertTriangle className="h-5 w-5 text-amber-600" />
                    <div>
                      <p className="font-medium text-amber-800">No Risk Assessment Available</p>
                      <p className="text-sm text-amber-700">
                        This user does not have behavioral data or risk scores calculated yet. 
                        Risk assessment will be available after the next ML pipeline execution.
                      </p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        ) : null}
      </DialogContent>
    </Dialog>
  )
}