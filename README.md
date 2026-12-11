# ResolveAI — Frontend Only

A standalone React + Vite UI for the AI-Powered Customer Support Agent project. This version is intentionally frontend-only: it contains no Python backend, database connection, API deployment setup, or secret keys.

## Screens included

- Overview dashboard with sample ticket metrics and category breakdown
- All tickets with search and status/category filters
- Escalation queue
- Ticket details panel with reply editor and status controls
- Customer portal for submitting sample tickets
- Knowledge base placeholder page
- Responsive layout for desktop and mobile

## Run the UI

Requirements: Node.js and npm.

```bash
npm install
npm run dev
```

Open the local URL printed by Vite (usually `http://localhost:5173`).

## Demo behavior

- The app uses sample tickets and simulated responses, not the real ML model or AI agent.
- Ticket creation, status updates, and replies work locally in the browser.
- Demo ticket data is saved in browser `localStorage`.
- The AI response shown for newly created tickets is clearly a placeholder.

## Integration handoff

The backend/database integration is intentionally left to the teammate responsible for that part. The `api` helper near the top of `src/App.jsx` is the frontend's mock data layer; it can later be replaced with HTTP requests to the team's API. Keep Gemini and Supabase secret keys out of frontend code.
