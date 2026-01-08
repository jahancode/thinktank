# Frontend Setup Guide

## Current Status

✅ **Phase 1 - Foundation** (Complete)
- Next.js 14 project initialized
- All configuration files created
- Directory structure established
- Dependencies defined in package.json

✅ **Phase 2 - Core Utilities** (Complete)
- RTL utility functions
- Date formatting (Jalali/Gregorian)
- Persian number formatting
- API client with authentication interceptors
- Auth API module
- Auth Zustand store

## Next Steps to Complete the Frontend

### 1. Download Required Fonts

Download Vazir font from https://rastikerdar.github.io/vazir-font/ and place in `public/fonts/`:
- `Vazir-Regular.woff2`
- `Vazir-Medium.woff2`
- `Vazir-Bold.woff2`

### 2. Install Dependencies

```bash
cd frontend
npm install
```

### 3. Phase 3 - Authentication UI (Next Priority)

Create the following files:

#### `src/lib/hooks/useAuth.ts`
Custom hook for authentication with login, register, logout methods.

#### `src/components/ui/` (shadcn/ui components)
Initialize shadcn/ui and install base components:
```bash
npx shadcn-ui@latest init
npx shadcn-ui@latest add button input label card dialog toast
```

#### `src/components/auth/LoginForm.tsx`
Login form component with email/password validation.

#### `src/components/auth/RegisterForm.tsx`
Registration form component.

#### `src/app/(auth)/layout.tsx`
Auth pages layout (centered, no header).

#### `src/app/(auth)/login/page.tsx`
Login page.

#### `src/app/(auth)/register/page.tsx`
Registration page.

#### `src/middleware.ts`
Route protection middleware.

### 4. Phase 4 - Layout Components

- `src/app/(dashboard)/layout.tsx` - Dashboard shell
- `src/components/layout/Header.tsx` - Top navigation
- `src/components/layout/Sidebar.tsx` - Filters sidebar
- `src/components/layout/UserMenu.tsx` - User dropdown
- `src/components/layout/LanguageToggle.tsx` - EN/FA toggle

### 5. Phase 5 - Reports System

- `src/lib/api/reports.ts` - Reports API module
- `src/lib/hooks/useReports.ts` - Reports query hooks
- `src/components/reports/ReportCard.tsx` - Report card UI
- `src/components/reports/ReportDetail.tsx` - Full report viewer
- `src/app/(dashboard)/reports/page.tsx` - Reports list
- `src/app/(dashboard)/reports/[id]/page.tsx` - Report detail

### 6. Testing the Setup

Once fonts and dependencies are installed:

```bash
npm run dev
```

Visit http://localhost:3000 - you should see the landing page.

### 7. Environment Setup

Ensure your `.env.local` points to the running backend:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## File Structure Created

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx          ✅ Root layout
│   │   ├── page.tsx            ✅ Landing page
│   │   ├── globals.css         ✅ Global styles
│   │   └── providers.tsx       ✅ React Query provider
│   ├── lib/
│   │   ├── api/
│   │   │   ├── client.ts       ✅ Axios client
│   │   │   └── auth.ts         ✅ Auth API
│   │   ├── stores/
│   │   │   └── authStore.ts    ✅ Auth store
│   │   ├── utils/
│   │   │   ├── cn.ts           ✅ Class merger
│   │   │   ├── rtl.ts          ✅ RTL helpers
│   │   │   ├── date.ts         ✅ Date formatting
│   │   │   └── numbers.ts      ✅ Number formatting
│   │   └── constants/
│   │       └── routes.ts       ✅ Route constants
│   └── types/
│       └── api.ts              ✅ API types
├── public/
│   └── fonts/                  ⚠️  Need to download Vazir fonts
├── package.json                ✅
├── tsconfig.json               ✅
├── next.config.js              ✅
├── tailwind.config.ts          ✅
├── .env.local                  ✅
└── README.md                   ✅
```

## Design System

### Colors
- **Primary:** #0ea5e9 (Sky Blue)
- Modern and professional theme
- Full dark mode support

### Typography
- **Persian:** Vazir font family
- **English:** Inter font
- Full RTL support with proper text alignment

### Components
- shadcn/ui base components
- Custom RTL-aware wrappers
- Responsive mobile-first design

## Reference Documentation

- **Implementation Plan:** `../.claude/plans/modular-floating-seal.md`
- **Full component examples:** See plan file for detailed code samples
- **API Integration:** Backend running at http://localhost:8000/api/v1

## Common Issues

1. **Fonts not loading:** Ensure Vazir fonts are in `public/fonts/`
2. **API connection:** Check backend is running on port 8000
3. **TypeScript errors:** Run `npm run type-check` to identify issues
4. **RTL not working:** Check `dir="rtl"` is set in root layout

## Development Workflow

1. Start backend: `cd ../backend && docker-compose up`
2. Start frontend: `npm run dev`
3. Access at: http://localhost:3000
4. Backend API: http://localhost:8000/api/docs

---

**Created:** Phase 1 & 2 foundation complete
**Next:** Download fonts → Install dependencies → Build authentication UI
