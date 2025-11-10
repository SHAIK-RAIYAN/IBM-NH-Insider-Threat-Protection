import { Link } from 'react-router-dom'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Globe } from '@/components/ui/globe'
import { Shield, Users, Brain, Activity, Zap } from 'lucide-react'
import { motion } from 'framer-motion'

export default function LandingPage() {
    return (
        <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-indigo-50 text-gray-900 overflow-hidden">
            {/* Hero Section with Globe */}
            <div className="relative min-h-screen flex items-center justify-center">
                {/* Background Globe */}
                <div className="absolute inset-0 flex items-center justify-center">
                    <Globe className="w-[800px] h-[800px] opacity-20" />
                </div>

                {/* Gradient Overlay */}
                <div className="absolute inset-0 bg-gradient-to-b from-white/10 via-transparent to-blue-50/30" />

                {/* Hero Content */}
                <div className="relative z-10 text-center max-w-6xl mx-auto px-4">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8 }}
                        className="flex justify-center mb-8"
                    >
                        <div className="w-20 h-20 bg-gradient-to-br from-blue-600 to-indigo-700 rounded-3xl flex items-center justify-center shadow-xl">
                            <Shield className="h-10 w-10 text-white" />
                        </div>
                    </motion.div>

                    <motion.h1
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, delay: 0.2 }}
                        className="text-5xl md:text-7xl font-bold mb-6 bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-700 bg-clip-text text-transparent"
                    >
                        Insider Threat
                        <span className="block">Predictive Dashboard</span>
                    </motion.h1>

                    <motion.p
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, delay: 0.4 }}
                        className="text-xl md:text-2xl text-gray-600 mb-12 max-w-4xl mx-auto leading-relaxed"
                    >
                        Advanced machine learning algorithms analyze behavioral patterns and psychometric data
                        to identify potential insider threats before they become critical security incidents.
                    </motion.p>

                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8, delay: 0.6 }}
                        className="flex flex-col sm:flex-row gap-6 justify-center"
                    >
                        <Button asChild size="lg" className="text-lg px-10 py-4 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 border-0 shadow-xl text-white">
                            <Link to="/sign-in">
                                <Shield className="mr-2 h-5 w-5" />
                                Access Dashboard
                            </Link>
                        </Button>
                        <Button variant="outline" size="lg" className="text-lg px-10 py-4 border-gray-300 text-gray-700 hover:bg-gray-50 hover:text-gray-900 bg-white/80 backdrop-blur-sm">
                            <Brain className="mr-2 h-5 w-5" />
                            Learn More
                        </Button>
                    </motion.div>
                </div>

                {/* Floating Stats */}
                <motion.div
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ duration: 1, delay: 0.8 }}
                    className="absolute bottom-20 left-1/2 transform -translate-x-1/2 flex gap-8 text-center"
                >
                    <div className="bg-white/80 backdrop-blur-md rounded-2xl p-6 border border-gray-200 shadow-lg">
                        <div className="text-3xl font-bold text-blue-600">5-50</div>
                        <div className="text-sm text-gray-600">Risk Score Range</div>
                    </div>
                    <div className="bg-white/80 backdrop-blur-md rounded-2xl p-6 border border-gray-200 shadow-lg">
                        <div className="text-3xl font-bold text-indigo-600">ML</div>
                        <div className="text-sm text-gray-600">Powered Analytics</div>
                    </div>
                    <div className="bg-white/80 backdrop-blur-md rounded-2xl p-6 border border-gray-200 shadow-lg">
                        <div className="text-3xl font-bold text-green-600">24/7</div>
                        <div className="text-sm text-gray-600">Monitoring</div>
                    </div>
                </motion.div>
            </div>

            {/* Features Section */}
            <div className="relative py-24 bg-gradient-to-b from-white to-gray-50">
                <div className="container mx-auto px-4">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8 }}
                        viewport={{ once: true }}
                        className="text-center mb-16"
                    >
                        <h2 className="text-4xl md:text-5xl font-bold mb-6 bg-gradient-to-r from-blue-600 to-indigo-600 bg-clip-text text-transparent">
                            Comprehensive Threat Detection
                        </h2>
                        <p className="text-xl text-gray-600 max-w-3xl mx-auto leading-relaxed">
                            Our advanced system combines behavioral analysis, machine learning, and real-time monitoring
                            to provide actionable insights into potential security risks.
                        </p>
                    </motion.div>

                    <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-8">
                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.8, delay: 0.1 }}
                            viewport={{ once: true }}
                        >
                            <Card className="bg-white/90 backdrop-blur-md border-gray-200 hover:bg-white hover:shadow-xl transition-all duration-300 group shadow-lg">
                                <CardHeader>
                                    <div className="w-14 h-14 bg-gradient-to-br from-blue-500 to-blue-600 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300">
                                        <Brain className="h-7 w-7 text-white" />
                                    </div>
                                    <CardTitle className="text-gray-900 text-xl">Predictive Analytics</CardTitle>
                                    <CardDescription className="text-gray-600">
                                        Machine learning algorithms analyze behavioral patterns to predict potential threats
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ul className="text-sm text-gray-500 space-y-3">
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-blue-500" />
                                            Isolation Forest anomaly detection
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-blue-500" />
                                            OCEAN personality trait analysis
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-blue-500" />
                                            Email behavior monitoring
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-blue-500" />
                                            Risk score calculation (5-50 scale)
                                        </li>
                                    </ul>
                                </CardContent>
                            </Card>
                        </motion.div>

                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.8, delay: 0.2 }}
                            viewport={{ once: true }}
                        >
                            <Card className="bg-white/90 backdrop-blur-md border-gray-200 hover:bg-white hover:shadow-xl transition-all duration-300 group shadow-lg">
                                <CardHeader>
                                    <div className="w-14 h-14 bg-gradient-to-br from-green-500 to-green-600 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300">
                                        <Users className="h-7 w-7 text-white" />
                                    </div>
                                    <CardTitle className="text-gray-900 text-xl">Role-Based Access</CardTitle>
                                    <CardDescription className="text-gray-600">
                                        Secure, role-based dashboard access with appropriate data visibility
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ul className="text-sm text-gray-500 space-y-3">
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-green-500" />
                                            Admin comprehensive overview
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-green-500" />
                                            Employee personal insights
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-green-500" />
                                            Privacy-protected data access
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-green-500" />
                                            Google SSO integration
                                        </li>
                                    </ul>
                                </CardContent>
                            </Card>
                        </motion.div>

                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            transition={{ duration: 0.8, delay: 0.3 }}
                            viewport={{ once: true }}
                        >
                            <Card className="bg-white/90 backdrop-blur-md border-gray-200 hover:bg-white hover:shadow-xl transition-all duration-300 group shadow-lg">
                                <CardHeader>
                                    <div className="w-14 h-14 bg-gradient-to-br from-purple-500 to-purple-600 rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform duration-300">
                                        <Activity className="h-7 w-7 text-white" />
                                    </div>
                                    <CardTitle className="text-gray-900 text-xl">Real-Time Monitoring</CardTitle>
                                    <CardDescription className="text-gray-600">
                                        Continuous monitoring and instant alerts for suspicious activities
                                    </CardDescription>
                                </CardHeader>
                                <CardContent>
                                    <ul className="text-sm text-gray-500 space-y-3">
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-purple-500" />
                                            24/7 behavioral monitoring
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-purple-500" />
                                            Instant security alerts
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-purple-500" />
                                            Email notifications
                                        </li>
                                        <li className="flex items-center gap-2">
                                            <Zap className="h-4 w-4 text-purple-500" />
                                            Risk threshold monitoring
                                        </li>
                                    </ul>
                                </CardContent>
                            </Card>
                        </motion.div>
                    </div>
                </div>
            </div>

            {/* CTA Section */}
            <div className="relative py-24 bg-gradient-to-r from-blue-600 to-indigo-700">
                <div className="container mx-auto px-4 text-center">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8 }}
                        viewport={{ once: true }}
                    >
                        <h2 className="text-4xl md:text-5xl font-bold text-white mb-6">
                            Ready to Secure Your Organization?
                        </h2>
                        <p className="text-xl text-blue-100 mb-12 max-w-3xl mx-auto">
                            Join the next generation of insider threat detection with our AI-powered dashboard.
                        </p>
                        <Button asChild size="lg" className="text-lg px-12 py-4 bg-white text-blue-600 hover:bg-gray-50 shadow-xl">
                            <Link to="/sign-in">
                                <Shield className="mr-2 h-5 w-5" />
                                Get Started Now
                            </Link>
                        </Button>
                    </motion.div>
                </div>
            </div>
        </div>
    )
}