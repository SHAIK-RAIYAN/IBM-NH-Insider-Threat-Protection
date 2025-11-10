import { SignIn } from '@clerk/clerk-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Shield, ArrowLeft, Lock, Eye } from 'lucide-react'
import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { motion } from 'framer-motion'

export default function SignInPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-400 via-gray-900 to-black flex items-center justify-center p-4 relative overflow-hidden">
      {/* Background Pattern */}
      <div className="absolute inset-0 opacity-10">
        <div className="absolute inset-0 bg-gradient-to-r from-blue-500/20 to-purple-500/20" />
        <div className="absolute top-0 left-0 w-full h-full bg-[radial-gradient(circle_at_50%_50%,rgba(59,130,246,0.1),transparent_50%)]" />
      </div>

      <div className="w-full max-w-md relative z-10">
        {/* Back to Home Button */}
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6 }}
          className="mb-8"
        >
          <Button variant="ghost" asChild className="text-gray-400 hover:text-white hover:bg-white/10 border border-gray-700 hover:border-gray-600">
            <Link to="/" className="flex items-center gap-2">
              <ArrowLeft className="h-4 w-4" />
              Back to Home
            </Link>
          </Button>
        </motion.div>

        {/* Sign In Card */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.2 }}
        >
          <Card className="bg-white/5 backdrop-blur-xl border-white/10 shadow-2xl">
            <CardHeader className="text-center pb-6">
              <div className="flex justify-center mb-6">
                <div className="w-16 h-16 bg-gradient-to-br from-blue-500 to-purple-600 rounded-2xl flex items-center justify-center shadow-2xl">
                  <Shield className="h-8 w-8 text-white" />
                </div>
              </div>
              <CardTitle className="text-3xl font-bold text-white mb-2">
                Sign In to Dashboard
              </CardTitle>
              <CardDescription className="text-lg text-gray-300">
                Access your insider threat risk assessment dashboard
              </CardDescription>
            </CardHeader>
            
            <CardContent className="px-8 pb-8">
              {/* Clerk Sign In Component */}
              <div className="flex justify-center">
                <SignIn 
                  afterSignInUrl="/dashboard"
                  redirectUrl="/dashboard"
                  appearance={{
                    elements: {
                      rootBox: "w-full",
                      card: "shadow-none border-0 bg-transparent",
                      headerTitle: "hidden",
                      headerSubtitle: "hidden",
                      socialButtonsBlockButton: "w-full bg-white/10 border-white/20 text-white hover:bg-white/20",
                      formButtonPrimary: "w-full bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-700 hover:to-purple-700 border-0",
                      footerActionLink: "text-blue-400 hover:text-blue-300",
                      formFieldInput: "bg-white/10 border-white/20 text-white placeholder:text-gray-400",
                      formFieldLabel: "text-gray-300",
                      identityPreviewText: "text-gray-300",
                      identityPreviewEditButton: "text-blue-400 hover:text-blue-300"
                    },
                    variables: {
                      colorPrimary: "#3b82f6",
                      colorBackground: "transparent",
                      colorInputBackground: "rgba(255,255,255,0.1)",
                      colorInputText: "#ffffff",
                      colorText: "#ffffff",
                      colorTextSecondary: "#d1d5db"
                    }
                  }}
                />
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Security Features */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.4 }}
          className="mt-8 grid grid-cols-2 gap-4"
        >
          <Card className="bg-white/5 backdrop-blur-md border-white/10">
            <CardContent className="p-4 text-center">
              <div className="w-10 h-10 bg-gradient-to-br from-green-500 to-green-600 rounded-xl flex items-center justify-center mx-auto mb-3">
                <Lock className="h-5 w-5 text-white" />
              </div>
              <p className="text-sm font-medium text-white mb-1">
                Secure Login
              </p>
              <p className="text-xs text-gray-400">
                Enterprise-grade authentication
              </p>
            </CardContent>
          </Card>

          <Card className="bg-white/5 backdrop-blur-md border-white/10">
            <CardContent className="p-4 text-center">
              <div className="w-10 h-10 bg-gradient-to-br from-blue-500 to-blue-600 rounded-xl flex items-center justify-center mx-auto mb-3">
                <Eye className="h-5 w-5 text-white" />
              </div>
              <p className="text-sm font-medium text-white mb-1">
                Role-Based Access
              </p>
              <p className="text-xs text-gray-400">
                Personalized dashboard
              </p>
            </CardContent>
          </Card>
        </motion.div>

        {/* Security Notice */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.6, delay: 0.6 }}
        >
          <Card className="mt-6 bg-gradient-to-r from-amber-500/10 to-orange-500/10 border-amber-500/20 backdrop-blur-md">
            <CardContent className="p-6">
              <div className="flex items-start gap-4">
                <div className="w-8 h-8 bg-gradient-to-br from-amber-500 to-orange-500 rounded-lg flex items-center justify-center flex-shrink-0">
                  <Shield className="h-4 w-4 text-white" />
                </div>
                <div className="text-sm">
                  <p className="font-medium text-amber-800 mb-2">
                    Secure Authentication
                  </p>
                  <p className="text-black leading-relaxed">
                    Your login is protected by enterprise-grade security with multi-factor authentication. 
                    Only authorized personnel can access the dashboard.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>

        {/* Help Text */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ duration: 0.6, delay: 0.8 }}
          className="mt-8 text-center text-sm text-gray-400"
        >
          <p>
            Need help accessing your account?{' '}
            <a 
              href="mailto:support@company.com" 
              className="text-blue-400 hover:text-blue-300 font-medium transition-colors"
            >
              Contact Support
            </a>
          </p>
        </motion.div>
      </div>
    </div>
  )
}