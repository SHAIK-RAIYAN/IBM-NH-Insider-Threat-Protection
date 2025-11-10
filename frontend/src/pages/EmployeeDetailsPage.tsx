import { useUser } from '@clerk/clerk-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Users, RefreshCw, AlertTriangle, Eye, TrendingUp, Mail, Paperclip, Calendar, Shield } from 'lucide-react'
import { useApi } from '@/hooks/use-api'
import { useEffect, useState } from 'react'
import { UserRiskSummary, UserDetail } from '@/lib/api'

export default function EmployeeDetailsPage() {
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
    const [employees, setEmployees] = useState<UserRiskSummary[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)
    const [refreshing, setRefreshing] = useState(false)

    // Detail dialog state
    const [detailDialogOpen, setDetailDialogOpen] = useState(false)
    const [selectedEmployee, setSelectedEmployee] = useState<UserDetail | null>(null)
    const [loadingDetail, setLoadingDetail] = useState(false)

    const fetchEmployees = async () => {
        // Ensure authentication is fully ready before making API calls
        if (!isReady || !tokenVerified || !apiClient) {
            console.log('Employee Details - API client not ready for request:', {
                isReady,
                tokenVerified,
                hasApiClient: !!apiClient,
                authError
            })
            return
        }

        try {
            setError(null)
            console.log('Employee Details - Fetching employees with verified authentication...')
            const response = await apiClient.getAllUsers()

            if (response.error) {
                throw new Error(response.message)
            }

            setEmployees(response.data.users)
            console.log('Employee Details - Successfully fetched employees:', response.data.users.length)
        } catch (err) {
            console.error('Employee Details - Error fetching employees:', err)
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch employees'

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
            console.log('Employee Details - Retrying authentication before data refresh...')
            await retryAuth()
            // fetchEmployees will be called by the useEffect when auth is ready
        } else {
            await fetchEmployees()
        }
    }

    const handleAuthRetry = async () => {
        console.log('Employee Details - Manual authentication retry initiated...')
        setError(null)
        await retryAuth()
    }

    const handleViewDetails = async (userId: string) => {
        if (!apiClient) return

        setLoadingDetail(true)
        try {
            const response = await apiClient.getUserDetail(userId)

            if (response.error) {
                throw new Error(response.message)
            }

            setSelectedEmployee(response.data)
            setDetailDialogOpen(true)
        } catch (err) {
            setError(err instanceof Error ? err.message : 'Failed to fetch employee details')
        } finally {
            setLoadingDetail(false)
        }
    }

    useEffect(() => {
        console.log('Employee Details useEffect - Auth State:', {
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
            console.log('Employee Details - All conditions met, fetching employees...')
            fetchEmployees()
        } else if (authError) {
            // Handle authentication errors
            setLoading(false)
            setError(`Authentication failed: ${authError}`)
        }
    }, [userLoaded, isReady, tokenVerified, apiClient, authError, isVerifying])

    const formatDate = (dateString: string | null) => {
        if (!dateString) return 'Never'
        return new Date(dateString).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        })
    }

    const getRiskLevelColor = (score: number | null) => {
        if (score === null) return 'bg-gray-100 text-gray-800'
        if (score <= 15) return 'bg-green-100 text-green-800'
        if (score <= 35) return 'bg-yellow-100 text-yellow-800'
        return 'bg-red-100 text-red-800'
    }

    const getRiskLevel = (score: number | null) => {
        if (score === null) return 'Unknown'
        if (score <= 15) return 'Low'
        if (score <= 35) return 'Medium'
        return 'High'
    }

    if (!userLoaded || !isReady || isVerifying) {
        return (
            <div className="container mx-auto px-4 py-8">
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
            </div>
        )
    }

    if (loading) {
        return (
            <div className="container mx-auto px-4 py-8">
                <div className="flex items-center justify-center min-h-[400px]">
                    <div className="text-center">
                        <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-4 text-muted-foreground" />
                        <p className="text-muted-foreground">Loading employee data...</p>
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
                            <div className="flex-1">
                                <p className="font-medium text-red-800">Failed to load employee data</p>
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
            </div>
        )
    }

    return (
        <div className="container mx-auto px-4 py-8">
            {/* Header */}
            <div className="mb-8">
                <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                        <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl flex items-center justify-center">
                            <Users className="h-6 w-6 text-white" />
                        </div>
                        <div>
                            <h1 className="text-3xl font-bold text-gray-900">
                                Employee Details
                            </h1>
                            <p className="text-gray-600">
                                Comprehensive view of all employees and their risk assessments
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-3">
                        <Badge variant="outline" className="bg-blue-100 text-blue-800">
                            Administrator Access
                        </Badge>
                        <Button onClick={handleRefresh} disabled={refreshing} variant="outline" size="sm">
                            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                            Refresh
                        </Button>
                    </div>
                </div>
            </div>

            {/* Summary Cards */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
                <Card>
                    <CardContent className="pt-6">
                        <div className="flex items-center">
                            <Users className="h-8 w-8 text-blue-600" />
                            <div className="ml-4">
                                <p className="text-sm font-medium text-muted-foreground">Total Employees</p>
                                <p className="text-2xl font-bold">{employees.length}</p>
                            </div>
                        </div>
                    </CardContent>
                </Card>

                <Card>
                    <CardContent className="pt-6">
                        <div className="flex items-center">
                            <Shield className="h-8 w-8 text-green-600" />
                            <div className="ml-4">
                                <p className="text-sm font-medium text-muted-foreground">Low Risk</p>
                                <p className="text-2xl font-bold">
                                    {employees.filter(emp => emp.risk_score !== null && emp.risk_score <= 15).length}
                                </p>
                            </div>
                        </div>
                    </CardContent>
                </Card>

                <Card>
                    <CardContent className="pt-6">
                        <div className="flex items-center">
                            <AlertTriangle className="h-8 w-8 text-yellow-600" />
                            <div className="ml-4">
                                <p className="text-sm font-medium text-muted-foreground">Medium Risk</p>
                                <p className="text-2xl font-bold">
                                    {employees.filter(emp => emp.risk_score !== null && emp.risk_score > 15 && emp.risk_score <= 35).length}
                                </p>
                            </div>
                        </div>
                    </CardContent>
                </Card>

                <Card>
                    <CardContent className="pt-6">
                        <div className="flex items-center">
                            <TrendingUp className="h-8 w-8 text-red-600" />
                            <div className="ml-4">
                                <p className="text-sm font-medium text-muted-foreground">High Risk</p>
                                <p className="text-2xl font-bold">
                                    {employees.filter(emp => emp.risk_score !== null && emp.risk_score > 35).length}
                                </p>
                            </div>
                        </div>
                    </CardContent>
                </Card>
            </div>

            {/* Employees Table */}
            <Card>
                <CardHeader>
                    <CardTitle>All Employees</CardTitle>
                    <CardDescription>
                        Complete list of employees with risk scores and activity metrics
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    {employees.length === 0 ? (
                        <div className="text-center py-12 text-muted-foreground">
                            <Users className="h-12 w-12 mx-auto mb-4 opacity-50" />
                            <p className="text-lg font-medium mb-2">No Employees Found</p>
                            <p className="text-sm">
                                No employee data is currently available.
                            </p>
                        </div>
                    ) : (
                        <div className="rounded-md border overflow-x-auto">
                            <Table>
                                <TableHeader>
                                    <TableRow>
                                        <TableHead className="min-w-[200px]">Employee</TableHead>
                                        <TableHead>Role</TableHead>
                                        <TableHead>Risk Score</TableHead>
                                        <TableHead>Risk Level</TableHead>
                                        <TableHead className="min-w-[120px]">Total Emails</TableHead>
                                        <TableHead className="min-w-[120px]">External Emails</TableHead>
                                        <TableHead className="min-w-[120px]">Attachments</TableHead>
                                        <TableHead className="min-w-[120px]">Avg Email Size</TableHead>
                                        <TableHead>Last Updated</TableHead>
                                        <TableHead className="text-right">Actions</TableHead>
                                    </TableRow>
                                </TableHeader>
                                <TableBody>
                                    {employees.map((employee) => (
                                        <TableRow key={employee.id}>
                                            <TableCell>
                                                <div>
                                                    <div className="font-medium">{employee.name || 'Unknown'}</div>
                                                    <div className="text-sm text-muted-foreground">{employee.email}</div>
                                                </div>
                                            </TableCell>
                                            <TableCell>
                                                <Badge variant={employee.role === 'admin' ? 'default' : 'secondary'}>
                                                    {employee.role}
                                                </Badge>
                                            </TableCell>
                                            <TableCell>
                                                <div className="font-mono text-sm">
                                                    {employee.risk_score !== null ? `${employee.risk_score}/50` : 'N/A'}
                                                </div>
                                            </TableCell>
                                            <TableCell>
                                                <Badge className={getRiskLevelColor(employee.risk_score)}>
                                                    {getRiskLevel(employee.risk_score)}
                                                </Badge>
                                            </TableCell>
                                            <TableCell className="font-mono text-sm">
                                                <div className="flex items-center gap-1">
                                                    <Mail className="h-3 w-3 text-muted-foreground" />
                                                    {employee.total_emails_sent?.toLocaleString() || 'N/A'}
                                                </div>
                                            </TableCell>
                                            <TableCell className="font-mono text-sm">
                                                <div className="flex items-center gap-1">
                                                    <Mail className="h-3 w-3 text-blue-500" />
                                                    {employee.total_external_emails?.toLocaleString() || 'N/A'}
                                                </div>
                                            </TableCell>
                                            <TableCell className="font-mono text-sm">
                                                <div className="flex items-center gap-1">
                                                    <Paperclip className="h-3 w-3 text-muted-foreground" />
                                                    {employee.total_attachments?.toLocaleString() || 'N/A'}
                                                </div>
                                            </TableCell>
                                            <TableCell className="font-mono text-sm">
                                                {employee.avg_email_size ? `${(employee.avg_email_size / 1024).toFixed(1)} KB` : 'N/A'}
                                            </TableCell>
                                            <TableCell className="text-sm text-muted-foreground">
                                                <div className="flex items-center gap-1">
                                                    <Calendar className="h-3 w-3" />
                                                    {formatDate(employee.last_updated)}
                                                </div>
                                            </TableCell>
                                            <TableCell className="text-right">
                                                <Button
                                                    variant="outline"
                                                    size="sm"
                                                    onClick={() => handleViewDetails(employee.id)}
                                                    disabled={loadingDetail}
                                                >
                                                    <Eye className="h-4 w-4 mr-1" />
                                                    View Details
                                                </Button>
                                            </TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        </div>
                    )}
                </CardContent>
            </Card>

            {/* Employee Detail Dialog */}
            <Dialog open={detailDialogOpen} onOpenChange={setDetailDialogOpen}>
                <DialogContent className="max-w-2xl">
                    <DialogHeader>
                        <DialogTitle>Employee Risk Assessment Details</DialogTitle>
                        <DialogDescription>
                            Detailed risk analysis for {selectedEmployee?.name || selectedEmployee?.email}
                        </DialogDescription>
                    </DialogHeader>

                    {selectedEmployee && (
                        <div className="space-y-6">
                            {/* Basic Info */}
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <h4 className="font-medium text-sm text-muted-foreground mb-2">Employee Information</h4>
                                    <div className="space-y-2">
                                        <div>
                                            <span className="text-sm font-medium">Name:</span>
                                            <span className="text-sm ml-2">{selectedEmployee.name || 'Unknown'}</span>
                                        </div>
                                        <div>
                                            <span className="text-sm font-medium">Email:</span>
                                            <span className="text-sm ml-2">{selectedEmployee.email}</span>
                                        </div>
                                        <div>
                                            <span className="text-sm font-medium">Role:</span>
                                            <Badge className="ml-2" variant={selectedEmployee.role === 'admin' ? 'default' : 'secondary'}>
                                                {selectedEmployee.role}
                                            </Badge>
                                        </div>
                                    </div>
                                </div>

                                <div>
                                    <h4 className="font-medium text-sm text-muted-foreground mb-2">Risk Assessment</h4>
                                    <div className="space-y-2">
                                        <div>
                                            <span className="text-sm font-medium">Risk Score:</span>
                                            <span className="text-sm ml-2 font-mono">
                                                {selectedEmployee.risk_assessment.score !== null
                                                    ? `${selectedEmployee.risk_assessment.score}/50`
                                                    : 'N/A'}
                                            </span>
                                        </div>
                                        <div>
                                            <span className="text-sm font-medium">Risk Level:</span>
                                            <Badge className={`ml-2 ${getRiskLevelColor(selectedEmployee.risk_assessment.score)}`}>
                                                {getRiskLevel(selectedEmployee.risk_assessment.score)}
                                            </Badge>
                                        </div>
                                        <div>
                                            <span className="text-sm font-medium">Last Updated:</span>
                                            <span className="text-sm ml-2">
                                                {formatDate(selectedEmployee.risk_assessment.last_updated)}
                                            </span>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            {/* Risk Factors */}
                            {selectedEmployee.risk_assessment.top_risk_factors &&
                                selectedEmployee.risk_assessment.top_risk_factors.length > 0 && (
                                    <div>
                                        <h4 className="font-medium text-sm text-muted-foreground mb-3">Top Risk Factors</h4>
                                        <div className="flex flex-wrap gap-2">
                                            {selectedEmployee.risk_assessment.top_risk_factors.map((factor, index) => (
                                                <Badge key={index} variant="outline" className="bg-red-50 text-red-700 border-red-200">
                                                    {factor}
                                                </Badge>
                                            ))}
                                        </div>
                                    </div>
                                )}

                            {/* Recommendations */}
                            {selectedEmployee.risk_assessment.recommendations &&
                                selectedEmployee.risk_assessment.recommendations.length > 0 && (
                                    <div>
                                        <h4 className="font-medium text-sm text-muted-foreground mb-3">Security Recommendations</h4>
                                        <ul className="space-y-2">
                                            {selectedEmployee.risk_assessment.recommendations.map((recommendation, index) => (
                                                <li key={index} className="flex items-start gap-2 text-sm">
                                                    <div className="w-1.5 h-1.5 bg-blue-500 rounded-full mt-2 flex-shrink-0" />
                                                    <span>{recommendation}</span>
                                                </li>
                                            ))}
                                        </ul>
                                    </div>
                                )}

                            {/* No Risk Data */}
                            {selectedEmployee.risk_assessment.score === null && (
                                <div className="text-center py-8 text-muted-foreground">
                                    <AlertTriangle className="h-12 w-12 mx-auto mb-4 opacity-50" />
                                    <p className="text-lg font-medium mb-2">No Risk Assessment Available</p>
                                    <p className="text-sm">
                                        Risk assessment data is not yet available for this employee.
                                    </p>
                                </div>
                            )}
                        </div>
                    )}
                </DialogContent>
            </Dialog>
        </div>
    )
}