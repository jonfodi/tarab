// Hash routing: #/ home · #/library · #/friends · #/settings · #/dev/components. "mock" in the hash forces the mock engine.
export type Route = "home" | "library" | "friends" | "settings" | "dev";

function parse(): Route {
  const h = location.hash.replace(/^#\/?/, "").split("?")[0].replace(/\/$/, "");
  if (h.startsWith("dev")) return "dev";
  if (h === "library" || h === "friends" || h === "settings") return h;
  return "home";
}

export const router = $state({ route: parse() as Route });

window.addEventListener("hashchange", () => { router.route = parse(); });

export function go(route: Route): void {
  const q = location.hash.split("?")[1];
  const keep = q ? `?${q}` : "";
  location.hash = route === "home" ? `/${keep}` : route === "dev" ? `/dev/components${keep}` : `/${route}${keep}`;
}
