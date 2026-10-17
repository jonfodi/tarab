// A stand-in engine for running the UI without Tauri or the Python engine: fixed library, playlists that
// behave like folders, suggestions from a small catalog, and simulated downloads that stream progress.
import type { Engine, EventMessage, GetBody, Job, Playlist, PlaylistsReply, Settings, Status, Suggestions,
  Track, Wish } from "./types";
import { splitQuery, trackKey } from "./format";

const now = Date.now() / 1000;

const CATALOG: [string, string, string | null, number | null, string | null, number][] = [
  ["Moodymann", "Shades of Jae", "Silentintroduction", 121, "5A", 370],
  ["DJ Koze", "Pick Up", "Knock Knock", 124, "6A", 300],
  ["Four Tet", "Baby", "Sixteen Oceans", 128, "4A", 273],
  ["Kerri Chandler", "Rain", null, 120, "8A", 444],
  ["Fred again..", "Delilah (pull me out of this)", null, 127, "9A", 282],
  ["Theo Parrish", "Falling Up", "Parallel Dimensions", 118, "3A", 721],
  ["Larry Heard", "The Sun Can't Compare", "Where Life Begins", 122, "10A", 420],
  ["Pépé Bradock", "Deep Burnt", "Burning", 124, "2A", 402],
  ["Omar S", "Here's Your Trance, Now Dance", "Just Ask the Lonely", 125, "7A", 395],
  ["Rhythm & Sound", "King in My Empire", "Rhythm & Sound", 92, "1A", 320],
  ["Shanti Celeste", "Infinitas", "Tangerine", 130, "11A", 350],
  ["Bicep", "Glue", "Bicep", 126, "6B", 299],
  ["Floating Points", "LesAlpx", null, 130, "8B", 400],
  ["Mr. Fingers", "Can You Feel It", null, 122, "11B", 321],
  ["Repair", "Page-R", "SUS006", null, null, 411],
];

const SUGGEST_RELEASES = [
  ["Moodymann", "Silentintroduction", "1997"], ["DJ Koze", "Knock Knock", "2018"], ["Four Tet", "Sixteen Oceans", "2020"],
  ["Theo Parrish", "Parallel Dimensions", "2000"], ["Larry Heard", "Where Life Begins", "2003"],
  ["Shanti Celeste", "Tangerine", "2019"], ["Bicep", "Bicep", "2017"], ["Rhythm & Sound", "w/ the artists", "2003"],
];
const SUGGEST_ARTISTS = ["Moodymann", "DJ Koze", "Four Tet", "Kerri Chandler", "Theo Parrish", "Larry Heard",
  "Pépé Bradock", "Omar S", "Shanti Celeste", "Bicep", "Floating Points", "Mr. Fingers", "Moderat", "Motor City Drum Ensemble"];
const SUGGEST_TRACKS: [string, string, string | null, number][] = [
  ...CATALOG.map(([a, t, r, , , l]) => [a, t, r, l] as [string, string, string | null, number]),
  ["Moodymann", "Don't You Want My Love", "Black Mahogani", 390], ["Moodymann", "I Can't Kick This Feeling When It Hits", "Silentintroduction", 420],
  ["Moderat", "A New Error", "Moderat", 360], ["Motor City Drum Ensemble", "Raw Cuts #3", "Raw Cuts", 388],
];

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

export class MockEngine implements Engine {
  readonly mock = true;
  private handlers = new Set<(m: EventMessage) => void>();
  private tracks: Track[] = [];
  private jobsList: Job[] = [];
  private ids = 1;
  private pl: Map<string, { files: Set<string>; usb: Set<string>; created: number; updated: number }> = new Map();
  private settingsData: Settings = {
    hq_dir: "~/Music/tarab/HQ", lq_dir: "~/Music/tarab/LQ", make_lq: false, playlists_dir: "~/Music/tarab/playlists",
    usb_dir: "/Volumes/USB/tarab", soulseek_username: "jon", share_hq: true, max_uploads: 2, max_upload_kbps: 0,
    min_tier: 1, check_identity: true,
  };
  private wishes: Wish[] = [{ key: "repair|pager", line: "Repair - Page-R | 6:51", added_at: now - 3600, last_check: now - 600, status: "not_found" }];

  constructor() {
    CATALOG.slice(0, 11).forEach(([artist, title, release, bpm, key, length], i) => {
      const verdict = i === 3 ? "unsure" : "ok";
      this.tracks.push(this.track(artist, title, release, bpm, key, length, now - (i + 1) * 86400, verdict));
    });
    const mk = (name: string, files: string[], synced: boolean, age: number) => {
      const fs = new Set(files.map((f) => this.tracks[Number(f)].path.split("/").pop()!));
      this.pl.set(name, { files: fs, usb: synced ? new Set(fs) : new Set(), created: now - age, updated: now - age });
    };
    mk("sunday warmup", ["0", "1", "2"], false, 1000);
    mk("friday", ["3", "4"], false, 5000);
    mk("basement 130+", ["10", "9"], true, 9000);
    mk("late summer rollers", ["5", "6"], true, 12000);
    mk("for mom's kitchen", ["0", "3", "6"], true, 20000);
    mk("dub techno, slow", ["9"], true, 40000);
  }

