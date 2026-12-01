"use client";

import { useCallback, useEffect, useLayoutEffect, useRef, useState, type ComponentType } from "react";
import { Button } from "@vinhuni/glass-ui";
import { api, protectedRequest } from "./auth-client";
import { AuthPanel, useAuthLocale } from "./auth-ui";

export default function ProtectedSession<T>({ endpoint, Content }: {
  endpoint: string;
  Content: ComponentType<{ data: T; logout: () => void; reload: () => void }>;
}) {
  const { locale, toggle, t } = useAuthLocale();
  const [state, setState] = useState<
    { kind: "loading" | "denied" | "unavailable" | "logoutError" | "signingOut" } |
    { kind: "ready"; data: T }
  >({ kind: "loading" });
  const version = useRef(0);
  const signingOut = useRef(false);
  const [attempt, setAttempt] = useState(0);
  const reload = () => setAttempt((value) => value + 1);

  useEffect(() => {
    let disposed = false;
    async function validate() {
      if (signingOut.current) return;
      const current = ++version.current;
      setState({ kind: "loading" });
      try {
        const response = await protectedRequest(endpoint);
        const data = response.ok && response.status !== 204 ? await response.json() as T : undefined;
        if (disposed || current !== version.current) return;
        if (response.status === 401) window.location.replace("/sign-in");
        else if (response.status === 403) setState({ kind: "denied" });
        else if (response.ok) setState({ kind: "ready", data: data as T });
        else setState({ kind: "unavailable" });
      } catch {
        if (!disposed && current === version.current) setState({ kind: "unavailable" });
      }
    }

    function pageHide() {
      ++version.current;
      document.documentElement.dataset.campusHidden = "true";
    }

    function revalidate() {
      void validate();
    }

    function onLogout(event: StorageEvent) {
      if (event.key !== "campus-logout" || !event.newValue) return;
      signingOut.current = true;
      pageHide();
      setState({ kind: "signingOut" });
      window.location.replace("/sign-in");
    }

    function onVisibility() {
      if (document.visibilityState === "hidden") pageHide();
      else revalidate();
    }

    void validate();
    window.addEventListener("storage", onLogout);
    document.addEventListener("visibilitychange", onVisibility);
    window.addEventListener("pagehide", pageHide);
    window.addEventListener("pageshow", revalidate);
    window.addEventListener("popstate", revalidate);
    return () => {
      disposed = true;
      window.removeEventListener("storage", onLogout);
      document.removeEventListener("visibilitychange", onVisibility);
      window.removeEventListener("pagehide", pageHide);
      window.removeEventListener("pageshow", revalidate);
      window.removeEventListener("popstate", revalidate);

    };
  }, [attempt, endpoint]);

  useLayoutEffect(() => {
    if (state.kind === "ready") delete document.documentElement.dataset.campusHidden;
  }, [state]);

  const logout = useCallback(async () => {
    signingOut.current = true;
    ++version.current;
    setState({ kind: "signingOut" });
    try {
      const response = await api("auth/logout", { method: "POST" });
      if (!response.ok) throw new Error("Sign-out failed");
      try {
        localStorage.setItem("campus-logout", crypto.randomUUID());
      } catch {
        // Tabs revalidate on return when storage is unavailable.
      }
      window.location.replace("/sign-in");
    } catch {
      setState({ kind: "logoutError" });
    }
  }, []);

  if (state.kind === "ready") {
    return <div className="protected-content"><Content data={state.data} logout={logout} reload={reload} /></div>;
  }
  return (
    <AuthPanel locale={locale} toggle={toggle}>
      <p role="status">{state.kind === "signingOut" ? t.loading : t[state.kind]}</p>
      {state.kind === "unavailable" && <Button onClick={reload}>{t.retry}</Button>}
      {state.kind === "logoutError" && <Button onClick={logout}>{t.retry}</Button>}
      {state.kind === "denied" && <Button onClick={logout}>{t.logout}</Button>}
    </AuthPanel>
  );
}
