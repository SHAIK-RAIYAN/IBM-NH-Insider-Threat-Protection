import { Routes, Route, useLocation } from 'react-router-dom'
import { SignedIn, SignedOut, UserButton, useUser } from '@clerk/clerk-react'
import LandingPage from './pages/LandingPage'
import SignInPage from './pages/SignInPage'
import DashboardPage from './pages/DashboardPage'
import DbAdminPage from './pages/DbAdminPage'
import EmployeeDetailsPage from './pages/EmployeeDetailsPage'
import AlertsPage from './pages/AlertsPage'
import { Toaster } from './components/ui/toaster'
import { Badge } from './components/ui/badge'
import { ErrorBoundary } from './components/ErrorBoundary'

function App() {
  const location = useLocation()
  const { user } = useUser()

  // Don't show header on landing page
  const showHeader = location.pathname !== '/' || user

  return (
    <ErrorBoundary>
      <div className="min-h-screen bg-background">
        {/* Header */}
        {showHeader && (
          <header className="border-b bg-white/95 backdrop-blur supports-[backdrop-filter]:bg-white/60">
            <div className="container mx-auto px-4 py-4 flex justify-between items-center">
              <div className="flex items-center space-x-3">
                <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                  <span className="text-primary-foreground font-bold text-sm">IT</span>
                </div>
                <div>
                  <h1 className="text-xl font-semibold">Insider Threat Dashboard</h1>
                  <SignedIn>
                    {user?.primaryEmailAddress?.emailAddress === 'shaikraiyan2005@gmail.com' ? (
                      <Badge variant="secondary" className="text-xs bg-blue-100 text-blue-800">
                        Administrator
                      </Badge>
                    ) : (
                      <Badge variant="outline" className="text-xs">
                        Employee
                      </Badge>
                    )}
                  </SignedIn>
                </div>
              </div>

              <SignedIn>
                <div className="flex items-center gap-4">
                  {/* Navigation Links */}
                  <nav className="hidden md:flex items-center gap-2">
                    <a
                      href="/dashboard"
                      className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${location.pathname === '/dashboard' || location.pathname === '/'
                        ? 'bg-blue-100 text-blue-900'
                        : 'text-gray-700 hover:text-gray-900 hover:bg-gray-100'
                        }`}
                    >
                      Dashboard
                    </a>
                    {user?.primaryEmailAddress?.emailAddress === 'shaikraiyan2005@gmail.com' && (
                      <>
                        <a
                          href="/employee-details"
                          className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${location.pathname === '/employee-details'
                            ? 'bg-blue-100 text-blue-900'
                            : 'text-gray-700 hover:text-gray-900 hover:bg-gray-100'
                            }`}
                        >
                          Employee Details
                        </a>
                        <a
                          href="/alerts"
                          className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${location.pathname === '/alerts'
                            ? 'bg-blue-100 text-blue-900'
                            : 'text-gray-700 hover:text-gray-900 hover:bg-gray-100'
                            }`}
                        >
                          🔔 Alerts
                        </a>
                      </>
                    )}
                    <a
                      href="/db-admin"
                      className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${location.pathname === '/db-admin'
                        ? 'bg-blue-100 text-blue-900'
                        : 'text-gray-700 hover:text-gray-900 hover:bg-gray-100'
                        }`}
                    >
                      DB Admin
                    </a>
                  </nav>

                  <div className="text-right hidden sm:block">
                    <p className="text-sm font-medium">
                      {user?.firstName || 'User'}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {user?.primaryEmailAddress?.emailAddress}
                    </p>
                  </div>
                  <UserButton
                    afterSignOutUrl="/"
                    appearance={{
                      elements: {
                        avatarBox: "w-9 h-9",
                        userButtonPopoverCard: "shadow-lg border",
                        userButtonPopoverActionButton: "hover:bg-gray-50"
                      }
                    }}
                  />
                </div>
              </SignedIn>
            </div>
          </header>
        )}

        {/* Main Content */}
        <main className={showHeader ? '' : 'min-h-screen'}>
          <ErrorBoundary>
            <SignedOut>
              <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route path="/sign-in" element={<SignInPage />} />
                <Route path="/sign-up" element={<SignInPage />} />
                <Route path="*" element={<LandingPage />} />
              </Routes>
            </SignedOut>

            <SignedIn>
              <Routes>
                <Route path="/" element={<DashboardPage />} />
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/employee-details" element={<EmployeeDetailsPage />} />
                <Route path="/alerts" element={<AlertsPage />} />
                <Route path="/db-admin" element={<DbAdminPage />} />
                <Route path="/sign-in" element={<DashboardPage />} />
                <Route path="/sign-up" element={<DashboardPage />} />
                <Route path="*" element={<DashboardPage />} />
              </Routes>
            </SignedIn>
          </ErrorBoundary>
        </main>

        {/* Toast notifications */}
        <Toaster />
      </div>
    </ErrorBoundary>
  )
}

export default App