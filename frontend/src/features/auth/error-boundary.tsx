import { Component, type ReactNode } from 'react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { report } from '@/lib/diagnostics';

export class WorkspaceErrorBoundary extends Component<{children: ReactNode}, {failed: boolean}> {
  state = {failed: false};
  static getDerivedStateFromError() { return {failed:true}; }
  componentDidCatch() { report('react_render_error', {code:'UI_RENDER_FAILED'}); }
  render() {
    if (!this.state.failed) return this.props.children;
    return <main className="grid min-h-svh place-items-center p-6"><Card className="w-full max-w-md"><CardHeader><CardTitle>Workspace unavailable</CardTitle><CardDescription>Something went wrong while displaying the application.</CardDescription></CardHeader><CardContent className="grid gap-3"><p role="alert" className="text-sm text-muted-foreground">Reference: UI_RENDER_FAILED. Reload the page or contact support.</p><Button onClick={()=>window.location.reload()}>Reload</Button></CardContent></Card></main>;
  }
}
