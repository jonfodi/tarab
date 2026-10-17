<script lang="ts">
  // One input for names and links. Suggestions grouped as artist / releases / tracks; a link shows one action.
  // ↑↓ moves, Enter takes the highlighted action, Escape closes, ⌘K focuses.
  import Avatar from "./Avatar.svelte";
  import Ember from "./Ember.svelte";
  import { engine } from "../lib/engine";
  import { fmtTime, isLink, gradient } from "../lib/format";
  import type { ArtistSuggestion, LinkSuggestion, ReleaseSuggestion, Suggestions, TrackSuggestion } from "../lib/types";

  let { onget }: { onget: (body: { text?: string; url?: string; release?: string }) => Promise<void> } = $props();

  type Item =
    | { kind: "artist"; a: ArtistSuggestion } | { kind: "release"; r: ReleaseSuggestion }
    | { kind: "track"; t: TrackSuggestion } | { kind: "link"; l: LinkSuggestion };

  let input: HTMLInputElement | undefined = $state();
  let text = $state("");
  let open = $state(false);
  let busy = $state(false);
  let failed = $state("");
  let result = $state<Suggestions | null>(null);
  let highlight = $state(0);
  let artistName = $state("");   // set after `open →`: the dropdown shows that artist's releases
  let ctrl: AbortController | null = null;
  let timer: ReturnType<typeof setTimeout> | undefined;

  const items = $derived.by((): Item[] => {
    if (!result) return [];
    if (result.link) return [{ kind: "link", l: result.link }];
    return [
      ...result.artists.map((a) => ({ kind: "artist", a }) as Item),
      ...result.releases.map((r) => ({ kind: "release", r }) as Item),
      ...result.tracks.map((t) => ({ kind: "track", t }) as Item),
    ];
  });
  const groups = $derived.by(() => {
    const g: { label: string; items: { item: Item; index: number }[] }[] = [];
    items.forEach((item, index) => {
      const label = item.kind === "artist" ? "artist" : item.kind === "release" ? "releases" : item.kind === "track" ? "tracks" : "link";
      const last = g[g.length - 1];
      if (last && last.label === label) last.items.push({ item, index }); else g.push({ label, items: [{ item, index }] });
    });
    return g;
  });

  function schedule() {
    clearTimeout(timer);
    artistName = "";
    const q = text.trim();
    failed = "";
    if (q.length < 2) { result = null; busy = false; ctrl?.abort(); return; }
    timer = setTimeout(() => lookup(q), isLink(q) ? 0 : 180);
  }
  async function lookup(q: string) {
    ctrl?.abort();
    ctrl = new AbortController();
    busy = true;
    try {
      const r = await engine.suggest(q, ctrl.signal);
      if (isLink(q) && !r.link) { result = null; failed = "couldn't read that link · try another"; }
      else { result = r; highlight = 0; open = true; }
    } catch (e) {
      if ((e as Error).name !== "AbortError") { result = null; failed = "couldn't search · try again"; }
    } finally { if (!ctrl?.signal.aborted) busy = false; }
  }

  async function openArtist(a: ArtistSuggestion) {
    ctrl?.abort();
    ctrl = new AbortController();
    busy = true;
    try {
      result = await engine.artistReleases(a.id, ctrl.signal);
      artistName = a.name;
      highlight = 0;
    } finally { busy = false; }
  }

  async function act(item: Item) {
    if (item.kind === "artist") return openArtist(item.a);
    const body = item.kind === "track" ? { text: item.t.query }
      : item.kind === "link" ? { url: item.l.url }
      : item.r.url ? { url: item.r.url } : { release: `${item.r.artist} - ${item.r.title}` };
    close();
    text = "";
    await onget(body);
  }

  function close() { open = false; }
  function keydown(e: KeyboardEvent) {
    if (e.key === "Escape") { close(); input?.blur(); return; }
    if (!open || !items.length) {
      if (e.key === "Enter" && text.trim()) {
        // No suggestion yet: a typed "Artist - Title" line still works.
        const q = text.trim();
        if (isLink(q)) return; else if (q.includes(" - ")) { text = ""; onget({ text: q }); }
      }
      return;
    }
    if (e.key === "ArrowDown") { e.preventDefault(); highlight = (highlight + 1) % items.length; }
    else if (e.key === "ArrowUp") { e.preventDefault(); highlight = (highlight - 1 + items.length) % items.length; }
    else if (e.key === "Enter") { e.preventDefault(); act(items[highlight]); }
  }
  function globalKey(e: KeyboardEvent) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); input?.focus(); input?.select(); }
  }
</script>

<svelte:window onkeydown={globalKey} onclick={(e) => { if (!(e.target as HTMLElement).closest(".search")) close(); }} />

