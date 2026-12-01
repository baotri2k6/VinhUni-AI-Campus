"use client";

import { useState, useSyncExternalStore, type FormEvent } from "react";
import { Button } from "@vinhuni/glass-ui";
import { api, destinations, type Role } from "../auth-client";
import { AuthPanel, useAuthLocale } from "../auth-ui";

const subscribe = () => () => {};

export default function SignIn() {
  const hydrated = useSyncExternalStore(subscribe, () => true, () => false);
  const { locale, toggle, t } = useAuthLocale();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<"invalid" | "unavailable" | "wait">();
  const [retry, setRetry] = useState("");

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(undefined);
    try {
      const response = await api("auth/login", {
        method: "POST", headers: { "content-type": "application/json" },
        body: JSON.stringify({ identifier: form.get("identifier"), password: form.get("password") }),
      });
      if (response.ok) {
        const { role } = await response.json() as { role: Role };
        window.location.replace(destinations[role]);
      } else if (response.status === 429) {
        setRetry(response.headers.get("retry-after") ?? "60");
        setError("wait");
      } else {
        setError([401, 422].includes(response.status) ? "invalid" : "unavailable");
      }
    } catch {
      setError("unavailable");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthPanel locale={locale} toggle={toggle}>
      <h1>{t.signIn}</h1>
      <form className="auth-form" method="post" onSubmit={signIn}>
        <fieldset className="auth-form-fields" disabled={!hydrated || busy}>
        <label htmlFor="identifier">{t.identifier}</label>
        <input id="identifier" name="identifier" autoComplete="username" maxLength={320} required />
        <label htmlFor="password">{t.password}</label>
        <input id="password" name="password" type="password" autoComplete="current-password" maxLength={1024} required />
        {error && <p role="alert">{t[error]}{error === "wait" ? ` ${retry} s.` : ""}</p>}
        <Button type="submit" variant="primary" disabled={!hydrated || busy}>{busy ? t.loading : t.signIn}</Button>
        </fieldset>
      </form>
    </AuthPanel>
  );
}
