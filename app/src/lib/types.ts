// Shapes served by the engine (core/src/tarab_core/server.py). Keep in step with the routes there.

export type Backend = { port: number; token: string };

export type SlskdStatus = { running: boolean; pid: number | null; connected: boolean; logged_in: boolean;
  state: string; error: string };
export type Status = { version: string; setup_done: boolean; username: string; slskd_installed: boolean;
  slskd: SlskdStatus; queue: number };

export type Settings = {
  hq_dir: string; lq_dir: string; make_lq: boolean; playlists_dir: string; usb_dir: string;
  soulseek_username: string; share_hq: boolean; max_uploads: number; max_upload_kbps: number;
  min_tier: number; check_identity: boolean; [k: string]: unknown;
};

export type JobStatus = "queued" | "running" | "ok" | "already" | "not_found" | "low_only" | "failed" | "error"
  | "dry_run";
export type JobResult = { query: string; status: string; path: string | null; tier: string | null;
  verdict: string | null; note: string; needs_listen: boolean };
export type Job = { id: number; query: string; status: JobStatus; message: string; group: string | null;
  buy_url: string | null; result: JobResult | null; added_at: number; percent?: number };

export type Track = { key: string; artist: string; title: string; path: string; tier: number; verdict: string;
  note: string | null; length: number | null; source: string | null; added_at: number;
  bpm: number | null; musical_key: string | null; release: string | null };

export type Wish = { key: string; line: string; added_at: number; last_check: number | null; status: string | null };

export type Playlist = { name: string; path: string; synced: boolean | null; created_at: number;
  updated_at: number; count: number };
export type PlaylistsReply = { playlists: Playlist[]; usb: string; usb_present: boolean };

export type ArtistSuggestion = { id: number; name: string; picture: string | null; url: string | null };
export type ReleaseSuggestion = { id: number | string; artist: string; title: string; year: string | null;
  cover: string | null; url: string | null; source: string };
export type TrackSuggestion = { id: number; artist: string; title: string; release: string | null;
  length: number | null; in_library: boolean; query: string };
export type LinkSuggestion = { service: string; kind: string; url: string; title?: string; artist?: string;
  tracks?: number };
export type Suggestions = { artists: ArtistSuggestion[]; releases: ReleaseSuggestion[]; tracks: TrackSuggestion[];
  link?: LinkSuggestion | null };

export type GetBody = { text?: string; url?: string; release?: string; title_first?: boolean; upgrade?: boolean };

export type EventMessage =
  | { kind: "job"; at: number } & Job
  | { kind: "event"; job: number; at: number; event: { kind: string; query: string; message: string; data: Record<string, any> } }
  | { kind: "setup" | "slskd" | "library"; message: string; at: number }
  | { kind: "playlists"; playlists: Playlist[]; at: number };

export interface Engine {
  readonly mock: boolean;
  connect(): Promise<void>;
  status(): Promise<Status>;
  settings(): Promise<Settings>;
  saveSettings(patch: Partial<Settings>): Promise<Settings>;
  setup(body: Record<string, unknown>): Promise<{ logged_in: boolean; error: string; state: string }>;
  library(): Promise<Track[]>;
  verdict(key: string, verdict: "ok" | "wrong"): Promise<void>;
  importFolder(): Promise<{ imported: number; folder: string }>;
  makeLq(): Promise<{ files: unknown[] }>;
  jobs(): Promise<Job[]>;
  clearJobs(): Promise<Job[]>;
  get(body: GetBody): Promise<{ jobs: Job[] }>;
  suggest(q: string, signal?: AbortSignal): Promise<Suggestions>;
  artistReleases(id: number | string, signal?: AbortSignal): Promise<Suggestions>;
  playlists(): Promise<PlaylistsReply>;
  createPlaylist(name: string): Promise<Playlist>;
  renamePlaylist(name: string, newName: string): Promise<Playlist>;
  addToPlaylist(name: string, keys: string[]): Promise<Playlist>;
  removeFromPlaylist(name: string, files: string[]): Promise<Playlist>;
  syncPlaylist(name: string): Promise<Playlist>;
  playlistTracks(name: string): Promise<Track[]>;
  wishlist(): Promise<Wish[]>;
  addWish(text: string): Promise<Wish[]>;
  removeWish(key: string): Promise<Wish[]>;
  subscribe(handler: (m: EventMessage) => void): () => void;
}
