import { redirect } from 'next/navigation'

// This is a Server Component — immediately redirect to /signin.
// The middleware will handle auth: if the user is logged in and visits /signin,
// it redirects them to /dashboard automatically.
export default function Home() {
  redirect('/signin')
}

