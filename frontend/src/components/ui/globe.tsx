import { useEffect, useRef, useState } from 'react'
// import { motion } from 'framer-motion'

interface GlobeProps {
  className?: string
}

export function Globe({ className }: GlobeProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const [hasError, setHasError] = useState(false)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // Add error handling for canvas operations
    const safeCanvasOperation = (operation: () => void) => {
      try {
        operation()
      } catch (error) {
        console.warn('Globe canvas operation failed:', error)
        setHasError(true)
      }
    }

    // Set canvas size
    const resizeCanvas = () => {
      const rect = canvas.getBoundingClientRect()
      canvas.width = rect.width * window.devicePixelRatio
      canvas.height = rect.height * window.devicePixelRatio
      ctx.scale(window.devicePixelRatio, window.devicePixelRatio)
    }

    resizeCanvas()
    window.addEventListener('resize', resizeCanvas)

    // Globe animation
    let animationId: number
    let rotation = 0

    const animate = () => {
      const rect = canvas.getBoundingClientRect()
      const centerX = rect.width / 2
      const centerY = rect.height / 2
      const radius = Math.max(Math.min(centerX, centerY) * 0.8, 10) // Ensure minimum radius

      // Skip animation if canvas is too small
      if (rect.width < 20 || rect.height < 20) {
        animationId = requestAnimationFrame(animate)
        return
      }

      // Clear canvas
      ctx.clearRect(0, 0, rect.width, rect.height)

      // Draw globe background
      ctx.beginPath()
      ctx.arc(centerX, centerY, radius, 0, Math.PI * 2)
      ctx.fillStyle = 'rgba(59, 130, 246, 0.1)'
      ctx.fill()
      ctx.strokeStyle = 'rgba(59, 130, 246, 0.3)'
      ctx.lineWidth = 2
      ctx.stroke()

      // Draw rotating grid lines
      ctx.strokeStyle = 'rgba(59, 130, 246, 0.2)'
      ctx.lineWidth = 1

      // Longitude lines
      for (let i = 0; i < 12; i++) {
        const angle = (i * Math.PI) / 6 + rotation
        const radiusX = Math.abs(radius * Math.cos(angle))
        const radiusY = radius

        if (radiusX > 0 && radiusY > 0) {
          safeCanvasOperation(() => {
            ctx.beginPath()
            ctx.ellipse(centerX, centerY, radiusX, radiusY, angle, 0, Math.PI * 2)
            ctx.stroke()
          })
        }
      }

      // Latitude lines
      for (let i = 1; i < 6; i++) {
        const y = centerY + (radius * (i - 3)) / 3
        const ellipseRadius = radius * Math.sqrt(Math.max(0, 1 - Math.pow((i - 3) / 3, 2)))
        const ellipseHeight = ellipseRadius * 0.3

        if (ellipseRadius > 0 && ellipseHeight > 0) {
          safeCanvasOperation(() => {
            ctx.beginPath()
            ctx.ellipse(centerX, y, ellipseRadius, ellipseHeight, 0, 0, Math.PI * 2)
            ctx.stroke()
          })
        }
      }

      // Draw connection points (representing threat monitoring)
      const points = [
        { x: centerX + radius * 0.3, y: centerY - radius * 0.2 },
        { x: centerX - radius * 0.4, y: centerY + radius * 0.1 },
        { x: centerX + radius * 0.2, y: centerY + radius * 0.4 },
        { x: centerX - radius * 0.1, y: centerY - radius * 0.5 },
      ]

      points.forEach((point, index) => {
        const pulse = Math.sin(Date.now() * 0.003 + index) * 0.5 + 0.5

        ctx.beginPath()
        ctx.arc(point.x, point.y, 3 + pulse * 2, 0, Math.PI * 2)
        ctx.fillStyle = `rgba(239, 68, 68, ${0.6 + pulse * 0.4})`
        ctx.fill()

        // Draw connection lines
        ctx.beginPath()
        ctx.moveTo(centerX, centerY)
        ctx.lineTo(point.x, point.y)
        ctx.strokeStyle = `rgba(239, 68, 68, ${0.2 + pulse * 0.3})`
        ctx.lineWidth = 1
        ctx.stroke()
      })

      rotation += 0.005
      animationId = requestAnimationFrame(animate)
    }

    animate()

    return () => {
      window.removeEventListener('resize', resizeCanvas)
      cancelAnimationFrame(animationId)
    }
  }, [])

  // Fallback UI if canvas fails
  if (hasError) {
    return (
      <div className={`relative ${className} flex items-center justify-center`}>
        <div className="w-32 h-32 rounded-full bg-gradient-to-br from-blue-500/20 to-purple-500/20 border-2 border-blue-500/30 flex items-center justify-center">
          <div className="w-16 h-16 rounded-full bg-blue-500/40 animate-pulse" />
        </div>
      </div>
    )
  }

  return (
    <div className={`relative ${className}`}>
      <canvas
        ref={canvasRef}
        className="w-full h-full"
        style={{ width: '100%', height: '100%' }}
      />
    </div>
  )
}