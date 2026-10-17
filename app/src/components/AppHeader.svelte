<script lang="ts">
  // wordmark · nav on the left; sharing state (ember) · settings · profile avatar on the right.
  import Avatar from "./Avatar.svelte";
  import Ember from "./Ember.svelte";
  import { go, router, type Route } from "../lib/router.svelte";
  import { app, connection } from "../lib/store.svelte";

  const conn = $derived(connection());
  const NAV: [Route, string][] = [["home", "home"], ["library", "library"], ["friends", "friends"]];
  const name = $derived(app.status?.username || "you");
</script>

<header>
  <a class="mark" href="#/" onclick={(e) => { e.preventDefault(); go("home"); }}>tarab</a>
  <nav aria-label="main">
    {#each NAV as [route, label]}
      <a href="#/{route === 'home' ? '' : route}" class:on={router.route === route} aria-current={router.route === route ? "page" : undefined}
        onclick={(e) => { e.preventDefault(); go(route); }}>{label}</a>
    {/each}
  </nav>
  <span class="conn" title={app.status?.slskd.error || undefined}><Ember on={conn.alive} />{conn.text}</span>
  <a href="#/settings" class="link" class:on={router.route === "settings"} onclick={(e) => { e.preventDefault(); go("settings"); }}>settings</a>
  <a href="#/settings" aria-label="your profile" onclick={(e) => { e.preventDefault(); go("settings"); }}><Avatar {name} /></a>
</header>

<style>
  header { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-8); padding: 18px var(--sp-8); }
  .mark { font-size: var(--fs-mark); font-weight: 500; letter-spacing: -0.02em; color: var(--text); }
  nav { display: flex; flex-wrap: wrap; gap: var(--sp-6); }
  nav a { color: var(--text-dim); padding-bottom: 2px; border-bottom: 1px solid transparent; transition: color var(--t-fast) var(--ease); }
  nav a:hover { color: var(--text); }
  nav a.on { color: var(--text); border-bottom-color: var(--ember); }
  .conn { margin-left: auto; display: flex; align-items: center; gap: var(--sp-2); font-size: var(--fs-small); color: var(--text-dim); }
  @media (max-width: 720px) { header { gap: var(--sp-4); padding: var(--sp-4); } .conn { margin-left: 0; } }
</style>
