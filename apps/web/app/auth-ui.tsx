"use client";

import { useEffect, useState, useSyncExternalStore, type ReactNode } from "react";
import { Button, GlassCard } from "@vinhuni/glass-ui";
import type { Locale } from "./demo";

export const authCopy = {
  vi: {
    signIn: "Đăng nhập", identifier: "Mã sinh viên hoặc email", password: "Mật khẩu",
    invalid: "Không thể đăng nhập bằng thông tin đã nhập.", wait: "Vui lòng thử lại sau",
    loading: "Đang tải…", retry: "Thử lại", unavailable: "Dịch vụ tạm thời không khả dụng.",
    denied: "Bạn không có quyền truy cập trang này.", logout: "Đăng xuất",
    logoutError: "Chưa thể xác nhận đăng xuất. Hãy thử lại.", empty: "Chưa có dữ liệu",
    lecturer: "Không gian giảng viên", admin: "Không gian quản trị viên", student: "Sinh viên",
  },
  en: {
    signIn: "Sign in", identifier: "Student ID or email", password: "Password",
    invalid: "Could not sign in with those credentials.", wait: "Please retry in",
    loading: "Loading…", retry: "Retry", unavailable: "The service is temporarily unavailable.",
    denied: "You don't have access to this page.", logout: "Sign out",
    logoutError: "Sign-out could not be confirmed. Please retry.", empty: "No data available",
    lecturer: "Lecturer workspace", admin: "Admin workspace", student: "Student",
  },
};

function subscribe(listener: () => void) {
  window.addEventListener("storage", listener);
  window.addEventListener("campus-locale", listener);
  return () => {
    window.removeEventListener("storage", listener);
    window.removeEventListener("campus-locale", listener);
  };
}

function storedLocale(): Locale {
  try {
    return localStorage.getItem("campus-locale") === "en" ? "en" : "vi";
  } catch {
    return "vi";
  }
}

export function useAuthLocale() {
  const stored = useSyncExternalStore(subscribe, storedLocale, () => "vi" as const);
  const [override, setLocale] = useState<Locale>();
  const locale = override ?? stored;
  useEffect(() => {
    try {

      const theme = localStorage.getItem("campus-theme");
      if (theme === "light" || theme === "dark") document.documentElement.dataset.theme = theme;
    } catch {
      // Preferences are optional.
    }
  }, []);
  useEffect(() => { document.documentElement.lang = locale; }, [locale]);
  function toggle() {
    const next = locale === "vi" ? "en" : "vi";
    setLocale(next);
    try { localStorage.setItem("campus-locale", next); } catch { /* Keep the current preference. */ }
    window.dispatchEvent(new Event("campus-locale"));
  }
  return { locale, toggle, t: authCopy[locale] };
}

export function AuthPanel({ children, locale, toggle }: {
  children: ReactNode;
  locale: Locale;
  toggle: () => void;
}) {
  return (
    <main className="auth-page">
      <GlassCard className="auth-card">
        <header className="topbar">
          <strong>VinhUni AI Campus</strong>
          <Button onClick={toggle} aria-label={locale === "vi" ? "Switch to English" : "Chuyển sang tiếng Việt"}>
            {locale === "vi" ? "EN" : "VI"}
          </Button>
        </header>
        {children}
      </GlassCard>
    </main>
  );
}
