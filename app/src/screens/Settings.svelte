<script lang="ts">
  import { engine } from "../lib/engine";
  import { app, refreshPlaylists, refreshStatus } from "../lib/store.svelte";
  import type { Settings } from "../lib/types";

  type Field = [keyof Settings & string, string, "text" | "bool" | "int"];
  const FIELDS: Field[] = [
    ["hq_dir", "music folder", "text"], ["playlists_dir", "playlists folder", "text"],
    ["usb_dir", "usb folder (for sync)", "text"], ["make_lq", "make 320k mp3 copies (old cdjs)", "bool"],
    ["lq_dir", "mp3 folder", "text"], ["share_hq", "share music folder on soulseek", "bool"],
    ["max_uploads", "uploads at once", "int"], ["max_upload_kbps", "upload limit kib/s (0 = none)", "int"],
    ["min_tier", "lowest quality to accept (1 = 256k, 2 = 320k, 3 = lossless)", "int"],
    ["check_identity", "check tracks against official audio", "bool"],
  ];
  let s = $state<Settings | null>(null);
  let msg = $state("");
  $effect(() => { engine.settings().then((v) => (s = v)); });

  async function save() {
    if (!s) return;
    const body: Partial<Settings> = {};
    for (const [k, , t] of FIELDS) body[k] = t === "int" ? Number(s[k]) : s[k];
    s = await engine.saveSettings(body);
    await Promise.all([refreshPlaylists(), refreshStatus()]);
    flash("saved");
  }
  function flash(text: string) { msg = text; setTimeout(() => (msg = ""), 2500); }
</script>

<div class="page">
  <h1>settings</h1>
  {#if s}
    <p class="dim">soulseek · {s.soulseek_username || "not set up"}</p>
    <form onsubmit={(e) => { e.preventDefault(); save(); }}>
      {#each FIELDS as [k, label, t] (k)}
        {#if t === "bool"}
          <label class="check"><input type="checkbox" bind:checked={s[k] as boolean} /><span>{label}</span></label>
        {:else}
          <label><span>{label}</span><input bind:value={s[k]} type={t === "int" ? "number" : "text"} /></label>
        {/if}
      {/each}
      <div class="row">
        <button class="pill primary">save</button>
        <button type="button" class="pill" onclick={async () => { msg = "indexing"; const r = await engine.importFolder(); flash(`indexed ${r.imported} tracks`); }}>index music folder</button>
        <button type="button" class="pill" onclick={async () => { msg = "converting"; const r = await engine.makeLq(); flash(`${r.files.length} mp3 copies`); }}>make mp3 copies now</button>
        <span class="dim">{msg}</span>
      </div>
    </form>
    <p class="dim small">{app.status?.version ? `tarab ${app.status.version}` : ""}</p>
  {/if}
</div>

<style>
  .page { max-width: 760px; margin: 0 auto; padding: var(--sp-6) var(--sp-8) var(--sp-12); display: flex; flex-direction: column; gap: var(--sp-4); }
  form { display: flex; flex-direction: column; gap: var(--sp-3); }
  label { display: grid; grid-template-columns: 260px 1fr; gap: var(--sp-3); align-items: center; }
  label span { color: var(--text-dim); font-size: var(--fs-small); }
  .check { grid-template-columns: auto 1fr; }
  .check span { color: var(--text); font-size: var(--fs-base); }
  .row { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-2); margin-top: var(--sp-2); }
  .small { font-size: var(--fs-meta); }
  p { margin: 0; }
  @media (max-width: 720px) { .page { padding: var(--sp-4); } label { grid-template-columns: 1fr; } }
</style>
