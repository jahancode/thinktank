export const ROUTES = {
  HOME: '/',
  LOGIN: '/login',
  REGISTER: '/register',
  FORGOT_PASSWORD: '/forgot-password',

  // Dashboard
  DASHBOARD: '/dashboard',
  REPORTS: '/reports',
  REPORT_DETAIL: (id: string) => `/reports/${id}`,
  SEARCH: '/search',
  SOURCES: '/sources',
  SOURCE_DETAIL: (slug: string) => `/sources/${slug}`,
  SAVED: '/saved',
  ALERTS: '/alerts',

  // Settings
  SETTINGS: '/settings',
  SETTINGS_INTERESTS: '/settings/interests',
  SETTINGS_SUBSCRIPTION: '/settings/subscription',
  SETTINGS_PREFERENCES: '/settings/preferences',

  // Admin
  ADMIN: '/admin',
} as const;
