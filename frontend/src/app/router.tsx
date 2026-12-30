import { lazy, Suspense } from 'react';
import { MarketingLayout } from '@/layouts/marketing-layout';
import { Landing, Features, HowItWorks, Pricing, Help, NotFound } from '@/pages/marketing/pages';

const AccountEntry = lazy(() => import('@/features/auth/account-entry'));
const publicPages = { '/': Landing, '/features': Features, '/how-it-works': HowItWorks, '/pricing': Pricing, '/help': Help };
const titles: Record<string,string> = {'/':'Your career, connected','/features':'Features','/how-it-works':'How it works','/pricing':'Pricing','/help':'Help & FAQ','/sign-in':'Sign in','/sign-up':'Create account','/app':'Workspace'};

// Document navigation: native links + existing Vite/hosting SPA fallback.
// No custom history interception; browser back/forward and deep links work natively.
export function AppRouter(){
  const path = window.location.pathname.replace(/\/+$/, '') || '/';
  const account = path === '/sign-in' || path === '/sign-up' || path === '/app';
  document.title = `${titles[path] ?? 'Page not found'} | Capsule Hub`;
  const robots = document.querySelector<HTMLMetaElement>('meta[name="robots"]');
  if(robots) robots.content = account || !Object.prototype.hasOwnProperty.call(publicPages,path) ? 'noindex, nofollow' : 'index, follow';
  if(account) return <Suspense fallback={<main className="grid min-h-svh place-items-center p-6"><p role="status" className="text-muted-foreground">Loading your workspace…</p></main>}><AccountEntry intent={path === '/sign-up' ? 'signup' : path === '/app' ? 'workspace' : 'signin'}/></Suspense>;
  const Page = Object.prototype.hasOwnProperty.call(publicPages,path) ? publicPages[path as keyof typeof publicPages] : NotFound;
  return <MarketingLayout><Page/></MarketingLayout>;
}
