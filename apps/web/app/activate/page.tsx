"use client";

import { useState, useSyncExternalStore, type FormEvent } from "react";
import { Button } from "@vinhuni/glass-ui";
import { api } from "../auth-client";
import { AuthPanel, useAuthLocale } from "../auth-ui";
import { importCopy, importMessage } from "../demo-import-copy";

function subscribe(listener: () => void) {
  window.addEventListener("hashchange", listener);
  return () => window.removeEventListener("hashchange", listener);
}

export default function Activate() {
  const { locale, toggle, t } = useAuthLocale();
  const copy = importCopy[locale];
  const fragment = useSyncExternalStore(subscribe, () => window.location.hash, () => null);
  const token = fragment?.slice(1);
  const validToken = token && /^[a-zA-Z0-9_-]{43}$/.test(token);
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");

  async function activate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!validToken) return;
    const password = new FormData(event.currentTarget).get("password");
    setBusy(true);
    setError("");
    try {
      const response = await api("auth/activate", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token, password }),
      });
      if (response.ok) {
        setDone(true);
        window.history.replaceState(window.history.state, "", window.location.pathname);
      } else {
        setError((await response.json()).code);
      }
    } catch {
      setError("service_unavailable");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthPanel locale={locale} toggle={toggle}>
      <h1>{copy.activate}</h1>
      {done ? <p role="status">{copy.success} <a href="/sign-in">{t.signIn}</a></p> : (
        <form className="auth-form" method="post" onSubmit={activate}>
          <fieldset className="auth-form-fields" disabled={!validToken || busy}>
            <label htmlFor="activation-password">{copy.choose}</label>
            <input id="activation-password" type="password" name="password" autoComplete="new-password"
              minLength={12} maxLength={1024} required />
            <Button type="submit" variant="primary">{busy ? t.loading : copy.activate}</Button>
          </fieldset>
          <p role="alert">
            {error ? importMessage(locale, error, t.unavailable) : fragment !== null && !validToken
              ? copy.activation_invalid : ""}
          </p>
        </form>
      )}
    </AuthPanel>
  );
}
