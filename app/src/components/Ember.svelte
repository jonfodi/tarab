<script lang="ts">
  // The glowing dot: something is alive (sharing, downloading, a friend online). Off = dim, no glow.
  let { on = true, size = 7, label = "" }: { on?: boolean; size?: number; label?: string } = $props();
</script>

<span class="ember" class:on style:width="{size}px" style:height="{size}px" role={label ? "img" : undefined}
  aria-label={label || undefined}></span>

<style>
  .ember { display: inline-block; border-radius: var(--r-full); background: var(--text-faint); flex: none;
    transition: background var(--t-slow) var(--ease), box-shadow var(--t-slow) var(--ease); }
  .ember.on { background: var(--ember); box-shadow: var(--ember-glow); animation: breathe 2.4s var(--ease) infinite; }
  @keyframes breathe { 0%, 100% { box-shadow: 0 0 10px var(--ember); } 50% { box-shadow: 0 0 4px var(--ember); } }
  @media (prefers-reduced-motion: reduce) { .ember.on { animation: none; } }
</style>
