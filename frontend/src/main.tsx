import React from 'react';
import { createRoot } from 'react-dom/client';
import { ThemeProvider } from '@/components/theme-provider';
import { WorkspaceErrorBoundary } from '@/features/auth/error-boundary';
import { AppRouter } from '@/app/router';
import { report } from '@/lib/diagnostics';
import './app/globals.css';
import './app/marketing.css';

window.addEventListener('error', ()=>report('browser_error', {code:'BROWSER_ERROR'}));
window.addEventListener('unhandledrejection', ()=>report('unhandled_rejection', {code:'PROMISE_REJECTED'}));
createRoot(document.getElementById('root')!).render(<React.StrictMode><ThemeProvider><WorkspaceErrorBoundary><AppRouter /></WorkspaceErrorBoundary></ThemeProvider></React.StrictMode>);