  private track(artist: string, title: string, release: string | null, bpm: number | null, key: string | null,
    length: number, added: number, verdict = "ok"): Track {
    return { key: trackKey(artist, title), artist, title, path: `/Users/you/Music/tarab/HQ/${artist} - ${title}.flac`,
      tier: 3, verdict, note: verdict === "unsure" ? "probably another edit (0.86)" : "matches official audio",
      length, source: "peer", added_at: added, bpm, musical_key: key, release };
  }

  private emit(m: EventMessage) { for (const h of this.handlers) h(m); }
  private emitJob(j: Job) { this.emit({ kind: "job", at: Date.now() / 1000, ...j }); }

  async connect() {}
  subscribe(h: (m: EventMessage) => void) { this.handlers.add(h); return () => this.handlers.delete(h); }

  async status(): Promise<Status> {
    return { version: "mock", setup_done: true, username: "jon", slskd_installed: true,
      slskd: { running: true, pid: 1, connected: true, logged_in: true, state: "Connected, LoggedIn", error: "" },
      queue: this.jobsList.filter((j) => j.status === "queued" || j.status === "running").length };
  }
  async settings() { return { ...this.settingsData }; }
  async saveSettings(p: Partial<Settings>) { Object.assign(this.settingsData, p); return { ...this.settingsData }; }
  async setup() { await sleep(800); return { logged_in: true, error: "", state: "Connected, LoggedIn" }; }
  async library() { return [...this.tracks]; }
  async verdict(key: string, v: "ok" | "wrong") {
    const t = this.tracks.find((t) => t.key === key);
    if (!t) return;
    if (v === "ok") t.verdict = "ok"; else this.tracks = this.tracks.filter((x) => x !== t);
  }
  async importFolder() { return { imported: 0, folder: this.settingsData.hq_dir }; }
  async makeLq() { return { files: [] }; }
  async jobs() { return [...this.jobsList]; }
  async clearJobs() {
    this.jobsList = this.jobsList.filter((j) => j.status === "queued" || j.status === "running");
    return [...this.jobsList];
  }

  async get(body: GetBody): Promise<{ jobs: Job[] }> {
    let lines: string[] = [];
    if (body.url) {
      await sleep(400);
      lines = ["Mr. Fingers - Can You Feel It | 5:21", "Floating Points - LesAlpx | 6:40", "Repair - Page-R [SUS006] | 6:51"];
    } else if (body.release) {
      lines = SUGGEST_TRACKS.filter(([, , r]) => r && body.release!.toLowerCase().includes(r.toLowerCase()))
        .map(([a, t, , l]) => `${a} - ${t} | ${Math.floor(l / 60)}:${String(l % 60).padStart(2, "0")}`);
    } else {
      lines = (body.text || "").split("\n").map((l) => l.trim()).filter(Boolean);
    }
    if (!lines.length) throw new Error("no tracks given");
    const added: Job[] = lines.map((query) => ({ id: this.ids++, query, status: "queued" as const, message: "",
      group: null, buy_url: null, result: null, added_at: Date.now() / 1000 }));
    this.jobsList.push(...added);
    added.forEach((j) => this.emitJob(j));
    this.run();
    return { jobs: added };
  }

  private running = false;
  private async run() {
    if (this.running) return;
    this.running = true;
    for (;;) {
      const j = this.jobsList.find((j) => j.status === "queued");
      if (!j) break;
      await sleep(700);
      j.status = "running"; j.message = "searching"; this.emitJob(j);
      await sleep(900);
      const { artist, title } = splitQuery(j.query);
      const rare = /page-r/i.test(title);
      if (rare) {
        j.status = "not_found"; j.message = "not shared yet";
        j.result = { query: j.query, status: "not_found", path: null, tier: null, verdict: null, note: "3 peers responded, no matching files", needs_listen: false };
        this.emitJob(j); continue;
      }
      for (let p = 0; p <= 100; p += 7) {
        await sleep(140);
        this.emit({ kind: "event", job: j.id, at: Date.now() / 1000,
          event: { kind: "progress", query: j.query, message: `InProgress ${p}%`, data: { state: "InProgress", percent: Math.min(p, 100) } } });
      }
      const hit = CATALOG.find(([a, t]) => a === artist && t === title);
      const t = this.track(artist, title, hit?.[2] ?? null, hit?.[3] ?? null, hit?.[4] ?? null, hit?.[5] ?? 300, Date.now() / 1000);
      this.tracks = [t, ...this.tracks.filter((x) => x.key !== t.key)];
      j.status = "ok"; j.message = t.path;
      j.result = { query: j.query, status: "ok", path: t.path, tier: "lossless", verdict: "ok", note: "", needs_listen: false };
      this.emitJob(j);
    }
    this.running = false;
  }

