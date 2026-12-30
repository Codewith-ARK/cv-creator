import React from 'react';
import { createRoot } from 'react-dom/client';
import { ThemeProvider } from '@/components/theme-provider';
import { WorkspaceErrorBoundary } from '@/features/auth/error-boundary';
import { ConfirmationProvider } from '@/components/shared/confirmation';
import { AppRouter } from '@/app/router';
import { report } from '@/lib/diagnostics';
import { Toaster } from '@/components/ui/sonner';
import './app/globals.css';
import './app/studio.css';
import './app/marketing.css';

window.addEventListener('error', ()=>report('browser_error', {code:'BROWSER_ERROR'}));
window.addEventListener('unhandledrejection', ()=>report('unhandled_rejection', {code:'PROMISE_REJECTED'}));
createRoot(document.getElementById('root')!).render(<React.StrictMode><ThemeProvider><WorkspaceErrorBoundary><ConfirmationProvider><AppRouter /><Toaster /></ConfirmationProvider></WorkspaceErrorBoundary></ThemeProvider></React.StrictMode>);
