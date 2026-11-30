import type { Metadata } from 'next';
export const metadata: Metadata = { referrer: 'no-referrer', robots: { index: false, follow: false } };
export default function AuthLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-blue-50 via-white to-cyan-50 p-4">
      <div className="w-full">{children}</div>
    </div>
  );
}
