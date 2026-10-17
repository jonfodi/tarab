<script lang="ts">
  // title · artist · release · bpm · key · time · status. The status shows the state in place.
  import ProgressLine from "./ProgressLine.svelte";
  import Ember from "./Ember.svelte";
  import { fmtTime } from "../lib/format";
  import type { Row } from "../lib/store.svelte";

  let { row, selected = false, onretry, onpointerdown, oncontextmenu, ondragstart, ondragend, style = "" }: {
    row: Row; selected?: boolean; onretry?: (row: Row) => void;
    onpointerdown?: (e: MouseEvent) => void; oncontextmenu?: (e: MouseEvent) => void;
    ondragstart?: (e: DragEvent) => void; ondragend?: (e: DragEvent) => void; style?: string;
  } = $props();

  const detail = $derived(row.job?.result?.note || row.job?.message || "");
</script>

<div class="row" class:selected role="row" tabindex="-1" aria-selected={selected} draggable="true" {style}
  onmousedown={onpointerdown} oncontextmenu={oncontextmenu} {ondragstart} {ondragend}>
  <span class="cell title" title={row.title}>{row.title}</span>
  <span class="cell dim" title={row.artist}>{row.artist}</span>
  <span class="cell" class:dim={!!row.release} class:faint={!row.release} title={row.release ?? undefined}>{row.release ?? "–"}</span>
  <span class="cell num" class:faint={row.bpm == null}>{row.bpm ?? "–"}</span>
  <span class="cell num" class:faint={!row.musical_key}>{row.musical_key ?? "–"}</span>
  <span class="cell num dim" class:faint={!row.length}>{row.length ? fmtTime(row.length) : "–"}</span>
  <span class="cell status" title={detail || undefined}>
    {#if row.status === "queued"}
      <span class="faint">queued</span>
    {:else if row.status === "working"}
      <Ember on size={7} label="working" />
    {:else if row.status === "downloading"}
      <span class="meta">downloading · {Math.round(row.percent ?? 0)}%</span>
      <ProgressLine percent={row.percent} />
    {:else if row.status === "waiting"}
      <span class="dim">not shared yet · on your wishlist</span>
    {:else if row.status === "failed"}
      <span><span class="failed-word">couldn't download</span> · <button class="again" onclick={() => onretry?.(row)}>try again</button></span>
    {:else}
      <span class="dim">done</span>
    {/if}
  </span>
</div>

<style>
  .row { display: grid; grid-template-columns: var(--cols); gap: var(--sp-3); align-items: center; height: 42px;
    padding: 0 10px; border-bottom: 1px solid var(--line); user-select: none; cursor: default;
    transition: background var(--t-fast) var(--ease); }
  .row:hover { background: var(--surface); }
  .row.selected { background: var(--ember-soft); }
  .cell { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; min-width: 0; }
  .num { font-variant-numeric: tabular-nums; }
  .status { display: flex; flex-direction: column; gap: var(--sp-1); font-size: var(--fs-small); line-height: 1.35; white-space: normal; }
  .meta { font-size: var(--fs-meta); color: var(--text-dim); }
  .again { color: var(--text-dim); text-decoration: underline; text-decoration-color: var(--line-strong); }
  .again:hover { color: var(--text); }
</style>
