<script lang="ts">
  // cover · name · owner avatar + sync dot. A drop target for tracks. Nothing else on it.
  import Avatar from "./Avatar.svelte";
  import SyncDot from "./SyncDot.svelte";
  import { gradient } from "../lib/format";
  import type { Playlist } from "../lib/types";

  let { playlist, owner, selected = false, onopen, ondrop, onsync, busy = false }: {
    playlist: Playlist; owner: string; selected?: boolean; onopen?: () => void;
    ondrop?: (keys: string[]) => void; onsync?: () => void; busy?: boolean;
  } = $props();

  let over = $state(false);

  function drop(e: DragEvent) {
    e.preventDefault();
    over = false;
    const raw = e.dataTransfer?.getData("application/x-tarab-tracks");
    if (raw && ondrop) ondrop(JSON.parse(raw));
  }
  function dragover(e: DragEvent) {
    if (!e.dataTransfer?.types.includes("application/x-tarab-tracks")) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "copy";
    over = true;
  }
</script>

<button type="button" class="tile" class:over class:selected aria-label={playlist.name} aria-pressed={selected}
  onclick={onopen} ondragover={dragover} ondragenter={dragover} ondragleave={() => (over = false)} ondrop={drop}>
  <span class="cover" style:background={gradient(playlist.name, "cover")}></span>
  <span class="name" title={playlist.name}>{playlist.name}</span>
  <span class="row"><Avatar name={owner} size={16} label={owner === "you" ? "yours" : owner} /><SyncDot synced={playlist.synced} {onsync} {busy} /></span>
</button>

<style>
  .tile { position: relative; flex: none; width: 176px; display: flex; flex-direction: column; align-items: stretch; gap: var(--sp-2);
    padding: var(--sp-3); border-radius: var(--r-lg); background: var(--surface); border: 1px solid transparent; text-align: left;
    color: var(--text); transition: background var(--t-fast) var(--ease), border-color var(--t-fast) var(--ease), box-shadow var(--t-fast) var(--ease); }
  .tile:hover { background: var(--surface-2); }
  .tile.selected { background: var(--ember-soft); border-color: var(--ember-soft); }
  .tile.over { background: var(--ember-soft); border: 1px dashed var(--ember); box-shadow: 0 0 28px rgba(255, 179, 122, 0.2); }
  .cover { display: block; width: 100%; aspect-ratio: 1.3; border-radius: var(--r-md); pointer-events: none; }
  .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; pointer-events: none; }
  .row { display: flex; align-items: center; justify-content: space-between; }
</style>