<div class="search" role="combobox" aria-expanded={open} aria-haspopup="listbox" aria-controls="suggestions">
  <label class="bar">
    <svg width="18" height="18" viewBox="0 0 16 16" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M11 11l3.5 3.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>
    <span class="sr-only">search</span>
    <input bind:this={input} bind:value={text} oninput={schedule} onfocus={() => result && (open = true)} onkeydown={keydown}
      placeholder="search, or paste a link to a playlist" autocomplete="off" spellcheck="false" aria-autocomplete="list" aria-controls="suggestions" />
    {#if busy}<Ember on size={7} label="searching" />{:else}<kbd>⌘K</kbd>{/if}
  </label>
  {#if failed}<p class="failed"><span class="failed-word">{failed.split(" · ")[0]}</span> · {failed.split(" · ")[1]}</p>{/if}

  {#if open && items.length}
    <div class="drop" id="suggestions" role="listbox">
      {#if artistName}<div class="group"><span class="g">{artistName} · releases</span></div>{/if}
      {#each groups as group (group.label)}
        <div class="group">
          {#if !artistName}<span class="g">{group.label}</span>{/if}
          {#each group.items as { item, index } (index)}
            <button type="button" class="item" class:hl={index === highlight} role="option" aria-selected={index === highlight}
              onmouseenter={() => (highlight = index)} onclick={() => act(item)}>
              {#if item.kind === "artist"}
                <Avatar name={item.a.name} picture={item.a.picture} size={28} />
                <span class="main">{item.a.name}</span>
                <span class="act">open →</span>
              {:else if item.kind === "release"}
                <span class="cover" style:background={item.r.cover ? `url(${item.r.cover}) center/cover` : gradient(item.r.title, "cover")}></span>
                <span class="main"><span class="t">{item.r.title}</span><span class="sub">{item.r.artist}{item.r.year ? ` · ${item.r.year}` : ""}</span></span>
                <span class="act">get</span>
              {:else if item.kind === "track"}
                <span class="main"><span class="t">{item.t.title}</span><span class="sub">{item.t.artist}{item.t.length ? ` · ${fmtTime(item.t.length)}` : ""}</span></span>
                {#if item.t.in_library}<span class="have"><span class="dot"></span>in your library</span>{:else}<span class="act">get</span>{/if}
              {:else}
                <span class="main"><span class="t">{item.l.title ?? item.l.url}</span>
                  <span class="sub">{item.l.service} {item.l.kind}{item.l.tracks != null ? ` · ${item.l.tracks} ${item.l.tracks === 1 ? "track" : "tracks"}` : ""}</span></span>
                <span class="act">get</span>
              {/if}
            </button>
          {/each}
        </div>
      {/each}
    </div>
  {/if}
</div>

<style>
  .search { position: relative; }
  .bar { display: flex; align-items: center; gap: 14px; border-bottom: 1px solid var(--border); padding: 0 var(--sp-1); color: var(--text-dim);
    transition: border-color var(--t-fast) var(--ease); }
  .bar:focus-within { border-bottom-color: var(--ember); }
  input { flex: 1; min-width: 0; background: transparent; border: 0; border-radius: 0; padding: 18px 0; font-size: var(--fs-search);
    letter-spacing: -0.01em; color: var(--text); }
  input:focus-visible { outline: none; }
  kbd { font: inherit; font-size: var(--fs-meta); color: var(--text-dim); border: 1px solid var(--line-strong); border-radius: var(--r-sm); padding: 2px 6px; }
  .failed { margin: var(--sp-2) var(--sp-1) 0; font-size: var(--fs-small); color: var(--text-dim); }
  .drop { position: absolute; left: 0; right: 0; top: 100%; z-index: 10; margin-top: var(--sp-2); padding: var(--sp-2); max-height: 60vh; overflow-y: auto;
    border-radius: var(--r-lg); background: var(--surface-2); box-shadow: 0 20px 40px rgba(0, 0, 0, 0.5), 0 0 0 1px var(--line-strong); }
  .group + .group { margin-top: var(--sp-2); }
  .g { display: block; padding: var(--sp-1) var(--sp-3); font-size: var(--fs-meta); color: var(--text-dim); }
  .item { display: flex; align-items: center; gap: var(--sp-3); width: 100%; padding: var(--sp-2) var(--sp-3); border-radius: var(--r-md);
    text-align: left; color: var(--text); }
  .item.hl { background: var(--ember-soft); }
  .main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
  .t, .main { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .sub { font-size: var(--fs-small); color: var(--text-dim); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .cover { flex: none; width: 28px; height: 28px; border-radius: var(--r-sm); }
  .act { color: var(--text-dim); font-size: var(--fs-small); flex: none; }
  .item.hl .act { color: var(--ember); }
  .have { display: flex; align-items: center; gap: 6px; font-size: var(--fs-small); color: var(--text-dim); flex: none; }
  .dot { width: 7px; height: 7px; border-radius: var(--r-full); background: var(--synced); }
</style>
