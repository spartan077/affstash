'use client'

import { useState } from 'react'

export default function AmazonGuide() {
  const [isOpen, setIsOpen] = useState(true)

  return (
    <div className="bg-white border border-gray-200 rounded-xl overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-6 py-4 flex items-center justify-between bg-orange-50 hover:bg-orange-100 transition"
      >
        <div className="flex items-center gap-3">
          <svg className="w-6 h-6 text-orange-600" viewBox="0 0 24 24" fill="currentColor">
            <path d="M13.962 17.732a.75.75 0 01-.1-1.062l4.243-4.243a.75.75 0 011.062.1l.162.162a.75.75 0 01-.1 1.062l-4.243 4.243a.75.75 0 01-1.062-.1l-.162-.162zM7.5 12.75a.75.75 0 01-.75-.75V9a.75.75 0 011.5 0v3a.75.75 0 01-.75.75z" />
            <path d="M12 2C6.477 2 2 6.477 2 12s4.477 10 10 10 10-4.477 10-10S17.523 2 12 2zm0 18c-4.411 0-8-3.589-8-8s3.589-8 8-8 8 3.589 8 8-3.589 8-8 8z" opacity="0.4" />
          </svg>
          <h3 className="font-semibold text-gray-900">Amazon Associates Quick Start Guide</h3>
        </div>

        <svg
          className={`w-5 h-5 text-gray-600 transition-transform ${isOpen ? 'rotate-180' : ''}`}
          fill="none"
          stroke="currentColor"
          viewBox="0 0 24 24"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {isOpen && (
        <div className="px-6 py-4 space-y-4">
          {/* Step 1 */}
          <div>
            <h4 className="font-medium text-gray-900 mb-2">1. Sign Up for Amazon Associates</h4>
            <p className="text-sm text-gray-600 mb-2">
              Visit <a href="https://affiliate-program.amazon.com" target="_blank" rel="noopener noreferrer" className="text-primary-600 hover:underline">affiliate-program.amazon.com</a> to create your account.
            </p>
            <ul className="text-sm text-gray-600 space-y-1 ml-4 list-disc">
              <li>You'll need: website URL, tax info, payment details</li>
              <li>Approval typically takes 1-3 days</li>
              <li>Use your YouTube channel or a simple blog as your "website"</li>
            </ul>
          </div>

          {/* Step 2 */}
          <div>
            <h4 className="font-medium text-gray-900 mb-2">2. Generate Affiliate Links with SiteStripe</h4>
            <p className="text-sm text-gray-600 mb-2">
              Once approved, use SiteStripe (the black bar at the top of Amazon pages) to create tagged links:
            </p>
            <ol className="text-sm text-gray-600 space-y-1 ml-4 list-decimal">
              <li>Go to any Amazon product page</li>
              <li>Click "Text" in SiteStripe toolbar</li>
              <li>Copy the generated short link (includes your tracking ID)</li>
            </ol>
          </div>

          {/* Important Rules */}
          <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
            <h4 className="font-medium text-yellow-800 mb-2">⚠️ Important Rules</h4>
            <ul className="text-sm text-yellow-700 space-y-1">
              <li>• <strong>Always disclose</strong> your affiliate relationship (e.g., "As an Amazon Associate I earn from qualifying purchases")</li>
              <li>• Don't use link shorteners other than Amazon's built-in one</li>
              <li>• Don't store your links on PDFs, eBooks, or offline materials</li>
              <li>• Commissions vary by category (typically 1-10%)</li>
              <li>• Cookie duration is 24 hours</li>
            </ul>
          </div>

          {/* Tips */}
          <div className="bg-green-50 border border-green-200 rounded-lg p-4">
            <h4 className="font-medium text-green-800 mb-2">💡 Pro Tips</h4>
            <ul className="text-sm text-green-700 space-y-1">
              <li>• Include Amazon affiliate links in your video descriptions</li>
              <li>• Pin products in YouTube's "Video Shopping" section</li>
              <li>• Combine direct brand programs (higher commissions) with Amazon (trust & convenience)</li>
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}
