<script lang="ts">
  import AppHeader from "./components/AppHeader.svelte";
  import SetupDialog from "./components/SetupDialog.svelte";
  import { router } from "./lib/router.svelte";
  import { boot } from "./lib/store.svelte";
  import DevComponents from "./screens/DevComponents.svelte";
  import Friends from "./screens/Friends.svelte";
  import Home from "./screens/Home.svelte";
  import Library from "./screens/Library.svelte";
  import Settings from "./screens/Settings.svelte";

  $effect(() => { boot(); });
</script>

<AppHeader />
<main>
  {#if router.route === "home"}<Home />
  {:else if router.route === "library"}<Library />
  {:else if router.route === "friends"}<Friends />
  {:else if router.route === "settings"}<Settings />
  {:else}<DevComponents />{/if}
</main>
<SetupDialog />
