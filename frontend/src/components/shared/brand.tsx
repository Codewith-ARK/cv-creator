import { Layers } from 'lucide-react';

export function Brand({ className = '' }: { className?: string }) {
  return <a href="/" className={`capsule-brand ${className}`} aria-label="Capsule Hub home"><span className="capsule-brand-mark"><Layers size={20} strokeWidth={2.3} aria-hidden="true" /></span><span>capsule<span className="capsule-brand-dot">.</span></span></a>;
}
