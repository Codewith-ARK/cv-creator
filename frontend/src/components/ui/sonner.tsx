import { useTheme } from 'next-themes';
import { Toaster as Sonner, type ToasterProps } from 'sonner';
import type { CSSProperties } from 'react';

// shadcn's theme-aware Sonner wrapper, using the existing HSL tokens.
export function Toaster(props: ToasterProps) {
  const { resolvedTheme } = useTheme();
  return <Sonner theme={resolvedTheme === 'dark' ? 'dark' : 'light'} position="bottom-right"
    closeButton visibleToasts={3} className="toaster group no-print"
    style={{ '--normal-bg': 'hsl(var(--popover))', '--normal-text': 'hsl(var(--popover-foreground))', '--normal-border': 'hsl(var(--border))', '--border-radius': 'var(--radius)' } as CSSProperties}
    {...props}/>;
}
