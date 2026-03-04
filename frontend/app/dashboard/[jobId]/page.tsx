'use client'

import { useSession, signOut } from '@/lib/auth'
import { useRouter, useParams } from 'next/navigation'
import { useEffect, useState } from 'react'
import JobStatus from '@/components/JobStatus'
import AffiliateCard from '@/components/AffiliateCard'
import AmazonGuide from '@/components/AmazonGuide'

interface BrandResult {
  brand: string
  amazon_listings: string[]
  affiliate_status: 'has_direct_program' | 'uses_network' | 'no_program_found'
  affiliate_url?: string
  network_name?: string
}

interface AffiliateReport {
  brands: BrandResult[]
  amazon_guide_shown: boolean
}

interface JobData {
  job_id: string
  status: string
  created_at: string
  input_type: string
  input_value: string
  transcript?: string
  stt_source?: string
  extracted_entities?: any
  affiliate_report?: AffiliateReport
  error_message?: string
}

export default function JobDetailsPage() {
  const { user, loading } = useSession()
  const router = useRouter()
  const params = useParams()
  const jobId = params.jobId as string

  const [jobData, setJobData] = useState<JobData | null>(null)

  useEffect(() => {
    if (!loading && !user) {
      router.push('/signin')
    }
  }, [user, loading, router])

  const handleJobComplete = (data: any) => {
    setJobData(data)
  }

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

  const hasResults = jobData?.status === 'complete' && jobData.affiliate_report

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white border-b border-gray-200">
        <div className="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
          <button
            onClick={() => router.push('/dashboard')}
            className="flex items-center gap-2 text-gray-600 hover:text-gray-900 transition"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
            </svg>
            Back to Dashboard
          </button>

          <div className="flex items-center gap-4">
            <span className="text-sm text-gray-600">{user.email}</span>
            <button
              onClick={signOut}
              className="px-3 py-1.5 text-sm font-medium text-gray-700 hover:text-gray-900 border border-gray-300 rounded-lg hover:bg-gray-50 transition"
            >
              Sign Out
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-8">
        <JobStatus jobId={jobId} onComplete={handleJobComplete} />

        {hasResults && (
          <div className="mt-8 space-y-8">
            {/* Results Section */}
            <div>
              <h2 className="text-2xl font-bold text-gray-900 mb-4">Affiliate Opportunities</h2>

              {jobData.affiliate_report!.brands.length > 0 ? (
                <div className="grid md:grid-cols-2 gap-4">
                  {jobData.affiliate_report!.brands.map((brand, index) => (
                    <AffiliateCard key={index} brand={brand} />
                  ))}
                </div>
              ) : (
                <div className="bg-white border border-gray-200 rounded-xl p-8 text-center">
                  <svg className="w-12 h-12 text-gray-400 mx-auto mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  <h3 className="text-lg font-medium text-gray-900 mb-2">No Products Found</h3>
                  <p className="text-gray-600">We couldn't identify any products or brands in this video.</p>
                </div>
              )}
            </div>

            {/* Transcript Section */}
            {jobData.transcript && (
              <details className="bg-white border border-gray-200 rounded-xl group">
                <summary className="px-6 py-4 cursor-pointer hover:bg-gray-50 transition flex items-center justify-between">
                  <h3 className="font-semibold text-gray-900">Video Transcript</h3>
                  <svg className="w-5 h-5 text-gray-600 group-open:rotate-180 transition-transform" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                </summary>
                <div className="px-6 pb-4">
                  <p className="text-sm text-gray-700 whitespace-pre-wrap max-h-64 overflow-y-auto">
                    {jobData.transcript}
                  </p>
                </div>
              </details>
            )}

            {/* Amazon Guide */}
            <AmazonGuide />
          </div>
        )}
      </main>
    </div>
  )
}
