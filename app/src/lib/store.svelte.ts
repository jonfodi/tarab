// Shared app state: connection, library, jobs, playlists, selection. Screens read it; the engine stream feeds it.
import { SvelteMap, SvelteSet } from "svelte/reactivity";
import { engine } from "./engine";
import { splitQuery, trackKey } from "./format";
import type { EventMessage, Job, Playlist, Status, Track } from "./types";

export type RowStatus = "queued" | "working" | "downloading" | "done" | "waiting" | "failed";
export type Row = {
  id: string; key: string; title: string; artist: string; release: string | null; bpm: number | null;
  musical_key: string | null; length: number | null; added_at: number; status: RowStatus; percent: number | null;
  job: Job | null; track: Track | null; file: string | null;
};
export type Sort = "newest" | "bpm" | "key" | "title" | "artist";

export const app = $state({
  connected: false,
  engineError: "" as string,
  status: null as Status | null,
  tracks: [] as Track[],
  playlists: [] as Playlist[],
  usb: "" as string,
  usbPresent: false,
  sort: "newest" as Sort,
  dragging: 0,          // rows being dragged (0 = none)
  setupNeeded: false,
});

export const jobs = new SvelteMap<number, Job>();
export const selection = new SvelteSet<string>();   // row ids
export const sel = { anchor: null as string | null };

export const WAITING = new Set(["not_found", "low_only"]);

function rowOfTrack(t: Track): Row {
  return { id: `t:${t.key}`, key: t.key, title: t.title, artist: t.artist, release: t.release, bpm: t.bpm,
    musical_key: t.musical_key, length: t.length, added_at: t.added_at, status: "done", percent: null, job: null,
    track: t, file: t.path.split("/").pop() ?? null };
}

function rowOfJob(j: Job): Row | null {
  const { artist, title } = splitQuery(j.query);
  const key = trackKey(artist, title);
  let status: RowStatus;
  if (j.status === "queued") status = j.result ? "waiting" : "queued";          // result + queued = parked in a peer's queue
  else if (j.status === "running") status = j.percent != null ? "downloading" : "working";
  else if (j.status === "ok" || j.status === "already") return null;           // the library row is the confirmation
  else if (WAITING.has(j.status)) status = "waiting";
  else status = "failed";
  const m = /\|\s*(\d+):(\d{2})\s*$/.exec(j.query);
  return { id: `j:${j.id}`, key, title, artist, release: null, bpm: null, musical_key: null,
    length: m ? Number(m[1]) * 60 + Number(m[2]) : null, added_at: j.added_at, status, percent: j.percent ?? null,
    job: j, track: null, file: null };
}

/** Everything in `tracks`: live jobs on top, then the library. A job whose track is already filed is dropped. */
export function rows(tracks: Track[] = app.tracks, sort: Sort = app.sort): Row[] {
  const have = new Set(tracks.map((t) => t.key));
  const pending = [...jobs.values()].map(rowOfJob).filter((r): r is Row => !!r && !(r.status === "waiting" && have.has(r.key)))
    .sort((a, b) => b.added_at - a.added_at);
  const filed = tracks.map(rowOfTrack);
  const cmp: Record<Sort, (a: Row, b: Row) => number> = {
    newest: (a, b) => b.added_at - a.added_at,
    bpm: (a, b) => (b.bpm ?? -1) - (a.bpm ?? -1),
    key: (a, b) => camelot(a.musical_key) - camelot(b.musical_key) || (a.musical_key ?? "~").localeCompare(b.musical_key ?? "~"),
    title: (a, b) => a.title.localeCompare(b.title),
    artist: (a, b) => a.artist.localeCompare(b.artist) || a.title.localeCompare(b.title),
  };
  filed.sort(cmp[sort]);
  return sort === "newest" ? [...pending, ...filed] : [...pending, ...filed];
}

/** Camelot order (1A, 1B, 2A …); other notations sort after, unknown last. */
function camelot(k: string | null): number {
  if (!k) return 1000;
  const m = /^(\d{1,2})\s*([ab])$/i.exec(k.trim());
  return m ? Number(m[1]) * 2 + (m[2].toLowerCase() === "b" ? 1 : 0) : 500;
}

export async function refreshLibrary(): Promise<void> {
  app.tracks = await engine.library();
}

export async function refreshPlaylists(): Promise<void> {
  const r = await engine.playlists();
  app.playlists = r.playlists;
  app.usb = r.usb;
  app.usbPresent = r.usb_present;
}

export async function refreshStatus(): Promise<Status> {
  const s = await engine.status();
  app.status = s;
  app.setupNeeded = !s.setup_done;
  return s;
}

export function onMessage(m: EventMessage): void {
  if (m.kind === "job") {
    const { kind: _k, at: _a, ...j } = m;
    const prev = jobs.get(j.id);
    jobs.set(j.id, { ...j, percent: j.status === "running" ? prev?.percent : undefined });
    if (j.status === "ok" || j.status === "already") refreshLibrary();
  } else if (m.kind === "event") {
    const j = jobs.get(m.job);
    if (!j) return;
    if (m.event.kind === "progress") jobs.set(j.id, { ...j, percent: Number(m.event.data.percent ?? 0) });
    else if (m.event.kind !== "done") jobs.set(j.id, { ...j, message: m.event.message });
  } else if (m.kind === "playlists") {
    app.playlists = m.playlists;
  } else if (m.kind === "library") {
    refreshLibrary();
  }
}

export async function boot(): Promise<void> {
  try {
    await engine.connect();
  } catch (e) {
    app.engineError = String(e);
    return;
  }
  app.connected = true;
  engine.subscribe(onMessage);
  const s = await refreshStatus();
  (await engine.jobs()).forEach((j) => jobs.set(j.id, j));
  await Promise.all([refreshLibrary(), refreshPlaylists()]);
  if (s.setup_done) setInterval(refreshStatus, 5000);
}

/** Header text + whether the ember is lit. */
export function connection(): { text: string; alive: boolean } {
  if (app.engineError) return { text: "engine didn't start · see the log", alive: false };
  const s = app.status;
  if (!app.connected || !s) return { text: "starting", alive: false };
  if (!s.setup_done) return { text: "not set up", alive: false };
  if (s.slskd.logged_in) return { text: "sharing with soulseek", alive: true };
  if (s.slskd.error) return { text: `soulseek offline · ${s.slskd.error}`, alive: false };
  return { text: s.slskd.running ? "soulseek offline · reconnecting" : "soulseek stopped", alive: false };
}
