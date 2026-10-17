// The typed client for the local engine (`tarab serve`): bearer-token HTTP + the SSE /events stream.
// Outside Tauri (plain `pnpm dev` in a browser) the mock engine stands in, so the UI runs on its own.
import type { Backend, Engine, EventMessage, GetBody, Job, Playlist, PlaylistsReply, Settings, Status,
  Suggestions, Track, Wish } from "./types";
import { MockEngine } from "./mock";

class HttpEngine implements Engine {
  readonly mock = false;
  private base = "";
  private token = "";
  private handlers = new Set<(m: EventMessage) => void>();
  private es: EventSource | null = null;

  async connect(): Promise<void> {
    // Development: `pnpm dev` in a browser can talk to a running `tarab serve` via #/?engine=PORT:TOKEN
    const dev = /engine=(\d+):([\w-]+)/.exec(location.hash);
    if (dev) {
      this.base = `http://127.0.0.1:${dev[1]}`;
      this.token = dev[2];
      this.listen();
      return;
    }
    const { invoke } = await import("@tauri-apps/api/core");
    for (;;) {
      try {
        const b = await invoke<Backend>("backend");
        this.base = `http://127.0.0.1:${b.port}`;
        this.token = b.token;
        this.listen();
        return;
      } catch (e) {
        if (String(e) !== "engine is starting") throw new Error(String(e));
        await new Promise((r) => setTimeout(r, 300));
      }
    }
  }

  private async api<T = any>(method: string, path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
    const r = await fetch(this.base + path, {
      method, signal,
      headers: { Authorization: `Bearer ${this.token}`, "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || r.statusText);
    return data;
  }

  private listen(): void {
    this.es = new EventSource(`${this.base}/events?token=${encodeURIComponent(this.token)}`);
    this.es.onmessage = (m) => {
      const msg = JSON.parse(m.data) as EventMessage;
      for (const h of this.handlers) h(msg);
    };
  }

  subscribe(handler: (m: EventMessage) => void): () => void {
    this.handlers.add(handler);
    return () => this.handlers.delete(handler);
  }

  status = () => this.api<Status>("GET", "/status");
  settings = () => this.api<Settings>("GET", "/settings");
  saveSettings = (patch: Partial<Settings>) => this.api<Settings>("PUT", "/settings", patch);
  setup = (body: Record<string, unknown>) => this.api("POST", "/setup", body);
  library = async () => (await this.api<{ tracks: Track[] }>("GET", "/library")).tracks;
  verdict = async (key: string, verdict: "ok" | "wrong") => { await this.api("POST", "/library/verdict", { key, verdict }); };
  importFolder = () => this.api("POST", "/library/import", {});
  makeLq = () => this.api("POST", "/lq", {});
  jobs = async () => (await this.api<{ jobs: Job[] }>("GET", "/jobs")).jobs;
  clearJobs = async () => (await this.api<{ jobs: Job[] }>("POST", "/jobs/clear", {})).jobs;
  get = (body: GetBody) => this.api<{ jobs: Job[] }>("POST", "/get", body);
  suggest = (q: string, signal?: AbortSignal) =>
    this.api<Suggestions>("GET", `/suggest?q=${encodeURIComponent(q)}`, undefined, signal);
  artistReleases = (id: number | string, signal?: AbortSignal) =>
    this.api<Suggestions>("GET", `/suggest?artist=${encodeURIComponent(String(id))}`, undefined, signal);
  playlists = () => this.api<PlaylistsReply>("GET", "/playlists");
  createPlaylist = (name: string) => this.api<Playlist>("POST", "/playlists", { name });
  renamePlaylist = (name: string, new_name: string) => this.api<Playlist>("POST", "/playlists/rename", { name, new_name });
  addToPlaylist = (name: string, keys: string[]) => this.api<Playlist>("POST", "/playlists/add", { name, keys });
  removeFromPlaylist = (name: string, files: string[]) => this.api<Playlist>("POST", "/playlists/remove", { name, files });
  syncPlaylist = (name: string) => this.api<Playlist>("POST", "/playlists/sync", { name });
  playlistTracks = async (name: string) =>
    (await this.api<{ tracks: Track[] }>("GET", `/playlists/tracks?name=${encodeURIComponent(name)}`)).tracks;
  wishlist = async () => (await this.api<{ wishes: Wish[] }>("GET", "/wishlist")).wishes;
  addWish = async (text: string) => (await this.api<{ wishes: Wish[] }>("POST", "/wishlist", { text })).wishes;
  removeWish = async (key: string) => (await this.api<{ wishes: Wish[] }>("DELETE", "/wishlist", { key })).wishes;
}

const inTauri = typeof window !== "undefined" && "__TAURI_INTERNALS__" in window;
const forceMock = typeof location !== "undefined" && location.hash.includes("mock");
const devEngine = typeof location !== "undefined" && location.hash.includes("engine=");

export const engine: Engine = (inTauri || devEngine) && !forceMock ? new HttpEngine() : new MockEngine();
