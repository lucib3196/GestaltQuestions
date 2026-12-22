import { Link, Outlet } from "react-router-dom";

import { useAuth } from "./context/AuthContext";

export default function RequireWorkspace() {
  const { canAuthor, profileError, user } = useAuth();
  if (canAuthor) return <Outlet key={user?.uid} />;
  return (
    <section role="alert">
      <p>
        {profileError
          ? "Workspace access could not be verified. Please reload to try again."
          : "A developer profile is required to open the workspace."}
      </p>
      <Link to="/questions">Browse published questions</Link>
    </section>
  );
}
