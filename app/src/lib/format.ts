// Small pure helpers shared by components.

export const fmtTime = (s: number | null | undefined): string =>
  s ? `${Math.floor(s / 60)}:${String(Math.round(s % 60)).padStart(2, "0")}` : "";

/** Python's text.norm: ascii, lowercase, & → and, apostrophes dropped, everything else → spaces. */
export function norm(s: string): string {
  return s.normalize("NFKD").replace(/[^\x00-\x7f]/g, "").toLowerCase().replace(/&/g, " and ").replace(/'/g, "")
    .replace(/[^a-z0-9]+/g, " ").trim();
}

/** Python's Query.key: the same identity the engine files tracks under. */
export function trackKey(artist: string, title: string): string {
  const t = title.replace(/\((original|extended)( mix)?\)/gi, "");
  return `${norm(artist).replace(/ /g, "")}|${norm(t).replace(/ /g, "")}`;
}

/** "Artist - Title [CAT] | m:ss" → parts. */
export function splitQuery(q: string): { artist: string; title: string } {
  const line = q.replace(/\|\s*\d+:\d{2}\s*$/, "").trim();
  const i = line.indexOf(" - ");
  if (i < 0) return { artist: "", title: line };
  return { artist: line.slice(0, i).trim(), title: line.slice(i + 3).replace(/\s*\[[^\]]+\]\s*$/, "").trim() };
}

const WARM = ["--rose", "--coral", "--gold", "--sky", "--ember-light"];

function hash(s: string): number {
  let h = 2166136261;
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 16777619);
  return h >>> 0;
}

/** A warm radial gradient that's always the same for the same name (avatars, placeholder covers). */
export function gradient(seed: string, kind: "avatar" | "cover" = "avatar"): string {
  const h = hash(seed);
  const a = WARM[h % WARM.length], b = WARM[(h >>> 3) % WARM.length];
  const x = 25 + (h % 50), y = 25 + ((h >>> 8) % 50);
  return kind === "avatar"
    ? `radial-gradient(circle at ${x}% ${y}%, var(${a}), var(${b === a ? "--rose" : b}))`
    : `radial-gradient(circle at ${x}% ${y}%, var(${a}) 0%, var(${b === a ? "--coral" : b}) 45%, var(--bg) 100%)`;
}

export const initial = (name: string): string => (name.trim()[0] || "·").toLowerCase();

export const isLink = (s: string): boolean => /^https?:\/\//i.test(s.trim());
