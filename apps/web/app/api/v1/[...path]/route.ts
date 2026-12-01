const routes = new Set([
  "POST auth/login", "POST auth/refresh", "POST auth/logout", "GET auth/me",
  "GET student/summary", "GET lecturer/home", "GET admin/home",
]);

async function forward(
  request: Request,
  { params }: { params: Promise<{ path: string[] }> },
) {
  const { path } = await params;
  const route = path.join("/");
  const headers = new Headers({ "cache-control": "no-store" });
  const error = (status: number, code: string) => Response.json({ code }, { status, headers });
  if (!routes.has(`${request.method} ${route}`)) return error(404, "not_found");
  if (new URL(request.url).search) return error(422, "invalid_request");

  const upstream = process.env.CAMPUS_API_ORIGIN;
  let origin: URL;
  try {
    origin = new URL(upstream ?? "");
    if (!["http:", "https:"].includes(origin.protocol) || upstream !== origin.origin) {
      return error(503, "service_unavailable");
    }
  } catch {
    return error(503, "service_unavailable");
  }

  const incoming = new Headers();
  for (const name of ["cookie", "origin", "content-type"]) {
    const value = request.headers.get(name);
    if (value) incoming.set(name, value);
  }
  try {
    const response = await fetch(new URL(`/api/v1/${route}`, origin), {
      method: request.method,
      headers: incoming,
      body: route === "auth/login" ? await request.text() : undefined,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(10000),
    });
    for (const name of ["content-type", "retry-after"]) {
      const value = response.headers.get(name);
      if (value) headers.set(name, value);
    }
    for (const cookie of response.headers.getSetCookie()) headers.append("set-cookie", cookie);
    return new Response(response.body, { status: response.status, headers });
  } catch {
    return error(503, "service_unavailable");
  }
}

export { forward as GET, forward as POST };
