<script lang="ts">
  // The pill that follows the pointer while dragging: a count in an ember circle, then "tracks".
  let { count }: { count: number } = $props();
</script>

<span class="chip"><span class="n">{count}</span>{count === 1 ? "track" : "tracks"}</span>

<style>
  .chip { display: inline-flex; align-items: center; gap: var(--sp-2); padding: var(--sp-2) 14px; border-radius: var(--r-full);
    background: var(--surface-2); box-shadow: 0 14px 30px rgba(0, 0, 0, 0.55), 0 0 0 1px rgba(255, 179, 122, 0.4);
    white-space: nowrap; transform: rotate(-2deg); font-size: var(--fs-base); color: var(--text); }
  .n { display: grid; place-items: center; width: 20px; height: 20px; border-radius: var(--r-full); background: var(--ember);
    color: var(--bg); font-size: var(--fs-meta); font-weight: 500; }
</style>
