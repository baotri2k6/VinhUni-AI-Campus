import { afterEach, expect, it, vi } from "vitest";
import { GET } from "../apps/web/app/api/v1/[...path]/route";

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

it.each(["file:///tmp/socket", "http://user:pass@api:8000", "http://api:8000/path",
  "http://api:8000?debug", "http://api:8000#fragment", "invalid"])(
  "rejects invalid upstream %s without forwarding",
  async (origin) => {
    vi.stubEnv("CAMPUS_API_ORIGIN", origin);
    const fetch = vi.fn();
    vi.stubGlobal("fetch", fetch);
    const response = await GET(new Request("http://localhost/api/v1/auth/me"), {
      params: Promise.resolve({ path: ["auth", "me"] }),
    });
    expect(response.status).toBe(503);
    expect(response.headers.get("cache-control")).toBe("no-store");
    expect(fetch).not.toHaveBeenCalled();
  },
);

it("forwards to the configured HTTP origin", async () => {
  vi.stubEnv("CAMPUS_API_ORIGIN", "http://api:8000");
  const fetch = vi.fn(async () => Response.json({ role: "student" }));
  vi.stubGlobal("fetch", fetch);
  const response = await GET(new Request("http://localhost/api/v1/auth/me"), {
    params: Promise.resolve({ path: ["auth", "me"] }),
  });
  expect(response.status).toBe(200);
  expect(fetch).toHaveBeenCalledWith(new URL("http://api:8000/api/v1/auth/me"), expect.anything());
});
