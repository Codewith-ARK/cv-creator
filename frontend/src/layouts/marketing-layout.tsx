import type { ReactNode } from 'react';
import { ArrowUpRight } from 'lucide-react';
import { Brand } from '@/components/shared/brand';
import { ThemeToggle } from '@/components/theme-toggle';
import { Button } from '@/components/ui/button';

export function MarketingLayout({children}: {children: ReactNode}) {
  return <div className="marketing-surface min-h-svh">
    <a className="sr-only focus:not-sr-only focus:absolute focus:z-50 focus:top-2 focus:left-2 bg-background p-3" href="#main-content">Skip to content</a>
    <header className="marketing-header"><div className="marketing-wrap marketing-nav">
      <Brand />
      <nav aria-label="Main navigation" className="marketing-links"><a href="/features">Features</a><a href="/how-it-works">How it works</a><a href="/companion">Companion</a><a href="/pricing">Pricing</a></nav>
      <div className="flex items-center gap-2"><ThemeToggle/><Button variant="ghost" className="hidden sm:inline-flex" asChild><a href="/sign-in">Sign in</a></Button><Button className="brand-button" asChild><a href="/sign-up">Get started <ArrowUpRight aria-hidden="true" /></a></Button></div>
    </div></header>
    <main id="main-content">{children}</main>
    <footer className="marketing-footer"><div className="marketing-wrap footer-grid"><div><Brand/><p className="mt-4 max-w-xs text-sm text-muted-foreground">A personal workspace for the career you are building.</p></div><div><p className="footer-heading">Product</p><a href="/features">Features</a><a href="/how-it-works">How it works</a><a href="/pricing">Pricing</a></div><div><p className="footer-heading">Workspace</p><a href="/sign-in">Sign in</a><a href="/sign-up">Create account</a><a href="/help">Help & FAQ</a><a href="/companion">Install Companion</a><a href="/feedback">Feedback</a></div><div><p className="footer-heading">Resources</p><a href="/changelog">What’s new</a><a href="/status">Service status</a><a href="/privacy">Privacy</a><a href="/terms">Beta terms</a></div></div><div className="marketing-wrap footer-bottom"><span>Capsule Hub · Built for your next opportunity.</span><span>Early product · Free to start</span></div></footer>
  </div>;
}
