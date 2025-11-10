import { type ClassValue, clsx } from "clsx"
import { twMerge } from "tailwind-merge"

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatRiskScore(score: number | null): string {
  if (score === null || score === undefined) {
    return "N/A"
  }
  return `${score.toFixed(1)}/50`
}

export function getRiskLevel(score: number | null): 'Low' | 'Medium' | 'High' | 'Unknown' {
  if (score === null || score === undefined) {
    return 'Unknown'
  }
  
  if (score < 20) return 'Low'
  if (score < 35) return 'Medium'
  return 'High'
}

export function getRiskLevelColor(level: string): string {
  switch (level) {
    case 'Low':
      return 'text-green-600 bg-green-50 border-green-200'
    case 'Medium':
      return 'text-yellow-600 bg-yellow-50 border-yellow-200'
    case 'High':
      return 'text-red-600 bg-red-50 border-red-200'
    default:
      return 'text-gray-600 bg-gray-50 border-gray-200'
  }
}

export function formatDate(dateString: string | null): string {
  if (!dateString) return 'Never'
  
  try {
    const date = new Date(dateString)
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  } catch {
    return 'Invalid date'
  }
}

export function getApiUrl(): string {
  return import.meta.env.VITE_API_URL || 'http://localhost:8000'
}