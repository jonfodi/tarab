<script lang="ts">
  // Green = the playlist matches the USB; hollow ring = not synced; faint ring = no USB to compare with.
  // The word is on hover only. When a sync is possible the dot is a button that does it.
  let { synced, onsync, busy = false }: { synced: boolean | null; onsync?: () => void; busy?: boolean } = $props();
  const word = $derived(busy ? "syncing" : synced === null ? "no usb folder" : synced ? "synced" : "not synced");
</script>

{#if synced === false && onsync}
  <button class="dot off" class:busy title="{word} · sync" aria-label="{word}, sync now" onclick={(e) => { e.stopPropagation(); e.preventDefault(); onsync(); }}></button>
{:else}
  <span class="dot" class:on={synced === true} class:off={synced === false} class:none={synced === null} title={word}
    role="img" aria-label={word}></span>
{/if}

<style>
  .dot { display: inline-block; width: 7px; height: 7px; flex: none; border-radius: var(--r-full);
    transition: background var(--t-base) var(--ease), border-color var(--t-base) var(--ease); }
  .dot.on { background: var(--synced); }
  .dot.off { border: 1px solid var(--text-dim); }
  .dot.none { border: 1px solid var(--text-faint); }
  button.dot { cursor: pointer; padding: 0; width: 7px; height: 7px; }
  button.dot:hover { border-color: var(--text); }
  button.dot.busy { border-color: var(--ember); box-shadow: var(--ember-glow); }
</style>
