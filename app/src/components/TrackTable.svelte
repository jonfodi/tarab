<script lang="ts">
  // Sortable columns, click / ⌘-click / ⇧-click multi-select, dragging the selection as one chip,
  // and a context menu (or Enter) for the keyboard alternative: add to playlist…
  import { tick } from "svelte";
  import DragChip from "./DragChip.svelte";
  import TrackRow from "./TrackRow.svelte";
  import { app, selection, sel, type Row } from "../lib/store.svelte";
  import type { Playlist } from "../lib/types";

  let { rows, playlists = [], onadd, onremove, removeLabel = "", onretry, empty = "no tracks yet · search above to get one" }: {
    rows: Row[]; playlists?: Playlist[]; onadd?: (playlist: string, keys: string[]) => void;
    onremove?: (keys: string[]) => void; removeLabel?: string; onretry?: (row: Row) => void; empty?: string;
  } = $props();

  const ROW = 42;
  let viewport: HTMLDivElement | undefined = $state();
  let chip: HTMLDivElement | undefined = $state();
  let top = $state(0);
  let height = $state(800);
  let menu = $state<{ x: number; y: number } | null>(null);
  let dragCount = $state(0);
  let focusIndex = $state(-1);

  // Virtualized: only the rows in view (plus a margin) are in the DOM. The page scrolls, not the table.
  const start = $derived(Math.max(0, Math.floor(top / ROW) - 6));
  const end = $derived(Math.min(rows.length, Math.ceil((top + height) / ROW) + 6));
  const visible = $derived(rows.slice(start, end));

  function measure() {
    if (!viewport) return;
    const r = viewport.getBoundingClientRect();
    top = Math.max(0, -r.top);
    height = window.innerHeight;
  }
  $effect(() => {
    measure();
    window.addEventListener("scroll", measure, { passive: true });
    window.addEventListener("resize", measure);
    return () => { window.removeEventListener("scroll", measure); window.removeEventListener("resize", measure); };
  });

  const ids = $derived(rows.map((r) => r.id));
  const selectedKeys = () => rows.filter((r) => selection.has(r.id)).map((r) => r.key);

  function select(e: MouseEvent, row: Row, i: number) {
    if (e.button === 2 && selection.has(row.id)) return;   // right-click keeps the selection
    const meta = e.metaKey || e.ctrlKey;
    if (e.shiftKey && sel.anchor) {
      const a = ids.indexOf(sel.anchor);
      if (!meta) selection.clear();
      const [lo, hi] = a < i ? [a, i] : [i, a];
      for (let k = lo; k <= hi; k++) selection.add(ids[k]);
    } else if (meta) {
      if (selection.has(row.id)) selection.delete(row.id); else selection.add(row.id);
      sel.anchor = row.id;
    } else {
      selection.clear();
      selection.add(row.id);
      sel.anchor = row.id;
    }
    focusIndex = i;
  }

  function dragstart(e: DragEvent, row: Row) {
    if (!selection.has(row.id)) { selection.clear(); selection.add(row.id); sel.anchor = row.id; }
    const keys = selectedKeys();
    e.dataTransfer!.setData("application/x-tarab-tracks", JSON.stringify(keys));
    e.dataTransfer!.effectAllowed = "copy";
    dragCount = keys.length;
    app.dragging = keys.length;
    if (chip) e.dataTransfer!.setDragImage(chip, 20, 20);
  }
  function dragend() { app.dragging = 0; dragCount = 0; }

  function context(e: MouseEvent, row: Row, i: number) {
    e.preventDefault();
    if (!selection.has(row.id)) select(e, row, i);
    openMenu(e.clientX, e.clientY);
  }
  async function openMenu(x: number, y: number) {
    if (!selection.size) return;
    menu = { x, y };
    await tick();
    (document.querySelector(".menu button") as HTMLButtonElement | null)?.focus();
  }
  function closeMenu() { menu = null; }

  function keydown(e: KeyboardEvent) {
    if (!rows.length) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      const i = Math.max(0, Math.min(rows.length - 1, focusIndex + (e.key === "ArrowDown" ? 1 : -1)));
      const row = rows[i];
      if (e.shiftKey && sel.anchor) {
        const a = ids.indexOf(sel.anchor);
        selection.clear();
        const [lo, hi] = a < i ? [a, i] : [i, a];
        for (let k = lo; k <= hi; k++) selection.add(ids[k]);
      } else { selection.clear(); selection.add(row.id); sel.anchor = row.id; }
      focusIndex = i;
      scrollTo(i);
    } else if (e.key === "Enter" && selection.size) {
      e.preventDefault();
      const el = viewport?.querySelector<HTMLElement>(`[data-i="${focusIndex}"]`);
      const r = el?.getBoundingClientRect();
      openMenu(r ? r.left + 200 : 200, r ? r.bottom : 200);
    } else if (e.key === "Escape") { selection.clear(); closeMenu(); }
    else if ((e.metaKey || e.ctrlKey) && e.key === "a") { e.preventDefault(); ids.forEach((id) => selection.add(id)); }
  }
  function scrollTo(i: number) {
    if (!viewport) return;
    const y = viewport.getBoundingClientRect().top + window.scrollY + i * ROW;
    if (y < window.scrollY + 80) window.scrollTo({ top: y - 80 });
    else if (y + ROW > window.scrollY + window.innerHeight - 20) window.scrollTo({ top: y + ROW - window.innerHeight + 20 });
  }
