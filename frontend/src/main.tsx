import React from 'react';
import { createRoot } from 'react-dom/client';
import { ClerkProvider } from '@clerk/react';
import { ThemeProvider } from '@/components/theme-provider';
import Home from '@/app/page';
import { ClerkConnection } from '@/features/auth/clerk-connection';
import './app/globals.css';

const mode = import.meta.env.VITE_AUTH_MODE || 'legacy';
const key = import.meta.env.VITE_CLERK_PUBLISHABLE_KEY;
function App() {
  if (mode === 'legacy' && import.meta.env.DEV && ['localhost','127.0.0.1'].includes(window.location.hostname)) return <Home />;
  if (mode === 'legacy' && import.meta.env.VITE_LOCAL_PREVIEW === 'true' && ['localhost','127.0.0.1'].includes(window.location.hostname)) return <Home />;
  if (mode !== 'clerk' || !key || (!['localhost','127.0.0.1'].includes(window.location.hostname) && !import.meta.env.VITE_API_URL?.startsWith('https://'))) return <main className="mx-auto max-w-lg p-8">Configure Clerk authentication before using this build.</main>;
  return <ClerkProvider publishableKey={key}><ClerkConnection /></ClerkProvider>;
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><ThemeProvider><App /></ThemeProvider></React.StrictMode>);
