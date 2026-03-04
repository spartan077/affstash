'use client'

import { useSession, signOut } from '@/lib/auth'
import { useRouter } from 'next/navigation'
import { useEffect, useState } from 'react'
import { listJobs } from '@/lib/api'
import VideoInput from '@/components/VideoInput'
import Link from 'next/link'

interface Job {
  job_id: string
  status: string
  created_at: string
  input_type: string
  input_value: string
  extracted_entities?: any
  affiliate_report?: any
}

export default function DashboardPage() {
  const { user, loading } = useSession()
  const router = useRouter()
  const [jobs, setJobs] = useState<Job[]>([])
  const [jobsLoading, setJobsLoading] = useState(true)

  // Fetch jobs when component mounts
  useEffect(() => {
    if (user) {
      fetchJobs()
    }
  }, [user])

  const fetchJobs = async () => {
    try {
      setJobsLoading(true)
      const data = await listJobs(20)
      setJobs(data)
    } catch (error: any) {
      console.error('Failed to fetch jobs:', error)
    } finally {
      setJobsLoading(false)
    }
  }

  useEffect(() => {
    if (!loading && !user) {
      router.push('/signin')
    }
  }, [user, loading, router])

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-pulse text-gray-500">Loading...</div>
      </div>
    )
  }

  if (!user) {
    return null
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'complete': return 'bg-green-100 text-green-700 border border-green-200'
      case 'failed': return 'bg-red-100 text-red-700 border border-red-200'
      case 'transcribing': return 'bg-blue-100 text-blue-700 border border-blue-200'
      case 'extracting': return 'bg-purple-100 text-purple-700 border border-purple-200'
      case 'researching': return 'bg-yellow-100 text-yellow-700 border border-yellow-200'
      case 'pending': return 'bg-gray-100 text-gray-700 border border-gray-200'
      default: return 'bg-gray-100 text-gray-700 border border-gray-200'
    }
  }

  const getStatusLabel = (status: string) => {
    switch (status) {
      case 'complete': return 'Complete'
      case 'failed': return 'Failed'
      case 'transcribing': return 'Transcribing'
      case 'extracting': return 'Extracting'
      case 'researching': return 'Researching'
      case 'pending': return 'Pending'
      default: return status.charAt(0).toUpperCase() + status.slice(1)
    }
  }

  const formatDate = (dateString: string) => {
    const date = new Date(dateString)
    const now = new Date()
    const diffMs = now.getTime() - date.getTime()
    const diffMins = Math.floor(diffMs / 60000)
    const diffHours = Math.floor(diffMs / 3600000)
    const diffDays = Math.floor(diffMs / 86400000)

    if (diffMins < 1) return 'Just now'
    if (diffMins < 60) return `${diffMins}m ago`
    if (diffHours < 24) return `${diffHours}h ago`
    return `${diffDays}d ago`
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-6xl mx-auto px-4 py-4 flex items-center justify-between">
          <h1 className="text-xl font-bold text-gray-900">Affiliate Auto-Pilot</h1>

          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-800 font-medium">{user.email}</span>
            <button
              onClick={signOut}
              className="px-3 py-1.5 text-sm font-semibold text-gray-800 hover:text-black border border-gray-300 rounded-lg hover:bg-gray-100 hover:border-gray-400 transition shadow-sm"
            >
              Sign Out
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-6xl mx-auto px-4 py-8">
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-gray-900">Dashboard</h2>
          <p className="text-gray-600">Analyze your videos to find affiliate opportunities</p>
        </div>

        {/* Video Input Section */}
        <div className="mb-12">
          <VideoInput />
        </div>

        {/* Recent Jobs Section */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-xl font-semibold text-gray-900">Recent Analysis Jobs</h3>
            {!jobsLoading && jobs.length > 0 && (
              <button
                onClick={fetchJobs}
                className="text-sm text-primary-600 hover:text-primary-700 font-medium"
              >
                Refresh
              </button>
            )}
          </div>

          {jobsLoading ? (
            <div className="text-center py-12">
              <div className="animate-pulse text-gray-500">Loading jobs...</div>
            </div>
          ) : jobs.length === 0 ? (
            <div className="bg-white rounded-xl border border-gray-200 p-12 text-center">
              <svg className="w-16 h-16 text-gray-300 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 012-2V5a2 2 0 012-2h6a2 2 0 012 2v2a2 2 0 01-2 2h-3a2 2 0 01-2-2v-6a2 2 0 012 2h3a2 2 0 012 2v6a2 2 0 01-2 2zm-7 9a2 2 0 11-4 0 2 2 0 014 0z" />
              </svg>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No jobs yet</h3>
              <p className="text-gray-500">Create your first analysis job above to get started</p>
            </div>
          ) : (
            <div className="space-y-4">
              {jobs.map((job) => (
                <div
                  key={job.job_id}
                  className="bg-white rounded-xl border border-gray-200 p-5 hover:shadow-md transition cursor-pointer"
                  onClick={() => router.push(`/dashboard/${job.job_id}`)}
                >
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-3 mb-2">
                        <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${getStatusColor(job.status)}`}>
                          {getStatusLabel(job.status)}
                        </span>
                        <span className="text-sm text-gray-500">
                          {formatDate(job.created_at)}
                        </span>
                      </div>
                      <div className="text-sm text-gray-700 mb-1">
                        {job.input_type === 'youtube_url' ? 'YouTube' : 'Video Upload'}
                      </div>
                      <div className="text-sm text-gray-500 truncate max-w-md">
                        {job.input_type === 'youtube_url'
                          ? job.input_value
                          : `Uploaded video`}
                      </div>
                      {job.extracted_entities?.specific_products && job.extracted_entities.specific_products.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-2">
                          {job.extracted_entities.specific_products.slice(0, 3).map((product: string, idx: number) => (
                            <span
                              key={idx}
                              className="px-2 py-1 bg-blue-50 text-blue-700 text-xs rounded-full"
                            >
                              {product}
                            </span>
                          ))}
                          {job.extracted_entities.specific_products.length > 3 && (
                            <span className="px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full">
                              +{job.extracted_entities.specific_products.length - 3} more
                            </span>
                          )}
                        </div>
                      )}
                    </div>
                    {job.status === 'complete' && (
                      <svg className="w-5 h-5 text-green-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                      </svg>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  )
}
