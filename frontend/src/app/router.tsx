import { lazy, Suspense } from 'react';
import { MarketingLayout } from '@/layouts/marketing-layout';
import { Landing, Features, HowItWorks, Pricing, Help, NotFound } from '@/pages/marketing/pages';

import { CompanionPage, PrivacyPage, TermsPage, StatusPage, ChangelogPage, FeedbackPage } from '@/pages/marketing/saas-pages';
const ConnectPage = lazy(() => import('@/features/companion/connect-page'));
const AccountEntry = lazy(() => import('@/features/auth/account-entry'));
const publicPages = { '/': Landing, '/features': Features, '/how-it-works': HowItWorks, '/pricing': Pricing, '/help': Help, '/companion': CompanionPage, '/privacy': PrivacyPage, '/terms': TermsPage, '/status': StatusPage, '/changelog': ChangelogPage, '/feedback': FeedbackPage };
const accountRoutes = {'/sign-in':'signin','/sign-up':'signup','/app':'workspace','/account':'account','/verify-email':'verify','/forgot-password':'forgot','/reset-password':'reset'} as const;
const titles: Record<string,string> = {'/':'Your career, connected','/features':'Features','/how-it-works':'How it works','/pricing':'Pricing','/help':'Help & FAQ','/sign-in':'Sign in','/sign-up':'Create account','/app':'Workspace','/account':'Account settings','/verify-email':'Verify email','/forgot-password':'Forgot password','/reset-password':'Reset password','/companion':'Capsule Companion','/companion/connect':'Connect Companion','/privacy':'Privacy','/terms':'Beta terms','/status':'Service status','/changelog':'What’s new','/feedback':'Feedback'};

// Document navigation: native links + existing Vite/hosting SPA fallback.
// No custom history interception; browser back/forward and deep links work natively.
export function AppRouter(){
  const path = window.location.pathname.replace(/\/+$/, '') || '/';
  const account = Object.prototype.hasOwnProperty.call(accountRoutes,path);
  document.title = `${titles[path] ?? 'Page not found'} | Capsule Hub`;
  const robots = document.querySelector<HTMLMetaElement>('meta[name="robots"]');
  if(robots) robots.content = account || !Object.prototype.hasOwnProperty.call(publicPages,path) ? 'noindex, nofollow' : 'index, follow';
  if(path==='/companion/connect') return <Suspense fallback={<main className="p-6">Loading connection…</main>}><ConnectPage/></Suspense>;
  if(account) return <Suspense fallback={<main className="grid min-h-svh place-items-center p-6"><p role="status" className="text-muted-foreground">Loading your workspace…</p></main>}><AccountEntry intent={accountRoutes[path as keyof typeof accountRoutes]}/></Suspense>;
  const Page = Object.prototype.hasOwnProperty.call(publicPages,path) ? publicPages[path as keyof typeof publicPages] : NotFound;
  return <MarketingLayout><Page/></MarketingLayout>;
}
