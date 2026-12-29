import { useAuth } from "../../context/AuthContext";

type FieldRowProps = {
  label: string;
  children: React.ReactNode;
};

function FieldRow({ label, children }: FieldRowProps) {
  return (
    <div className="grid grid-cols-1 gap-2 sm:grid-cols-[140px_1fr] sm:items-center">
      <dt className="text-sm font-medium text-text-muted">{label}</dt>
      <dd className="text-sm text-text">{children}</dd>
    </div>
  );
}

export default function AccountProfile() {
  const { userData } = useAuth();
  if (!userData) return null;
  const initials =
    (
      (userData.first_name?.[0] ?? "") + (userData.last_name?.[0] ?? "")
    ).toUpperCase() || "U";

  return (
    <section className="rounded-2xl border border-border bg-surface p-5 shadow-soft backdrop-blur-md">
      <div className="mb-5 flex items-center gap-4">
        <div className="flex h-20 w-20 items-center justify-center rounded-full bg-surface-strong text-xl font-semibold text-text">
          {initials}
        </div>
        <div>
          <h2 className="text-lg font-semibold text-text">Profile</h2>
          <p className="text-sm text-text-muted">{userData.email}</p>
        </div>
      </div>
      <dl className="space-y-4">
        <FieldRow label="First Name">
          {userData.first_name ?? "Not set"}
        </FieldRow>
        <FieldRow label="Last Name">{userData.last_name ?? "Not set"}</FieldRow>
        <FieldRow label="Username">{userData.username ?? "Not set"}</FieldRow>
        <FieldRow label="Email">{userData.email ?? "Not set"}</FieldRow>
        <FieldRow label="Roles">{userData.roles.join(", ") || "None"}</FieldRow>
        <FieldRow label="Institution">
          {userData.institution ?? "Not set"}
        </FieldRow>
      </dl>
    </section>
  );
}
