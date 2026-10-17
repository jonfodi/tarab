<script lang="ts">
  // A round warm gradient with the first letter, or a picture if there is one.
  import { gradient, initial } from "../lib/format";
  let { name, size = 32, picture = null, label = "" }: { name: string; size?: number; picture?: string | null; label?: string } = $props();
</script>

<span class="avatar" style:width="{size}px" style:height="{size}px" style:font-size="{Math.round(size * 0.42)}px"
  style:background={picture ? `url(${picture}) center/cover` : gradient(name)} title={label || name} role="img"
  aria-label={label || name}>
  {#if !picture && size >= 24}{initial(name)}{/if}
</span>

<style>
  .avatar { display: inline-grid; place-items: center; flex: none; border-radius: var(--r-full); color: var(--bg);
    font-weight: 500; user-select: none; }
</style>
