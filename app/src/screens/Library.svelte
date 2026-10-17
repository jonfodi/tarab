<script lang="ts">
  // library: everything you have, plus the tracks to listen to and the wishlist (kept from the first app).
  import TrackTable from "../components/TrackTable.svelte";
  import { engine } from "../lib/engine";
  import { fmtTime } from "../lib/format";
  import { app, refreshLibrary, refreshPlaylists, rows } from "../lib/store.svelte";
  import type { Wish } from "../lib/types";

  let filter = $state("");
  let wishes = $state<Wish[]>([]);
  let wishLine = $state("");

  const filtered = $derived(rows(app.tracks.filter((t) => `${t.artist} ${t.title} ${t.release ?? ""}`.toLowerCase().includes(filter.toLowerCase())), app.sort)
    .filter((r) => r.track));
  const unsure = $derived(app.tracks.filter((t) => t.verdict === "unsure" || t.verdict === "unknown"));

  $effect(() => { refreshLibrary(); engine.wishlist().then((w) => (wishes = w)); });

  async function verdict(key: string, v: "ok" | "wrong") { await engine.verdict(key, v); await refreshLibrary(); }
  async function add(name: string, keys: string[]) { await engine.addToPlaylist(name, keys); await refreshPlaylists(); }
  async function addWish() { if (!wishLine.trim()) return; wishes = await engine.addWish(wishLine); wishLine = ""; }
</script>

<div class="page">
  <section>
    <div class="bar"><h1>tracks</h1><input bind:value={filter} placeholder="filter" aria-label="filter tracks" /></div>
    <TrackTable rows={filtered} playlists={app.playlists} onadd={add} empty={filter ? "nothing matches" : "no tracks yet · search on home to get one"} />
  </section>

  <section>
    <h2>listen</h2>
    {#if unsure.length === 0}
      <p class="empty">nothing to check</p>
    {:else}
      <ul class="list">
        {#each unsure as t (t.key)}
          <li>
            <span class="q">{t.artist} · {t.title}</span>
            <span class="dim">{t.note ?? ""}{t.length ? ` · ${fmtTime(t.length)}` : ""}</span>
            <span class="acts"><button class="pill" onclick={() => verdict(t.key, "ok")}>sounds right</button><button class="pill" onclick={() => verdict(t.key, "wrong")}>wrong track</button></span>
          </li>
        {/each}
      </ul>
    {/if}
  </section>

  <section>
    <h2>wishlist</h2>
    <form class="wish" onsubmit={(e) => { e.preventDefault(); addWish(); }}>
      <input bind:value={wishLine} placeholder="Artist - Title | m:ss" aria-label="add to wishlist" /><button class="pill">add</button>
    </form>
    {#if wishes.length === 0}
      <p class="empty">nothing waiting</p>
    {:else}
      <ul class="list">
        {#each wishes as w (w.key)}
          <li>
            <span class="q">{w.line}</span>
            <span class="dim">{w.last_check ? `checked ${new Date(w.last_check * 1000).toLocaleString().toLowerCase()}` : "not checked yet"} · looks again every 20 minutes</span>
            <span class="acts"><button class="link" onclick={async () => (wishes = await engine.removeWish(w.key))}>remove</button></span>
          </li>
        {/each}
      </ul>
    {/if}
  </section>
</div>

<style>
  .page { max-width: 1240px; margin: 0 auto; padding: var(--sp-6) var(--sp-8) var(--sp-12); display: flex; flex-direction: column; gap: var(--sp-12); }
  section { display: flex; flex-direction: column; gap: var(--sp-3); }
  .bar { display: flex; align-items: center; gap: var(--sp-4); }
  .bar input { width: 240px; }
  .list { list-style: none; margin: 0; padding: 0; }
  .list li { display: grid; grid-template-columns: 1fr auto; gap: var(--sp-1) var(--sp-4); padding: 10px 0; border-bottom: 1px solid var(--line); align-items: center; }
  .list .dim { grid-column: 1; font-size: var(--fs-small); }
  .acts { grid-column: 2; grid-row: 1 / span 2; display: flex; gap: var(--sp-2); }
  .wish { display: flex; gap: var(--sp-2); }
  .wish input { width: 320px; }
  @media (max-width: 720px) { .page { padding: var(--sp-4); } }
</style>
