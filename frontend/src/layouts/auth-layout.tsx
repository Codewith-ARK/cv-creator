import type { ReactNode } from 'react';
import { ArrowLeft, Check, Layers } from 'lucide-react';
import { Brand } from '@/components/shared/brand';
import { ThemeToggle } from '@/components/theme-toggle';

export function AuthLayout({children}: {children: ReactNode}) {
  return <main className="auth-layout marketing-surface">
    <section className="auth-main"><header className="auth-header"><Brand/><ThemeToggle/></header><div className="auth-body"><a href="/" className="auth-back"><ArrowLeft size={15}/> Back to home</a>{children}</div><footer className="auth-footer">Your career, one piece at a time.</footer></section>
    <aside className="auth-editorial" aria-label="About Capsule Hub"><div className="auth-grid" aria-hidden="true"/><div className="auth-editorial-inner"><div className="editorial-kicker"><Layers size={17}/> THE CAREER WORKSPACE</div><h2>Make every<br/>experience<br/><span>count.</span></h2><p>Collect your best work. Shape it for the role. Create a document that reflects what you can do.</p><div className="auth-art" aria-hidden="true"><div className="auth-art-card card-back"><div className="demo-line"/><div className="demo-line short"/></div><div className="auth-art-card card-middle"><div className="demo-line"/><div className="demo-line short"/></div><div className="auth-art-card card-front"><div className="flex items-center gap-3"><span className="auth-art-icon"><Check size={20}/></span><div><strong>Ready for the next role</strong><small>Experience · Skills · Projects</small></div></div><div className="demo-line"/><div className="demo-line short"/></div></div><div className="auth-editorial-foot">01 / ORGANIZE &nbsp; 02 / CURATE &nbsp; 03 / CREATE</div></div></aside>
  </main>;
}