  async suggest(q: string, signal?: AbortSignal): Promise<Suggestions> {
    await sleep(180);
    if (signal?.aborted) throw new DOMException("aborted", "AbortError");
    const s = q.trim().toLowerCase();
    if (/^https?:\/\//.test(s)) {
      await sleep(400);
      const service = s.includes("spotify") ? "spotify" : s.includes("apple") ? "apple music" : s.includes("soundcloud")
        ? "soundcloud" : s.includes("discogs") ? "discogs" : s.includes("bandcamp") ? "bandcamp" : "";
      if (!service) return { artists: [], releases: [], tracks: [], link: null };
      return { artists: [], releases: [], tracks: [], link: { service, kind: "playlist", url: q.trim(), title: "late night", artist: "various", tracks: 3 } };
    }
    if (s.length < 2) return { artists: [], releases: [], tracks: [] };
    const has = (x: string) => x.toLowerCase().includes(s);
    return {
      artists: SUGGEST_ARTISTS.filter(has).slice(0, 3).map((name, i) => ({ id: i + 1, name, picture: null, url: null })),
      releases: SUGGEST_RELEASES.filter(([a, t]) => has(a) || has(t)).slice(0, 4)
        .map(([artist, title, year], i) => ({ id: i + 1, artist, title, year, cover: null, url: null, source: "Deezer" })),
      tracks: SUGGEST_TRACKS.filter(([a, t]) => has(a) || has(t)).slice(0, 5).map(([artist, title, release, length], i) => ({
        id: i + 1, artist, title, release, length, in_library: this.tracks.some((t) => t.key === trackKey(artist, title)),
        query: `${artist} - ${title} | ${Math.floor(length / 60)}:${String(length % 60).padStart(2, "0")}` })),
    };
  }

  async artistReleases(id: number | string): Promise<Suggestions> {
    await sleep(200);
    const name = SUGGEST_ARTISTS[Number(id) - 1] ?? "";
    return { artists: [], tracks: [], releases: SUGGEST_RELEASES.filter(([a]) => a === name)
      .map(([artist, title, year], i) => ({ id: i + 1, artist, title, year, cover: null, url: null, source: "Deezer" })) };
  }

  private describe(name: string): Playlist {
    const p = this.pl.get(name)!;
    const same = p.files.size === p.usb.size && [...p.files].every((f) => p.usb.has(f));
    return { name, path: `${this.settingsData.playlists_dir}/${name}`, synced: this.settingsData.usb_dir ? same : null,
      created_at: p.created, updated_at: p.updated, count: p.files.size };
  }
  private list(): Playlist[] {
    return [...this.pl.keys()].map((n) => this.describe(n)).sort((a, b) => b.created_at - a.created_at);
  }
  private announce() { this.emit({ kind: "playlists", playlists: this.list(), at: Date.now() / 1000 }); }

  async playlists(): Promise<PlaylistsReply> {
    return { playlists: this.list(), usb: this.settingsData.usb_dir, usb_present: !!this.settingsData.usb_dir };
  }
  async createPlaylist(name: string) {
    name = name.trim();
    if (!name) throw new Error("a playlist needs a name");
    if (this.pl.has(name)) throw new Error(`a playlist called ${name} already exists`);
    this.pl.set(name, { files: new Set(), usb: new Set(), created: Date.now() / 1000, updated: Date.now() / 1000 });
    this.announce();
    return this.describe(name);
  }
  async renamePlaylist(name: string, newName: string) {
    const p = this.pl.get(name);
    if (!p) throw new Error(`no playlist called ${name}`);
    this.pl.delete(name); this.pl.set(newName.trim(), p); this.announce();
    return this.describe(newName.trim());
  }
  async addToPlaylist(name: string, keys: string[]) {
    const p = this.pl.get(name);
    if (!p) throw new Error(`no playlist called ${name}`);
    for (const k of keys) { const t = this.tracks.find((t) => t.key === k); if (t) p.files.add(t.path.split("/").pop()!); }
    p.updated = Date.now() / 1000; this.announce();
    return this.describe(name);
  }
  async removeFromPlaylist(name: string, files: string[]) {
    const p = this.pl.get(name);
    if (!p) throw new Error(`no playlist called ${name}`);
    files.forEach((f) => p.files.delete(f)); p.updated = Date.now() / 1000; this.announce();
    return this.describe(name);
  }
  async syncPlaylist(name: string) {
    const p = this.pl.get(name);
    if (!p) throw new Error(`no playlist called ${name}`);
    await sleep(500); p.usb = new Set(p.files); this.announce();
    return this.describe(name);
  }
  async playlistTracks(name: string) {
    const p = this.pl.get(name);
    if (!p) return [];
    return [...p.files].sort().map((f) => this.tracks.find((t) => t.path.endsWith("/" + f))).filter((t): t is Track => !!t);
  }
  async wishlist() { return [...this.wishes]; }
  async addWish(text: string) {
    text.split("\n").map((l) => l.trim()).filter(Boolean).forEach((line) => {
      const { artist, title } = splitQuery(line);
      this.wishes.push({ key: trackKey(artist, title), line, added_at: Date.now() / 1000, last_check: null, status: null });
    });
    return [...this.wishes];
  }
  async removeWish(key: string) { this.wishes = this.wishes.filter((w) => w.key !== key); return [...this.wishes]; }
}