</script>

<svelte:window onclick={closeMenu} onkeydown={(e) => e.key === "Escape" && closeMenu()} />

<div class="table" style:--cols="minmax(0, 1.6fr) minmax(0, 1.3fr) minmax(0, 1.4fr) 48px 40px 52px 210px">
  <div class="head" role="row">
    <span>title</span><span>artist</span><span>release</span><span>bpm</span><span>key</span><span>time</span><span>status</span>
  </div>
  {#if rows.length === 0}
    <p class="empty">{empty}</p>
  {:else}
    <div class="body" bind:this={viewport} style:height="{rows.length * ROW}px" role="grid" tabindex="0" aria-multiselectable="true"
      aria-rowcount={rows.length} onkeydown={keydown}>
      <div class="window" style:transform="translateY({start * ROW}px)">
        {#each visible as row, k (row.id)}
          {@const i = start + k}
          <div data-i={i}>
            <TrackRow {row} selected={selection.has(row.id)} {onretry}
              onpointerdown={(e) => select(e, row, i)} oncontextmenu={(e) => context(e, row, i)}
              ondragstart={(e) => dragstart(e, row)} ondragend={dragend} />
          </div>
        {/each}
      </div>
    </div>
  {/if}
</div>

<div class="chip-holder" aria-hidden="true"><div bind:this={chip}>{#if dragCount}<DragChip count={dragCount} />{/if}</div></div>

{#if menu}
  <div class="menu" role="menu" tabindex="-1" style:left="{Math.min(menu.x, window.innerWidth - 240)}px" style:top="{Math.min(menu.y, window.innerHeight - 40 - 32 * (playlists.length + 2))}px"
    onclick={(e) => e.stopPropagation()} onkeydown={(e) => { if (e.key === "Escape") closeMenu(); }}>
    <span class="menu-title">add to playlist</span>
    {#if playlists.length === 0}<span class="menu-empty">no playlists yet</span>{/if}
    {#each playlists as p (p.name)}
      <button role="menuitem" onclick={() => { onadd?.(p.name, selectedKeys()); closeMenu(); }}>{p.name}</button>
    {/each}
    {#if onremove && removeLabel}
      <button role="menuitem" class="remove" onclick={() => { onremove(selectedKeys()); closeMenu(); }}>{removeLabel}</button>
    {/if}
  </div>
{/if}

<style>
  .table { min-width: 0; overflow-x: auto; }
  .head { display: grid; grid-template-columns: var(--cols); gap: var(--sp-3); align-items: center; padding: var(--sp-2) 10px;
    font-size: var(--fs-meta); color: var(--text-dim); border-bottom: 1px solid var(--line-strong); min-width: 880px; }
  .body { position: relative; min-width: 880px; outline: none; }
  .body:focus-visible { box-shadow: inset 0 0 0 1px var(--ember); }
  .window { position: absolute; left: 0; right: 0; top: 0; will-change: transform; }
  .chip-holder { position: fixed; top: -200px; left: -200px; pointer-events: none; }
  .menu { position: fixed; z-index: 20; display: flex; flex-direction: column; min-width: 200px; padding: var(--sp-2);
    border-radius: var(--r-md); background: var(--surface-2); box-shadow: 0 14px 30px rgba(0, 0, 0, 0.55), 0 0 0 1px var(--line-strong); }
  .menu-title, .menu-empty { font-size: var(--fs-meta); color: var(--text-dim); padding: var(--sp-1) var(--sp-2); }
  .menu-empty { color: var(--text-faint); }
  .menu button { text-align: left; padding: 6px var(--sp-2); border-radius: var(--r-sm); color: var(--text);
    white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .menu button:hover, .menu button:focus-visible { background: var(--ember-soft); outline: none; }
  .menu .remove { margin-top: var(--sp-1); border-top: 1px solid var(--line-strong); border-radius: 0; padding-top: var(--sp-2); color: var(--text-dim); }
</style>
