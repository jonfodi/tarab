<script lang="ts">
  // home: search → playlists shelf → tracks. The download flow, as fast as possible.
  import PlaylistTile from "../components/PlaylistTile.svelte";
  import SearchBar from "../components/SearchBar.svelte";
  import TrackTable from "../components/TrackTable.svelte";
  import { engine } from "../lib/engine";
  import { app, jobs, refreshLibrary, refreshPlaylists, rows, selection, type Row, type Sort } from "../lib/store.svelte";
  import type { Track } from "../lib/types";

  const SORTS: Sort[] = ["newest", "bpm", "key", "title", "artist"];
  const owner = $derived(app.status?.username || "you");

  let openPlaylist = $state<string | null>(null);
  let playlistTracks = $state<Track[]>([]);
  let creating = $state(false);
  let newName = $state("");
  let syncing = $state<string | null>(null);
  let problem = $state("");
  let undo = $state<{ playlist: string; files: string[]; keys: string[]; timer: ReturnType<typeof setTimeout> } | null>(null);

  const tableRows = $derived(openPlaylist ? rows(playlistTracks, app.sort).filter((r) => r.track) : rows(app.tracks, app.sort));

  async function get(body: { text?: string; url?: string; release?: string }) {
    problem = "";
    try {
      const r = await engine.get(body);
      r.jobs.forEach((j) => jobs.set(j.id, j));
      window.scrollTo({ top: 0 });
    } catch (e) { problem = `couldn't start · ${String((e as Error).message || e)}`; }
  }

  async function retry(row: Row) {
    if (!row.job) return;
    jobs.delete(row.job.id);
    await get({ text: row.job.query });
  }

  async function add(name: string, keys: string[]) {
    if (!keys.length) return;
    try { await engine.addToPlaylist(name, keys); await refreshPlaylists(); if (openPlaylist === name) await loadPlaylist(name); }
    catch (e) { problem = `couldn't add · ${String((e as Error).message || e)}`; }
  }

  async function remove(keys: string[]) {
    if (!openPlaylist) return;
    const name = openPlaylist;
    const files = playlistTracks.filter((t) => keys.includes(t.key)).map((t) => t.path.split("/").pop()!);
    await engine.removeFromPlaylist(name, files);
    selection.clear();
    await Promise.all([refreshPlaylists(), loadPlaylist(name)]);
    if (undo) clearTimeout(undo.timer);
    undo = { playlist: name, files, keys, timer: setTimeout(() => (undo = null), 6000) };
  }
  async function undoRemove() {
    if (!undo) return;
    clearTimeout(undo.timer);
    const u = undo; undo = null;
    await engine.addToPlaylist(u.playlist, u.keys);
    await Promise.all([refreshPlaylists(), openPlaylist === u.playlist ? loadPlaylist(u.playlist) : Promise.resolve()]);
  }

  async function loadPlaylist(name: string) { playlistTracks = await engine.playlistTracks(name); }
  async function toggle(name: string) {
    selection.clear();
    if (openPlaylist === name) { openPlaylist = null; return; }
    openPlaylist = name;
    await loadPlaylist(name);
  }
  async function sync(name: string) {
    syncing = name;
    try { await engine.syncPlaylist(name); await refreshPlaylists(); }
    catch (e) { problem = `couldn't sync · ${String((e as Error).message || e)}`; }
    finally { syncing = null; }
  }
  async function create() {
    const name = newName.trim();
    if (!name) { creating = false; return; }
    try { await engine.createPlaylist(name); await refreshPlaylists(); newName = ""; creating = false; }
    catch (e) { problem = `couldn't create · ${String((e as Error).message || e)}`; }
  }
  $effect(() => { if (!app.playlists.some((p) => p.name === openPlaylist)) openPlaylist = null; });
  $effect(() => { if (openPlaylist && !app.tracks.length) refreshLibrary(); });
</script>

