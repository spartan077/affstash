'use client'

import { useEffect, useState } from 'react'
import { getJob } from '@/lib/api'

type JobStatusType = 'pending' | 'transcribing' | 'extracting' | 'researching' | 'complete' | 'failed'

interface JobData {
  status: JobStatusType
  stt_source?: string
  transcript?: string
  extracted_entities?: any
  affiliate_report?: any
  error_message?: string
}

interface JobStatusProps {
  jobId: string
  onComplete?: (data: JobData) => void
}

const statusLabels: Record<JobStatusType, string> = {
  pending: 'Initializing...',
  transcribing: 'Transcribing audio...',
  extracting: 'Extracting products and brands...',
  researching: 'Researching affiliate opportunities...',
  complete: 'Complete!',
  failed: 'Failed',
}

const sttSourceLabels: Record<string, string> = {
  subtitles: 'Subtitles',
  whisper_local: 'Local Whisper',
  whisper_groq: 'Groq Whisper',
}

export default function JobStatus({ jobId, onComplete }: JobStatusProps) {
  const [jobData, setJobData] = useState<JobData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let mounted = true

    const pollJob = async () => {
      try {
        const data = await getJob(jobId)

        if (!mounted) return

        setJobData(data)

        if (data.status === 'complete') {
          onComplete?.(data)
          return // Stop polling
        }

        if (data.status === 'failed') {
          setError(data.error_message || 'Processing failed')
          return // Stop polling
        }

        // Continue polling
        setTimeout(pollJob, 3000)
      } catch (err: any) {
        if (mounted) {
          setError(err.message || 'Failed to fetch job status')
        }
      }
    }

    pollJob()

    return () => {
      mounted = false
    }
  }, [jobId, onComplete])

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-xl p-6">
        <div className="flex items-center gap-3">
          <svg className="w-6 h-6 text-red-600" fill="currentColor" viewBox="0 0 20 20">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
          </svg>
          <div>
            <h3 className="font-semibold text-red-800">Processing Failed</h3>
            <p className="text-red-600 text-sm">{error}</p>
          </div>
        </div>
      </div>
    )
  }

  if (!jobData) {
    return (
      <div className="bg-gray-50 border border-gray-200 rounded-xl p-6">
        <div className="animate-pulse text-gray-500">Loading job status...</div>
      </div>
    )
  }

  const currentStatus = jobData.status
  const isComplete = currentStatus === 'complete'

  return (
    <div className={`border rounded-xl p-6 transition ${
      isComplete
        ? 'bg-green-50 border-green-200'
        : 'bg-white border-gray-200'
    }`}>
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-gray-900">
          {isComplete ? 'Analysis Complete!' : 'Processing Video'}
        </h3>

        {jobData.stt_source && (
          <span className="text-xs px-2 py-1 bg-blue-100 text-blue-700 rounded-full">
            {sttSourceLabels[jobData.stt_source] || jobData.stt_source}
          </span>
        )}
      </div>

      {/* Progress Steps */}
      <div className="space-y-3">
        <Step label="Transcribing" active={currentStatus === 'transcribing'} complete={['extracting', 'researching', 'complete'].includes(currentStatus)} />
        <Step label="Extracting Entities" active={currentStatus === 'extracting'} complete={['researching', 'complete'].includes(currentStatus)} />
        <Step label="Researching Opportunities" active={currentStatus === 'researching'} complete={currentStatus === 'complete'} />
      </div>

      {isComplete && (
        <div className="mt-4 pt-4 border-t border-green-200">
          <p className="text-green-700 text-sm">✓ All done! Your results are ready below.</p>
        </div>
      )}
    </div>
  )
}

interface StepProps {
  label: string
  active: boolean
  complete: boolean
}

function Step({ label, active, complete }: StepProps) {
  return (
    <div className={`flex items-center gap-3 text-sm ${
      complete ? 'text-green-600' : active ? 'text-primary-600 font-medium' : 'text-gray-400'
    }`}>
      {complete ? (
        <svg className="w-5 h-5 text-green-500" fill="currentColor" viewBox="0 0 20 20">
          <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
        </svg>
      ) : active ? (
        <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
        </svg>
      ) : (
        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <circle cx="12" cy="12" r="10" strokeWidth="2" />
        </svg>
      )}
      <span>{label}</span>
    </div>
  )
}
