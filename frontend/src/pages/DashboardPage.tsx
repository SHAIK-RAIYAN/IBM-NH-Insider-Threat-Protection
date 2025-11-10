import { useUser } from '@clerk/clerk-react'
import { useEffect, useState } from 'react'
import { useApi } from '@/hooks/use-api'
import AdminDashboard from './AdminDashboard'
import EmployeeDashboard from './EmployeeDashboard'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Loader2 } from 'lucide-react'

export default function DashboardPage() {
  const { user, isLoaded } = useUser()
  const { isInitialized } = useApi()
  const [isAdmin, setIsAdmin] = useState<boolean | null>(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (isLoaded && user && isInitialized) {
      // Check if user is admin based on email
      const adminEmail = 'shaikraiyan200@gmail.com'
      const userEmail = user.primaryEmailAddress?.emailAddress
      
      if (userEmail) {
        const isUserAdmin = userEmail.toLowerCase() === adminEmail.toLowerCase()
        setIsAdmin(isUserAdmin)
      } else {
        setIsAdmin(false)
      }
      
      setLoading(false)
    }
  }, [isLoaded, user, isInitialized])

  // Show loading state while Clerk is loading or we're determining role
  if (!isLoaded || !isInitialized || loading) {
    return (
      <div className="container mx-auto px-4 py-8">
        <Card className="max-w-md mx-auto">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Loader2 className="h-5 w-5 animate-spin" />
              Loading Dashboard
            </CardTitle>
            <CardDescription>
              Please wait while we load your dashboard...
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-2 text-sm text-muted-foreground">
              <p>• Authenticating user</p>
              <p>• Determining access level</p>
              <p>• Preparing dashboard</p>
            </div>
          </CardContent>
        </Card>
      </div>
    )
  }

  // Show error state if user is not loaded properly
  if (!user) {
    return (
      <div className="container mx-auto px-4 py-8">
        <Card className="max-w-md mx-auto border-destructive">
          <CardHeader>
            <CardTitle className="text-destructive">Authentication Error</CardTitle>
            <CardDescription>
              Unable to load user information. Please try refreshing the page.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted-foreground">
              If this problem persists, please contact support.
            </p>
          </CardContent>
        </Card>
      </div>
    )
  }

  // Render appropriate dashboard based on user role
  if (isAdmin) {
    return <AdminDashboard />
  } else {
    return <EmployeeDashboard />
  }
}