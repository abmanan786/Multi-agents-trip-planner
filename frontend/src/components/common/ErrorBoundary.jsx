import { Component } from 'react';
import { TriangleAlert } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { StateMessage } from './StateMessage';

/** Last safety net: a programming error shows this message instead of a blank page. */
export class ErrorBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() {
    return { failed: true };
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <div role="alert">
        <StateMessage icon={TriangleAlert} tone="danger" title="This page could not be shown" text="Reload the page. Your saved trips are safe on the server.">
          <Button onClick={() => window.location.reload()}>Reload page</Button>
        </StateMessage>
      </div>
    );
  }
}
