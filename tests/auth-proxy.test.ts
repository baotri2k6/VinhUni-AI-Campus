import { afterEach, expect, it, vi } from "vitest";
import { GET, POST } from "../apps/web/app/api/v1/[...path]/route";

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

it("forwards CSV bytes unchanged and stops oversized uploads", async () => {
  vi.stubEnv("CAMPUS_API_ORIGIN", "http://api:8000");
  const fetch = vi.fn(async () => Response.json({ rows: [] }));
  vi.stubGlobal("fetch", fetch);
  const path = ["admin", "student-import", "preview"];
  const post = (body: Uint8Array<ArrayBuffer>) => POST(
    new Request(`http://localhost/api/v1/${path.join("/")}`, {
      method: "POST", body, headers: { "content-type": "text/csv", origin: "http://localhost" },
    }),
    { params: Promise.resolve({ path }) },
  );
  const bytes = Uint8Array.of(0xef, 0xbb, 0xbf, 0xff);
  expect((await post(bytes)).status).toBe(200);
  expect(fetch).toHaveBeenCalledWith(
    new URL("http://api:8000/api/v1/admin/student-import/preview"),
    expect.objectContaining({ body: bytes.buffer }),
  );
  expect((await post(new Uint8Array(128 * 1024 + 1))).status).toBe(413);
  expect(fetch).toHaveBeenCalledTimes(1);
});
