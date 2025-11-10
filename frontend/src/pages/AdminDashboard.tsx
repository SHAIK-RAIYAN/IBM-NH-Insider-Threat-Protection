import { useUser } from '@clerk/clerk-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Users, Shield, TrendingUp, AlertTriangle, Eye, RefreshCw, Activity } from 'lucide-react'
import { useApi } from '@/hooks/use-api'
import { useEffect, useState } from 'react'
import { UserRiskSummary } from '@/lib/api'
import { UserDetailDialog } from '@/components/UserDetailDialog'

interface DashboardStats {
  totalUsers: number
  highRiskUsers: number
  averageRiskScore: number
  coverage: number
  totalEmails: number
  averageExternalEmails: number
}

export default function AdminDashboard() {
  const { user, isLoaded: userLoaded } = useUser()
  const { apiClient, isInitialized, isReady } = useApi()
  const [users, setUsers] = useState<UserRiskSummary[]>([])
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [selectedUserId, setSelectedUserId] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)

  const fetchData = async () => {
    if (!apiClient || !isReady) return

    try {
      setError(null)
      const response = await apiClient.getAllUsers()

      if (response.error) {
        throw new Error(response.message)
      }

      setUsers(response.data.users)

      // Calculate stats
      const totalUsers = response.data.total_count
      const usersWithScores = response.data.users.filter(u => u.risk_score !== null)
      const highRiskUsers = usersWithScores.filter(u => u.risk_score && u.risk_score > 35).length
      const averageRiskScore = usersWithScores.length > 0
        ? usersWithScores.reduce((sum, u) => sum + (u.risk_score || 0), 0) / usersWithScores.length
        : 0
      const coverage = totalUsers > 0 ? (response.data.users_with_scores / totalUsers) * 100 : 0

      // Calculate activity stats
      const usersWithActivity = response.data.users.filter(u => u.total_emails_sent !== null)
      const totalEmails = usersWithActivity.reduce((sum, u) => sum + (u.total_emails_sent || 0), 0)
      const averageExternalEmails = usersWithActivity.length > 0
        ? usersWithActivity.reduce((sum, u) => sum + (u.total_external_emails || 0), 0) / usersWithActivity.length
        : 0

      setStats({
        totalUsers,
        highRiskUsers,
        averageRiskScore,
        coverage,
        totalEmails,
        averageExternalEmails
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch data')
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }

  const handleRefresh = async () => {
    setRefreshing(true)
    await fetchData()
  }

  useEffect(() => {
    if (userLoaded && isInitialized && isReady && apiClient) {
      fetchData()
    }
  }, [userLoaded, isInitialized, isReady, apiClient])

  const getRiskLevel = (score: number | null): { level: string; color: string } => {
    if (score === null) return { level: 'No Data', color: 'bg-gray-100 text-gray-800' }
    if (score <= 15) return { level: 'Low', color: 'bg-green-100 text-green-800' }
    if (score <= 35) return { level: 'Medium', color: 'bg-yellow-100 text-yellow-800' }
    return { level: 'High', color: 'bg-red-100 text-red-800' }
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

  if (loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="flex items-center justify-center min-h-[400px]">
          <div className="text-center">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground">Loading dashboard data...</p>
          </div>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <Card className="border-red-200 bg-red-50">
          <CardContent className="pt-6">
            <div className="flex items-center gap-3">
              <AlertTriangle className="h-5 w-5 text-red-600" />
              <div>
                <p className="font-medium text-red-800">Failed to load dashboard</p>
                <p className="text-sm text-red-600">{error}</p>
              </div>
            </div>
            <Button onClick={handleRefresh} className="mt-4" variant="outline">
              <RefreshCw className="h-4 w-4 mr-2" />
              Retry
            </Button>
          </CardContent>
        </Card>
      </div>
    )
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-purple-600 rounded-xl flex items-center justify-center">
              <Shield className="h-6 w-6 text-white" />
            </div>
            <div>
              <h1 className="text-3xl font-bold text-gray-900">
                Admin Dashboard
              </h1>
              <p className="text-gray-600">
                Welcome back, {user?.firstName || 'Administrator'}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Badge variant="secondary" className="bg-blue-100 text-blue-800">
              Administrator Access
            </Badge>
            <Button onClick={handleRefresh} disabled={refreshing} variant="outline" size="sm">
              <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              Refresh
            </Button>
          </div>
        </div>
      </div>

      {/* Stats Overview */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-6 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Users</CardTitle>
            <Users className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{stats?.totalUsers || 0}</div>
            <p className="text-xs text-muted-foreground">
              Registered in system
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">High Risk Users</CardTitle>
            <AlertTriangle className="h-4 w-4 text-red-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-red-600">{stats?.highRiskUsers || 0}</div>
            <p className="text-xs text-muted-foreground">
              Score &gt; 35/50
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Average Risk Score</CardTitle>
            <TrendingUp className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">
              {stats?.averageRiskScore ? stats.averageRiskScore.toFixed(1) : '0.0'}
            </div>
            <p className="text-xs text-muted-foreground">
              Out of 50
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Coverage</CardTitle>
            <Activity className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-600">
              {stats?.coverage ? `${stats.coverage.toFixed(0)}%` : '0%'}
            </div>
            <p className="text-xs text-muted-foreground">
              Users with risk scores
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Emails</CardTitle>
            <Activity className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-600">
              {stats?.totalEmails ? stats.totalEmails.toLocaleString() : '0'}
            </div>
            <p className="text-xs text-muted-foreground">
              Across all users
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Avg External Emails</CardTitle>
            <Activity className="h-4 w-4 text-orange-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-orange-600">
              {stats?.averageExternalEmails ? Math.round(stats.averageExternalEmails) : '0'}
            </div>
            <p className="text-xs text-muted-foreground">
              Per user average
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Users Table */}
      <Card>
        <CardHeader>
          <CardTitle>User Risk Overview</CardTitle>
          <CardDescription>
            Comprehensive view of all users and their current risk assessments
          </CardDescription>
        </CardHeader>
        <CardContent>
          {users.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <Users className="h-12 w-12 mx-auto mb-4 opacity-50" />
              <p className="text-lg font-medium mb-2">No Users Found</p>
              <p className="text-sm">
                No users are currently registered in the system.
              </p>
            </div>
          ) : (
            <div className="rounded-md border overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead className="min-w-[200px]">User</TableHead>
                    <TableHead>Role</TableHead>
                    <TableHead>Risk Score</TableHead>
                    <TableHead>Risk Level</TableHead>
                    <TableHead className="min-w-[120px]">Total Emails</TableHead>
                    <TableHead className="min-w-[120px]">External Emails</TableHead>
                    <TableHead className="min-w-[120px]">Attachments</TableHead>
                    <TableHead className="min-w-[120px]">Avg Email Size</TableHead>
                    <TableHead>Last Updated</TableHead>
                    <TableHead className="text-right min-w-[120px]">Actions</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {users.map((user) => {
                    const riskLevel = getRiskLevel(user.risk_score)
                    return (
                      <TableRow key={user.id}>
                        <TableCell>
                          <div>
                            <div className="font-medium">{user.name || 'Unknown'}</div>
                            <div className="text-sm text-muted-foreground">{user.email}</div>
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge variant={user.role === 'admin' ? 'default' : 'secondary'}>
                            {user.role}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <div className="font-mono">
                            {user.risk_score !== null ? `${user.risk_score}/50` : 'N/A'}
                          </div>
                        </TableCell>
                        <TableCell>
                          <Badge className={riskLevel.color}>
                            {riskLevel.level}
                          </Badge>
                        </TableCell>
                        <TableCell>
                          <div className="font-mono text-sm">
                            {user.total_emails_sent !== null ? user.total_emails_sent.toLocaleString() : 'N/A'}
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="font-mono text-sm">
                            {user.total_external_emails !== null ? user.total_external_emails.toLocaleString() : 'N/A'}
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="font-mono text-sm">
                            {user.total_attachments !== null ? user.total_attachments.toLocaleString() : 'N/A'}
                          </div>
                        </TableCell>
                        <TableCell>
                          <div className="font-mono text-sm">
                            {user.avg_email_size !== null ? `${(user.avg_email_size / 1024).toFixed(1)}KB` : 'N/A'}
                          </div>
                        </TableCell>
                        <TableCell className="text-sm text-muted-foreground">
                          {formatDate(user.last_updated)}
                        </TableCell>
                        <TableCell className="text-right">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setSelectedUserId(user.id)}
                            disabled={user.risk_score === null}
                          >
                            <Eye className="h-4 w-4 mr-2" />
                            View Details
                          </Button>
                        </TableCell>
                      </TableRow>
                    )
                  })}
                </TableBody>
              </Table>
            </div>
          )}
        </CardContent>
      </Card>

      {/* User Detail Dialog */}
      {selectedUserId && (
        <UserDetailDialog
          userId={selectedUserId}
          open={!!selectedUserId}
          onOpenChange={(open) => !open && setSelectedUserId(null)}
        />
      )}
    </div>
  )
}