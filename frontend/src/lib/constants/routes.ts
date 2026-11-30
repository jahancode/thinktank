export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  FORGOT_PASSWORD: '/forgot-password',

  // Dashboard
  DASHBOARD: '/dashboard',
  REPORTS: '/dashboard/reports',
  REPORT_DETAIL: (id: string) => `/dashboard/reports/${id}`,
  SEARCH: '/dashboard/reports?search=true',
  SOURCES: '/dashboard/sources',
  SOURCE_DETAIL: (slug: string) => `/dashboard/sources/${slug}`,
  SAVED: '/dashboard/saved',
  ALERTS: '/dashboard/alerts',

  // Settings
  SETTINGS: '/dashboard/settings',
  SETTINGS_INTERESTS: '/dashboard/settings/interests',
  SETTINGS_SUBSCRIPTION: '/dashboard/settings/subscription',
  SETTINGS_PREFERENCES: '/dashboard/settings/preferences',

  // Admin
  ADMIN: '/admin',
} as const;
