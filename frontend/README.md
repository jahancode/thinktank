# Think Tank Intelligence Platform - Frontend

Persian Next.js 15.5.29 frontend with RTL support and bilingual research content. See [RELEASE-IMPLEMENTATION.md](../RELEASE-IMPLEMENTATION.md) for current validation and remaining release configuration.

## Tech Stack

- **Framework:** Next.js 15 (App Router), Node 24
- **Language:** TypeScript
- **Styling:** Tailwind CSS with RTL plugin
- **UI Components:** shadcn/ui + Radix UI
- **State Management:** Zustand (client) + TanStack Query (server)
- **Forms:** React Hook Form + Zod
- **HTTP Client:** Axios
- **Icons:** Lucide React
- **Date Handling:** date-fns + date-fns-jalali

## Getting Started

### Prerequisites

- Node.js 20+
- npm or pnpm

### Installation

1. Install dependencies:

```bash
npm install
# or
pnpm install
```

2. **Download Vazir Fonts:**

Download the Vazir font family from https://rastikerdar.github.io/vazir-font/ and place the following files in `public/fonts/`:

- `Vazir-Regular.woff2`
- `Vazir-Medium.woff2`
- `Vazir-Bold.woff2`

3. Copy environment variables:

```bash
cp .env.example .env.local
```

4. Update `.env.local` with your backend API URL.

### Development

Run the development server:

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Building for Production

```bash
npm run build
npm run start
```

## Project Structure

```
src/
├── app/                    # Next.js 14 App Router
│   ├── (auth)/            # Authentication routes
│   ├── (dashboard)/       # Protected dashboard routes
│   ├── layout.tsx         # Root layout
│   ├── page.tsx           # Landing page
│   └── globals.css        # Global styles
├── components/            # React components
│   ├── layout/           # Layout components
│   ├── auth/             # Auth components
│   ├── reports/          # Report components
│   └── ui/               # shadcn/ui components
├── lib/                  # Utilities and logic
│   ├── api/             # API client and modules
│   ├── hooks/           # Custom React hooks
│   ├── stores/          # Zustand stores
│   └── utils/           # Utility functions
└── types/               # TypeScript types
```

## Key Features

### RTL Support

Full right-to-left support for Persian language:

- Automatic direction detection
- RTL-aware components
- Persian number formatting
- Jalali calendar integration

### Authentication

JWT-based authentication with:

- Email/password login
- Automatic token refresh
- Protected routes
- User session management

### Bilingual Content

All content available in Persian and English:

- Seamless language toggle
- Persian (Vazir) and English (Inter) fonts
- Locale-aware date and number formatting

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run lint` - Run ESLint
- `npm run type-check` - Run TypeScript compiler check
- `npm run format` - Format code with Prettier

## Environment Variables

See `.env.example` for required environment variables:

- `NEXT_PUBLIC_API_URL` - Backend API URL
- `NEXT_PUBLIC_API_VERSION` - API version (default: v1)
- `NEXT_PUBLIC_APP_NAME` - Application name
- `NEXT_PUBLIC_DEFAULT_LANGUAGE` - Default language (fa/en)

## Contributing

This is a private project for the Think Tank Intelligence Platform.

## License

Proprietary - All rights reserved
