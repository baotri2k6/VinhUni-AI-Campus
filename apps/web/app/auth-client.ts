export type Role = "student" | "lecturer" | "admin";

export const destinations: Record<Role, string> = {
  student: "/", lecturer: "/lecturer", admin: "/admin",
};

export type Section<T> = { status: "ready"; data: T } | { status: "empty" | "unavailable" };

export type Summary = {
  timetable: Section<{ weekday: number; start: string; end: string; course: string; location: string }[]>;
  gpa: Section<number>;
  credits: Section<{ earned: number; required: number }>;
  graduationProgress: Section<number>;
};

export function api(path: string, init?: RequestInit) {
  return fetch(`/api/v1/${path}`, { ...init, cache: "no-store" });
}

let refresh: Promise<Response> | undefined;

async function renew() {
  if (navigator.locks) {
    return navigator.locks.request("campus-refresh", async () => {
      const session = await api("auth/me");
      return session.status === 401 ? api("auth/refresh", { method: "POST" }) : session;
    });
  }
  return api("auth/refresh", { method: "POST" });
}

async function awaitRotation(response: Response) {
  const deadline = Date.now() + 5000;
  while (Date.now() < deadline) {
    await new Promise((resolve) => setTimeout(resolve, 150));
    const session = await api("auth/me", { signal: AbortSignal.timeout(1000) });
    if (session.status !== 401) return session;
  }
  return response;
}

export async function protectedRequest(path: string) {
  const response = await api(path);
  if (response.status !== 401) return response;
  refresh ??= renew()
    .then((response) => response.status === 409 ? awaitRotation(response) : response)
    .finally(() => { refresh = undefined; });
  const renewed = await refresh;
  if (renewed.ok) return api(path);
  return renewed;
}