<div class="page">
  <SearchBar onget={get} />
  {#if problem}<p class="problem"><span class="failed-word">{problem.split(" · ")[0]}</span> · {problem.split(" · ").slice(1).join(" · ")}</p>{/if}

  <section class="playlists">
    <h2>playlists</h2>
    <div class="shelf" class:dragging={app.dragging > 0}>
      {#each app.playlists as p (p.name)}
        <PlaylistTile playlist={p} {owner} selected={openPlaylist === p.name} busy={syncing === p.name}
          onopen={() => toggle(p.name)} ondrop={(keys) => add(p.name, keys)}
          onsync={app.usb && app.usbPresent ? () => sync(p.name) : undefined} />
      {/each}
      {#if creating}
        <form class="new" onsubmit={(e) => { e.preventDefault(); create(); }}>
          <!-- svelte-ignore a11y_autofocus -->
          <input bind:value={newName} placeholder="name" autofocus onblur={create} onkeydown={(e) => { if (e.key === "Escape") { newName = ""; creating = false; } }} />
        </form>
      {:else}
        <button type="button" class="new" onclick={() => (creating = true)}><span class="plus">+</span>new playlist</button>
      {/if}
    </div>
  </section>

  <section class="tracks">
    <div class="bar">
      {#if openPlaylist}
        <h1>{openPlaylist}</h1>
        <span class="dim">·</span>
        <button class="link" onclick={() => toggle(openPlaylist!)}>all tracks</button>
      {:else}
        <h1>tracks</h1>
      {/if}
      {#if undo}
        <span class="undo">removed from {undo.playlist} · <button class="link" onclick={undoRemove}>undo</button></span>
      {/if}
      <span class="sort">sort:
        {#each SORTS as s, i}{#if i}{" · "}{/if}<button class="link" class:on={app.sort === s} onclick={() => (app.sort = s)}>{s}</button>{/each}
      </span>
    </div>
    <TrackTable rows={tableRows} playlists={app.playlists} onadd={add} onretry={retry}
      onremove={openPlaylist ? remove : undefined} removeLabel={openPlaylist ? `remove from ${openPlaylist}` : ""}
      empty={openPlaylist ? "no tracks here yet · drag some in" : "no tracks yet · search above to get one"} />
  </section>
</div>

<style>
  .page { max-width: 1240px; margin: 0 auto; padding: var(--sp-6) var(--sp-8) var(--sp-12); display: flex; flex-direction: column; gap: var(--sp-8); }
  .problem { margin: calc(-1 * var(--sp-6)) 0 0; font-size: var(--fs-small); color: var(--text-dim); }
  .playlists { display: flex; flex-direction: column; gap: var(--sp-3); }
  .shelf { display: flex; gap: 14px; overflow-x: auto; padding: 4px 4px 6px; margin: -4px -4px 0;
    -webkit-mask-image: linear-gradient(90deg, #000 88%, transparent); mask-image: linear-gradient(90deg, #000 88%, transparent); }
  .shelf.dragging { -webkit-mask-image: none; mask-image: none; }
  .new { flex: none; width: 176px; min-height: 196px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
    padding: var(--sp-3); border-radius: var(--r-lg); border: 1px dashed var(--border); color: var(--text-dim); font-size: var(--fs-small);
    transition: color var(--t-fast) var(--ease), border-color var(--t-fast) var(--ease); }
  button.new:hover { color: var(--text); border-color: var(--text-dim); }
  .plus { font-size: 20px; }
  form.new input { width: 100%; text-align: center; background: var(--surface); }
  .tracks { display: flex; flex-direction: column; }
  .bar { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--sp-3); margin-bottom: 14px; }
  .undo { font-size: var(--fs-small); color: var(--text-dim); }
  .sort { margin-left: auto; font-size: var(--fs-small); color: var(--text-dim); }
  .sort .link { font-size: inherit; }
  @media (max-width: 720px) { .page { padding: var(--sp-4) var(--sp-4) var(--sp-8); } }
</style>
