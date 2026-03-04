'use client'

import { useState } from 'react'
import { useRouter } from 'next/navigation'
import { signin, signup } from '@/lib/api'
import toast from 'react-hot-toast'

const REGIONS = [
  { code: 'in', name: 'India', flag: '🇮🇳' },
  { code: 'us', name: 'United States', flag: '🇺🇸' },
  { code: 'uk', name: 'United Kingdom', flag: '🇬🇧' },
  { code: 'ca', name: 'Canada', flag: '🇨🇦' },
  { code: 'de', name: 'Germany', flag: '🇩🇪' },
  { code: 'au', name: 'Australia', flag: '🇦🇺' },
  { code: 'jp', name: 'Japan', flag: '🇯🇵' },
]

interface AuthFormProps {
  mode: 'signin' | 'signup'
}

export default function AuthForm({ mode }: AuthFormProps) {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [region, setRegion] = useState('in')  // Default to India
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const isSignup = mode === 'signup'
  const isPasswordValid = password.length >= 8
  const passwordStrength = password.length >= 12 ? 'strong' : password.length >= 8 ? 'medium' : 'weak'

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!isPasswordValid) {
      setError('Password must be at least 8 characters')
      return
    }

    setLoading(true)

    try {
      if (isSignup) {
        await signup(email, password, region)
        toast.success('Account created! Redirecting to sign in...')
        setTimeout(() => router.push('/signin'), 2000)
      } else {
        const result = await signin(email, password)
        toast.success('Signed in successfully')

        // Set session using Supabase
        const { createClient } = await import('@/lib/supabase')
        const supabase = createClient()
        await supabase.auth.setSession({
          access_token: result.access_token,
          refresh_token: result.refresh_token,
        })

        router.push('/dashboard')
      }
    } catch (err: any) {
      setError(err.message || (isSignup ? 'Failed to create account' : 'Invalid email or password'))
      toast.error(error || (isSignup ? 'Signup failed' : 'Signin failed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-6">
      {error && (
        <div className="bg-red-50 border border-red-200 text-red-600 px-4 py-3 rounded-lg text-sm">
          {error}
        </div>
      )}

      <div>
        <label htmlFor="email" className="block text-sm font-medium text-gray-700 mb-2">
          Email
        </label>
        <input
          id="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition"
          placeholder="you@example.com"
          disabled={loading}
        />
      </div>

      <div>
        <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-2">
          Password
        </label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          minLength={8}
          className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition"
          placeholder="••••••••"
          disabled={loading}
        />

        {password && (
          <div className="mt-2 flex items-center gap-2">
            <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
              <div
                className={`h-full transition-all ${
                  passwordStrength === 'strong'
                    ? 'bg-green-500 w-full'
                    : passwordStrength === 'medium'
                      ? 'bg-yellow-500 w-2/3'
                      : 'bg-red-500 w-1/3'
                }`}
              />
            </div>
            <span className="text-xs text-gray-500 capitalize">{passwordStrength}</span>
          </div>
        )}

        <p className="mt-1 text-xs text-gray-500">
          Minimum 8 characters
        </p>
      </div>

      {isSignup && (
        <div>
          <label htmlFor="region" className="block text-sm font-medium text-gray-700 mb-2">
            Your Region
          </label>
          <select
            id="region"
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            disabled={loading}
            className="w-full px-4 py-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-primary-500 outline-none transition bg-white disabled:bg-gray-100 disabled:cursor-not-allowed"
          >
            {REGIONS.map((r) => (
              <option key={r.code} value={r.code}>
                {r.flag} {r.name}
              </option>
            ))}
          </select>
          <p className="mt-1 text-xs text-gray-500">
            Select your region for local Amazon products
          </p>
        </div>
      )}

      <button
        type="submit"
        disabled={loading || !email || !isPasswordValid}
        className="w-full bg-primary-600 hover:bg-primary-700 disabled:bg-gray-300 disabled:cursor-not-allowed text-white font-medium py-3 px-4 rounded-lg transition flex items-center justify-center gap-2"
      >
        {loading ? (
          <>
            <svg className="animate-spin h-5 w-5" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" fill="none" />
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
            </svg>
            {isSignup ? 'Creating Account...' : 'Signing In...'}
          </>
        ) : (
          isSignup ? 'Create Account' : 'Sign In'
        )}
      </button>
    </form>
  )
}
