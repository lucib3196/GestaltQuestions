import { getStatusLabel } from "../../../../shared/status";
import type { Status } from "../../api";

export function CollectionVisibilityFooter({ status }: { status: Status }) {
  return (
    <footer className="mt-8 border-t border-border pt-6 text-sm text-text-muted">
      {getStatusLabel(status)}
    </footer>
  );
}
