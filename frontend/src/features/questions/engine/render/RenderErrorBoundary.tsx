import { Component, type ReactNode } from "react";

/** Keep invalid author markup from breaking the rest of the session. */
export default class RenderErrorBoundary extends Component<
  { children: ReactNode },
  { message: string | null }
> {
  state = { message: null as string | null };

  /** Show a local diagnostic until the parent supplies new content. */
  render() {
    return this.state.message === null ? (
      this.props.children
    ) : (
      <p role="alert">Failed to render content. {this.state.message}</p>
    );
  }

  /** Preserve the author-facing diagnostic from parsing or rendering. */
  static getDerivedStateFromError(error: unknown) {
    return { message: error instanceof Error ? error.message : String(error) };
  }
}
