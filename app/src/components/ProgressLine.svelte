<script lang="ts">
  // 2px ember line with a soft glow. percent null = working without a number (breathes).
  let { percent = null }: { percent?: number | null } = $props();
</script>

<span class="track" role="progressbar" aria-valuenow={percent ?? undefined} aria-valuemin="0" aria-valuemax="100">
  <span class="fill" class:indeterminate={percent === null} style:width={percent === null ? "30%" : `${Math.max(0, Math.min(100, percent))}%`}></span>
</span>

<style>
  .track { display: block; height: 2px; border-radius: 2px; background: var(--line-strong); overflow: hidden; position: relative; }
  .fill { display: block; height: 2px; border-radius: 2px; background: var(--ember); box-shadow: 0 0 6px var(--ember);
    transition: width var(--t-base) var(--ease); }
  .fill.indeterminate { position: absolute; animation: slide 1.8s var(--ease) infinite; }
  @keyframes slide { 0% { left: -30%; } 100% { left: 100%; } }
  @media (prefers-reduced-motion: reduce) { .fill.indeterminate { animation: none; left: 0; width: 100%; opacity: .5; } }
</style>
