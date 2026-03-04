'use client'

interface BrandResult {
  brand: string
  amazon_listings: string[]
  affiliate_status: 'has_direct_program' | 'uses_network' | 'no_program_found'
  affiliate_url?: string
  network_name?: string
}

interface AffiliateCardProps {
  brand: BrandResult
}

export default function AffiliateCard({ brand }: AffiliateCardProps) {
  const getStatusBadge = () => {
    switch (brand.affiliate_status) {
      case 'has_direct_program':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 bg-green-100 text-green-700 text-xs rounded-full">
            <span className="w-2 h-2 bg-green-500 rounded-full" />
            Direct Program
          </span>
        )
      case 'uses_network':
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 bg-yellow-100 text-yellow-700 text-xs rounded-full">
            <span className="w-2 h-2 bg-yellow-500 rounded-full" />
            Affiliate Network
            {brand.network_name && ` (${brand.network_name})`}
          </span>
        )
      default:
        return (
          <span className="inline-flex items-center gap-1 px-2 py-1 bg-gray-100 text-gray-600 text-xs rounded-full">
            <span className="w-2 h-2 bg-gray-400 rounded-full" />
            No Program Found
          </span>
        )
    }
  }

  return (
    <div className="bg-white border border-gray-200 rounded-xl p-6 hover:shadow-md transition">
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="text-lg font-semibold text-gray-900">{brand.brand}</h3>
          {getStatusBadge()}
        </div>

        {brand.affiliate_url && (
          <a
            href={brand.affiliate_url}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1 px-3 py-1.5 bg-primary-600 hover:bg-primary-700 text-white text-sm font-medium rounded-lg transition"
          >
            Apply Now
            <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
            </svg>
          </a>
        )}
      </div>

      {/* Amazon Listings */}
      {brand.amazon_listings && brand.amazon_listings.length > 0 && (
        <div className="space-y-2">
          <p className="text-sm font-medium text-gray-700">Amazon Listings:</p>
          <div className="space-y-1">
            {brand.amazon_listings.map((url, index) => (
              <div key={index} className="flex items-center gap-2 text-sm">
                <svg className="w-4 h-4 text-orange-500 flex-shrink-0" viewBox="0 0 24 24" fill="currentColor">
                  <path d="M13.962 17.732a.75.75 0 01-.1-1.062l4.243-4.243a.75.75 0 011.062.1l.162.162a.75.75 0 01-.1 1.062l-4.243 4.243a.75.75 0 01-1.062-.1l-.162-.162zM7.5 12.75a.75.75 0 01-.75-.75V9a.75.75 0 011.5 0v3a.75.75 0 01-.75.75z" />
                  <path d="M12 2C6.477 2 2 6.477 2 12s4.477 10 10 10 10-4.477 10-10S17.523 2 12 2zm0 18c-4.411 0-8-3.589-8-8s3.589-8 8-8 8 3.589 8 8-3.589 8-8 8z" opacity="0.4" />
                </svg>
                <a
                  href={url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary-600 hover:text-primary-700 hover:underline truncate"
                >
                  {url}
                </a>
              </div>
            ))}
          </div>
          <p className="text-xs text-gray-500 mt-2">
            ↑ Generate your tagged affiliate link in Amazon Associates dashboard
          </p>
        </div>
      )}

      {brand.affiliate_status === 'no_program_found' && brand.amazon_listings.length === 0 && (
        <p className="text-sm text-gray-500">No direct affiliate program or Amazon listings found.</p>
      )}
    </div>
  )
}
