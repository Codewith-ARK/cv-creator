import './globals.css';
import {ThemeProvider} from '@/components/theme-provider';
import type { Metadata } from 'next';
export const metadata: Metadata={title:'Capsule — Career workspace',description:'Your career, organized.'};
export default function Layout({children}:{children:React.ReactNode}){return <html lang="en" suppressHydrationWarning><body><ThemeProvider>{children}</ThemeProvider></body></html>}
