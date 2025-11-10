import { useUser } from '@clerk/clerk-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Database, Edit, Trash2, RefreshCw, AlertTriangle, Save, X, Shield } from 'lucide-react'
import { useApi } from '@/hooks/use-api'
import { useToast } from '@/hooks/use-toast'
import { useEffect, useState } from 'react'
import { UserFeature } from '@/lib/api'

interface EditFormData {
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

export default function DbAdminPage() {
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
    const { toast } = useToast()
    const [features, setFeatures] = useState<UserFeature[]>([])
    const [loading, setLoading] = useState(true)
    const [error, setError] = useState<string | null>(null)
    const [refreshing, setRefreshing] = useState(false)

    // Edit dialog state
    const [editDialogOpen, setEditDialogOpen] = useState(false)
    const [editingFeature, setEditingFeature] = useState<UserFeature | null>(null)
    const [editFormData, setEditFormData] = useState<EditFormData | null>(null)
    const [saving, setSaving] = useState(false)

    // Delete dialog state
    const [deleteDialogOpen, setDeleteDialogOpen] = useState(false)
    const [deletingFeature, setDeletingFeature] = useState<UserFeature | null>(null)
    const [deleting, setDeleting] = useState(false)

    // Log page visit on component mount
    useEffect(() => {
        if (userLoaded && isInitialized && isReady && apiClient) {
            // Log the page visit for behavioral analysis
            apiClient.logPageVisit({ page_path: '/db-admin' }).catch(err => {
                console.warn('Failed to log page visit:', err)
            })
        }
    }, [userLoaded, isInitialized, isReady, apiClient])

    const fetchData = async () => {
        // Ensure authentication is fully ready before making API calls
        if (!isReady || !tokenVerified || !apiClient) {
            console.log('DB Admin - API client not ready for request:', {
                isReady,
                tokenVerified,
                hasApiClient: !!apiClient,
                authError
            })
            return
        }

        try {
            setError(null)
            console.log('DB Admin - Fetching user features with verified authentication...')
            const response = await apiClient.getUserFeatures(100, 0)

            if (response.error) {
                throw new Error(response.message)
            }

            setFeatures(response.data.features)
            console.log('DB Admin - Successfully fetched features:', response.data.features.length)
        } catch (err) {
            console.error('DB Admin - Error fetching data:', err)
            const errorMessage = err instanceof Error ? err.message : 'Failed to fetch data'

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
            console.log('DB Admin - Retrying authentication before data refresh...')
            await retryAuth()
            // fetchData will be called by the useEffect when auth is ready
        } else {
            await fetchData()
        }
    }

    const handleAuthRetry = async () => {
        console.log('DB Admin - Manual authentication retry initiated...')
        setError(null)
        await retryAuth()
    }

    const handleEdit = (feature: UserFeature) => {
        setEditingFeature(feature)
        setEditFormData({
            O: feature.O,
            C: feature.C,
            E: feature.E,
            A: feature.A,
            N: feature.N,
            total_external_emails: feature.total_external_emails,
            total_emails_sent: feature.total_emails_sent,
            total_attachments: feature.total_attachments,
            avg_email_size: feature.avg_email_size
        })
        setEditDialogOpen(true)
    }

    const handleSaveEdit = async () => {
        if (!editingFeature || !editFormData || !apiClient) return

        setSaving(true)
        try {
            const response = await apiClient.updateUserFeature(editingFeature.id, editFormData)

            if (response.error) {
                throw new Error(response.message)
            }

            toast({
                title: "Feature Updated",
                description: `Successfully updated features for ${editingFeature.user_email}`,
            })

            // Refresh the data
            await fetchData()
            setEditDialogOpen(false)
            setEditingFeature(null)
            setEditFormData(null)
        } catch (err) {
            toast({
                title: "Update Failed",
                description: err instanceof Error ? err.message : 'Failed to update feature',
                variant: "destructive"
            })
        } finally {
            setSaving(false)
        }
    }

    const handleDelete = (feature: UserFeature) => {
        setDeletingFeature(feature)
        setDeleteDialogOpen(true)
    }

    const handleConfirmDelete = async () => {
        if (!deletingFeature || !apiClient) return

        setDeleting(true)
        try {
            const response = await apiClient.deleteUserFeature(deletingFeature.id)

            if (response.error) {
                throw new Error(response.message)
            }

            toast({
                title: "Feature Deleted",
                description: `Successfully deleted features for ${deletingFeature.user_email}`,
            })

            // Refresh the data
            await fetchData()
            setDeleteDialogOpen(false)
            setDeletingFeature(null)
        } catch (err) {
            toast({
                title: "Delete Failed",
                description: err instanceof Error ? err.message : 'Failed to delete feature',
                variant: "destructive"
            })
        } finally {
            setDeleting(false)
        }
    }

    const updateFormField = (field: keyof EditFormData, value: string) => {
        if (!editFormData) return

        const numValue = field === 'avg_email_size' ? parseFloat(value) : parseInt(value)
        if (isNaN(numValue)) return

        setEditFormData({
            ...editFormData,
            [field]: numValue
        })
    }

    useEffect(() => {
        console.log('DB Admin useEffect - Auth State:', {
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
            console.log('DB Admin - All conditions met, fetching data...')
            fetchData()
        } else if (authError) {
            // Handle authentication errors
            setLoading(false)
            setError(`Authentication failed: ${authError}`)
        }
    }, [userLoaded, isReady, tokenVerified, apiClient, authError, isVerifying])

    const formatDate = (dateString: string) => {
        return new Date(dateString).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
        })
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
                        <p className="text-muted-foreground">Loading database features...</p>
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
                                <p className="font-medium text-red-800">Failed to load database features</p>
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
                        <div className="w-12 h-12 bg-gradient-to-br from-purple-500 to-pink-600 rounded-xl flex items-center justify-center">
                            <Database className="h-6 w-6 text-white" />
                        </div>
                        <div>
                            <h1 className="text-3xl font-bold text-gray-900">
                                Database Administration
                            </h1>
                            <p className="text-gray-600">
                                Manage user features and behavioral data
                            </p>
                        </div>
                    </div>
                    <div className="flex items-center gap-3">
                        <Badge variant="outline" className="bg-purple-100 text-purple-800">
                            {user?.firstName || 'User'} Access
                        </Badge>
                        <Button onClick={handleRefresh} disabled={refreshing} variant="outline" size="sm">
                            <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
                            Refresh
                        </Button>
                    </div>
                </div>
            </div>

            {/* Warning Notice */}
            <Card className="mb-6 border-amber-200 bg-amber-50">
                <CardContent className="pt-6">
                    <div className="flex items-center gap-3">
                        <AlertTriangle className="h-5 w-5 text-amber-600" />
                        <div>
                            <p className="font-medium text-amber-800">Sensitive Data Access</p>
                            <p className="text-sm text-amber-700">
                                This page provides access to user behavioral data. All access is logged and monitored for security purposes.
                            </p>
                        </div>
                    </div>
                </CardContent>
            </Card>

            {/* Features Table */}
            <Card>
                <CardHeader>
                    <CardTitle>User Features Database</CardTitle>
                    <CardDescription>
                        View and manage user behavioral features used for risk assessment
                    </CardDescription>
                </CardHeader>
                <CardContent>
                    {features.length === 0 ? (
                        <div className="text-center py-12 text-muted-foreground">
                            <Database className="h-12 w-12 mx-auto mb-4 opacity-50" />
                            <p className="text-lg font-medium mb-2">No Features Found</p>
                            <p className="text-sm">
                                No user features are currently in the database.
                            </p>
                        </div>
                    ) : (
                        <div className="rounded-md border overflow-x-auto">
                            <Table>
                                <TableHeader>
                                    <TableRow>
                                        <TableHead className="min-w-[200px]">User</TableHead>
                                        <TableHead>O</TableHead>
                                        <TableHead>C</TableHead>
                                        <TableHead>E</TableHead>
                                        <TableHead>A</TableHead>
                                        <TableHead>N</TableHead>
                                        <TableHead className="min-w-[120px]">Total Emails</TableHead>
                                        <TableHead className="min-w-[120px]">External Emails</TableHead>
                                        <TableHead className="min-w-[120px]">Attachments</TableHead>
                                        <TableHead className="min-w-[120px]">Avg Size (KB)</TableHead>
                                        <TableHead>Updated</TableHead>
                                        <TableHead className="text-right min-w-[150px]">Actions</TableHead>
                                    </TableRow>
                                </TableHeader>
                                <TableBody>
                                    {features.map((feature) => (
                                        <TableRow key={feature.id}>
                                            <TableCell>
                                                <div>
                                                    <div className="font-medium">{feature.user_name || 'Unknown'}</div>
                                                    <div className="text-sm text-muted-foreground">{feature.user_email}</div>
                                                </div>
                                            </TableCell>
                                            <TableCell className="font-mono text-sm">{feature.O}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.C}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.E}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.A}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.N}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.total_emails_sent.toLocaleString()}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.total_external_emails.toLocaleString()}</TableCell>
                                            <TableCell className="font-mono text-sm">{feature.total_attachments.toLocaleString()}</TableCell>
                                            <TableCell className="font-mono text-sm">{(feature.avg_email_size / 1024).toFixed(1)}</TableCell>
                                            <TableCell className="text-sm text-muted-foreground">
                                                {formatDate(feature.updated_at)}
                                            </TableCell>
                                            <TableCell className="text-right">
                                                <div className="flex gap-2 justify-end">
                                                    <Button
                                                        variant="outline"
                                                        size="sm"
                                                        onClick={() => handleEdit(feature)}
                                                    >
                                                        <Edit className="h-4 w-4 mr-1" />
                                                        Edit
                                                    </Button>
                                                    <Button
                                                        variant="outline"
                                                        size="sm"
                                                        onClick={() => handleDelete(feature)}
                                                        className="text-red-600 hover:text-red-700"
                                                    >
                                                        <Trash2 className="h-4 w-4 mr-1" />
                                                        Delete
                                                    </Button>
                                                </div>
                                            </TableCell>
                                        </TableRow>
                                    ))}
                                </TableBody>
                            </Table>
                        </div>
                    )}
                </CardContent>
            </Card>

            {/* Edit Dialog */}
            <Dialog open={editDialogOpen} onOpenChange={setEditDialogOpen}>
                <DialogContent className="max-w-2xl">
                    <DialogHeader>
                        <DialogTitle>Edit User Features</DialogTitle>
                        <DialogDescription>
                            Modify behavioral features for {editingFeature?.user_name || editingFeature?.user_email}
                        </DialogDescription>
                    </DialogHeader>

                    {editFormData && (
                        <div className="grid grid-cols-2 gap-4 py-4">
                            <div className="space-y-2">
                                <Label htmlFor="O">Openness (15-50)</Label>
                                <Input
                                    id="O"
                                    type="number"
                                    min="15"
                                    max="50"
                                    value={editFormData.O}
                                    onChange={(e) => updateFormField('O', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="C">Conscientiousness (15-50)</Label>
                                <Input
                                    id="C"
                                    type="number"
                                    min="15"
                                    max="50"
                                    value={editFormData.C}
                                    onChange={(e) => updateFormField('C', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="E">Extraversion (15-50)</Label>
                                <Input
                                    id="E"
                                    type="number"
                                    min="15"
                                    max="50"
                                    value={editFormData.E}
                                    onChange={(e) => updateFormField('E', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="A">Agreeableness (15-50)</Label>
                                <Input
                                    id="A"
                                    type="number"
                                    min="15"
                                    max="50"
                                    value={editFormData.A}
                                    onChange={(e) => updateFormField('A', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="N">Neuroticism (15-50)</Label>
                                <Input
                                    id="N"
                                    type="number"
                                    min="15"
                                    max="50"
                                    value={editFormData.N}
                                    onChange={(e) => updateFormField('N', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="total_emails_sent">Total Emails Sent</Label>
                                <Input
                                    id="total_emails_sent"
                                    type="number"
                                    min="0"
                                    value={editFormData.total_emails_sent}
                                    onChange={(e) => updateFormField('total_emails_sent', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="total_external_emails">External Emails</Label>
                                <Input
                                    id="total_external_emails"
                                    type="number"
                                    min="0"
                                    value={editFormData.total_external_emails}
                                    onChange={(e) => updateFormField('total_external_emails', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2">
                                <Label htmlFor="total_attachments">Total Attachments</Label>
                                <Input
                                    id="total_attachments"
                                    type="number"
                                    min="0"
                                    value={editFormData.total_attachments}
                                    onChange={(e) => updateFormField('total_attachments', e.target.value)}
                                />
                            </div>
                            <div className="space-y-2 col-span-2">
                                <Label htmlFor="avg_email_size">Average Email Size (bytes)</Label>
                                <Input
                                    id="avg_email_size"
                                    type="number"
                                    min="0"
                                    step="0.01"
                                    value={editFormData.avg_email_size}
                                    onChange={(e) => updateFormField('avg_email_size', e.target.value)}
                                />
                            </div>
                        </div>
                    )}

                    <DialogFooter>
                        <Button variant="outline" onClick={() => setEditDialogOpen(false)}>
                            <X className="h-4 w-4 mr-2" />
                            Cancel
                        </Button>
                        <Button onClick={handleSaveEdit} disabled={saving}>
                            {saving ? (
                                <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                            ) : (
                                <Save className="h-4 w-4 mr-2" />
                            )}
                            Save Changes
                        </Button>
                    </DialogFooter>
                </DialogContent>
            </Dialog>

            {/* Delete Confirmation Dialog */}
            <Dialog open={deleteDialogOpen} onOpenChange={setDeleteDialogOpen}>
                <DialogContent>
                    <DialogHeader>
                        <DialogTitle>Confirm Deletion</DialogTitle>
                        <DialogDescription>
                            Are you sure you want to delete the feature record for{' '}
                            <strong>{deletingFeature?.user_name || deletingFeature?.user_email}</strong>?
                            This action cannot be undone.
                        </DialogDescription>
                    </DialogHeader>

                    <DialogFooter>
                        <Button variant="outline" onClick={() => setDeleteDialogOpen(false)}>
                            Cancel
                        </Button>
                        <Button
                            variant="destructive"
                            onClick={handleConfirmDelete}
                            disabled={deleting}
                        >
                            {deleting ? (
                                <RefreshCw className="h-4 w-4 mr-2 animate-spin" />
                            ) : (
                                <Trash2 className="h-4 w-4 mr-2" />
                            )}
                            Delete
                        </Button>
                    </DialogFooter>
                </DialogContent>
            </Dialog>
        </div>
    )
}