# Lovable.dev Prompt for UI23D Frontend

## Project Overview

Build the frontend for **UI23D** - a SaaS that converts UI screenshots into 3D product models. The backend already exists as a FastAPI server at `https://api.ui23d.com` (will be configured later).

---

## Design Requirements

Create a **premium, dark-themed SaaS landing page and app** with:
- Dark background (#0a0a0f) with subtle gradients
- Glass-morphism cards with blur effects
- Vibrant accent colors (blue #3b82f6, purple #8b5cf6, pink #ec4899)
- Smooth micro-animations throughout
- Responsive design (mobile-first)

---

## Pages Required

### 1. Landing Page (`/`)
- Hero section with animated 3D mockup (use Spline or Three.js embed)
- "Transform Any UI Into Stunning 3D" headline
- CTA buttons: "Start Free" and "See Demo"
- Feature cards: AI Vision Analysis, Parametric 3D, Multiple Export Formats
- Pricing section with 3 tiers:
  - Free: $0/mo, 3 generations
  - Pro: $19/mo, 25 generations, priority support
  - Enterprise: $49/mo, unlimited, API access
- Testimonials carousel
- Footer with links

### 2. App Dashboard (`/app`)
**Protected route - requires auth**

Two input modes (tabs):
1. **Upload** - Drag & drop image upload
2. **Generate** - Text prompt to generate UI via AI

Features:
- Real-time job status with animated progress bar
- DeviceSpec editor (sliders for dimensions, color pickers, toggles)
- 3D model preview using `<model-viewer>` or React Three Fiber
- Download buttons for GLB, USDZ, MP4

### 3. Pricing Page (`/pricing`)
- Detailed tier comparison table
- Stripe Checkout integration
- FAQ accordion

### 4. Account Page (`/account`)
- Current plan display
- Credit balance
- Upgrade CTA
- Billing history
- Stripe Customer Portal button

---

## Authentication

Use **Supabase Auth** with:
- Email magic link
- Google OAuth
- GitHub OAuth

Store user data in Supabase:
```sql
users (
  id uuid primary key,
  email text,
  stripe_customer_id text,
  subscription_tier text default 'free',
  credits int default 3
)
```

---

## API Integration

Backend endpoints (FastAPI at `https://api.ui23d.com`):

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/upload` | Upload UI image, returns `job_id` |
| GET | `/api/job/{id}/status` | Poll job progress |
| GET | `/api/job/{id}/spec` | Get DeviceSpec |
| PUT | `/api/job/{id}/spec` | Update DeviceSpec |
| POST | `/api/job/{id}/generate` | Start 3D generation |
| GET | `/api/job/{id}/result` | Get download URLs |
| POST | `/api/generate-ui` | AI-generate UI from text prompt |

---

## Stripe Integration

- Use Stripe Checkout for subscriptions
- Implement webhook handler for:
  - `checkout.session.completed`
  - `invoice.paid`
  - `customer.subscription.deleted`
- Add Customer Portal for self-service management

---

## Key Components

1. **Hero3D** - Animated 3D device that rotates on hero
2. **ImageUpload** - Drag-drop with preview
3. **UIGenerator** - Text prompt with style selector
4. **JobProgress** - Animated multi-stage progress
5. **DeviceSpecEditor** - Form with sliders, color pickers
6. **ModelViewer** - 3D GLB preview with orbit controls
7. **PricingCards** - Tier comparison with Stripe buttons
8. **AuthButton** - Sign in/out with avatar

---

## Tech Stack Preferences

- React + TypeScript
- Tailwind CSS
- Framer Motion for animations
- React Three Fiber or `@google/model-viewer` for 3D
- Supabase for auth + database
- Stripe for payments
- TanStack Query for API calls

---

## Brand Voice

"Professional yet approachable. We make complex 3D creation feel magical and accessible. Speak to indie developers, musicians, and small studios who want stunning product visuals without hiring a 3D artist."
