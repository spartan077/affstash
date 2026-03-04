'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { createJob, uploadVideo } from '@/lib/api'
import toast from 'react-hot-toast'

type InputMode = 'youtube' | 'upload'

const REGIONS = [
  { code: 'us', name: 'United States', flag: '🇺🇸', domain: 'amazon.com' },
  { code: 'uk', name: 'United Kingdom', flag: '🇬🇧', domain: 'amazon.co.uk' },
  { code: 'in', name: 'India', flag: '🇮🇳', domain: 'amazon.in' },
  { code: 'ca', name: 'Canada', flag: '🇨🇦', domain: 'amazon.ca' },
  { code: 'de', name: 'Germany', flag: '🇩🇪', domain: 'amazon.de' },
  { code: 'au', name: 'Australia', flag: '🇦🇺', domain: 'amazon.com.au' },
  { code: 'jp', name: 'Japan', flag: '🇯🇵', domain: 'amazon.co.jp' },
]

export default function VideoInput() {
  const router = useRouter()
  const [mode, setMode] = useState<InputMode>('youtube')
  const [youtubeUrl, setYoutubeUrl] = useState('')
  const [selectedRegion, setSelectedRegion] = useState('us')
  const [uploading, setUploading] = useState(false)
  const [uploadProgress, setUploadProgress] = useState(0)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (mode === 'youtube') {
      // Validate YouTube URL
      if (!youtubeUrl || !isValidYouTubeUrl(youtubeUrl)) {
        toast.error('Please enter a valid YouTube URL')
        return
      }

      try {
        setUploading(true)
        const { job_id } = await createJob(youtubeUrl, undefined, selectedRegion)
        toast.success('Job created successfully')
        router.push(`/dashboard/${job_id}`)
      } catch (error: any) {
        toast.error(error.message || 'Failed to create job')
      } finally {
        setUploading(false)
      }
    }
  }

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    // Validate file type
    const validTypes = ['video/mp4', 'video/quicktime', 'video/webm', 'video/x-msvideo', 'video/x-matroska']
    if (!validTypes.includes(file.type) && !file.name.match(/\.(mp4|mov|webm|avi|mkv)$/i)) {
      toast.error('Invalid file type. Please upload MP4, MOV, WEBM, AVI, or MKV.')
      return
    }

    // Validate file size (500MB)
    const maxSize = 500 * 1024 * 1024
    if (file.size > maxSize) {
      toast.error('File too large. Maximum size is 500MB.')
      return
    }

    try {
      setUploading(true)
      setUploadProgress(0)

      // Simulate upload progress
      const progressInterval = setInterval(() => {
        setUploadProgress((prev) => Math.min(prev + 10, 90))
      }, 200)

      const { upload_id } = await uploadVideo(file)

      clearInterval(progressInterval)
      setUploadProgress(100)

      // Create job with upload ID and region
      const { job_id } = await createJob(undefined, upload_id, selectedRegion)

      toast.success('File uploaded successfully')
      router.push(`/dashboard/${job_id}`)
    } catch (error: any) {
      toast.error(error.message || 'Failed to upload file')
    } finally {
      setUploading(false)
      setUploadProgress(0)
    }
  }

  const isValidYouTubeUrl = (url: string): boolean => {
    return /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/.test(url)
  }

  return (
    <div className="bg-white rounded-xl shadow-lg p-8">
      <h2 className="text-2xl font-semibold text-gray-900 mb-6">Analyze Video</h2>

      {/* Mode Toggle */}
      <div className="flex gap-2 mb-6 bg-gray-100 p-1 rounded-lg">
        <button
          onClick={() => setMode('youtube')}
          className={`flex-1 py-2 px-4 rounded-lg font-medium transition ${
            mode === 'youtube'
              ? 'bg-white text-primary-600 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          }`}
        >
          YouTube Link
        </button>
        <button
          onClick={() => setMode('upload')}
          className={`flex-1 py-2 px-4 rounded-lg font-medium transition ${
            mode === 'upload'
              ? 'bg-white text-primary-600 shadow-sm'
              : 'text-gray-600 hover:text-gray-900'
          }`}
        >
          Upload Video
        </button>
      </div>

      {/* Region Selector */}
      <div className="mb-6">
        <label htmlFor="region-select" className="block text-sm font-medium text-gray-700 mb-2">
          Amazon Region
        </label>
        <select
          id="region-select"
          value={selectedRegion}
          onChange={(e) => setSelectedRegion(e.target.value)}
          disabled={uploading}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition bg-white disabled:bg-gray-100 disabled:cursor-not-allowed"
        >
          {REGIONS.map((region) => (
            <option key={region.code} value={region.code}>
              {region.flag} {region.name} ({region.domain})
            </option>
          ))}
        </select>
        <p className="mt-2 text-sm text-gray-500">
          Select your region for local Amazon products and pricing
        </p>
      </div>

      {mode === 'youtube' ? (
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="youtube-url" className="block text-sm font-medium text-gray-700 mb-2">
              YouTube URL
            </label>
            <input
              id="youtube-url"
              type="url"
              value={youtubeUrl}
              onChange={(e) => setYoutubeUrl(e.target.value)}
              placeholder="https://www.youtube.com/watch?v=..."
              className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition"
              disabled={uploading}
            />
            <p className="mt-2 text-sm text-gray-500">
              Paste a YouTube video link to analyze
            </p>
          </div>

          <button
            type="submit"
            disabled={uploading || !youtubeUrl}
            className="w-full bg-primary-600 hover:bg-primary-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-medium py-3 px-4 rounded-lg transition flex items-center justify-center gap-2"
          >
            {uploading ? (
              <>
                <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
                Analyzing...
              </>
            ) : (
              <>
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
                Analyze Video
              </>
            )}
          </button>
        </form>
      ) : (
        <div className="space-y-4">
          <label
            htmlFor="file-upload"
            className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition ${
              uploading
                ? 'border-gray-200 bg-gray-50 cursor-not-allowed'
                : 'border-gray-300 hover:border-primary-500 hover:bg-primary-50'
            }`}
          >
            <input
              id="file-upload"
              type="file"
              accept="video/mp4,video/quicktime,video/webm,video/x-msvideo,video/x-matroska,.mp4,.mov,.webm,.avi,.mkv"
              onChange={handleFileUpload}
              disabled={uploading}
              className="hidden"
            />

            <div className="space-y-2">
              <svg className="mx-auto h-12 w-12 text-gray-400" stroke="currentColor" fill="none" viewBox="0 0 48 48">
                <path d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
              </svg>
              <div className="text-sm text-gray-600">
                <span className="font-medium text-primary-600">Click to upload</span> or drag and drop
              </div>
              <p className="text-xs text-gray-500">MP4, MOV, WEBM, AVI, MKV (max 500MB)</p>
            </div>

            {uploading && (
              <div className="mt-4">
                <div className="w-full bg-gray-200 rounded-full h-2 overflow-hidden">
                  <div
                    className="bg-primary-600 h-full transition-all duration-300"
                    style={{ width: `${uploadProgress}%` }}
                  />
                </div>
                <p className="text-sm text-gray-600 mt-2">Uploading... {uploadProgress}%</p>
              </div>
            )}
          </label>
        </div>
      )}
    </div>
  )
}
