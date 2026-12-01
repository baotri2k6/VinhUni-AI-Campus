"use client";

import { Button } from "@vinhuni/glass-ui";
import { AuthPanel, useAuthLocale } from "./auth-ui";
import ProtectedSession from "./protected-session";
import StudentImport from "./student-import";

function Workspace({ role, logout }: { role: "lecturer" | "admin"; logout: () => void }) {
  const { locale, toggle, t } = useAuthLocale();
  return (
    <AuthPanel locale={locale} toggle={toggle}>
      <h1>{t[role]}</h1>
      <Button onClick={logout}>{t.logout}</Button>
      {role === "admin" && <StudentImport />}
    </AuthPanel>
  );
}

function Lecturer({ logout }: { logout: () => void }) {
  return <Workspace role="lecturer" logout={logout} />;
}

function Admin({ logout }: { logout: () => void }) {
  return <Workspace role="admin" logout={logout} />;
}

export default function RoleHome({ role }: { role: "lecturer" | "admin" }) {
  return <ProtectedSession endpoint={`${role}/home`} Content={role === "lecturer" ? Lecturer : Admin} />;
}
