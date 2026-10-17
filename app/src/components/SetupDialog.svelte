<script lang="ts">
  // First run: Soulseek account, folders, sharing. Can't be dismissed until it's done.
  import Ember from "./Ember.svelte";
  import { engine } from "../lib/engine";
  import { app, refreshStatus } from "../lib/store.svelte";

  let dialog: HTMLDialogElement | undefined = $state();
  let username = $state("");
  let password = $state("");
  let hq_dir = $state("");
  let lq_dir = $state("");
  let make_lq = $state(false);
  let share_hq = $state(true);
  let busy = $state(false);
  let msg = $state("");

  $effect(() => {
    if (app.setupNeeded && dialog && !dialog.open) {
      engine.settings().then((s) => { hq_dir = s.hq_dir; lq_dir = s.lq_dir; });
      dialog.showModal();
    }
    if (!app.setupNeeded && dialog?.open) dialog.close();
  });
  $effect(() => engine.subscribe((m) => { if (m.kind === "setup") msg = m.message; }));

  async function submit(e: Event) {
    e.preventDefault();
    busy = true;
    msg = "installing and connecting";
    try {
      const r = await engine.setup({ username, password, hq_dir, lq_dir, make_lq, share_hq });
      if (r.logged_in) { app.setupNeeded = false; refreshStatus(); }
      else msg = `couldn't log in · ${r.error || r.state || "try again"}`;
    } catch (err) { msg = `couldn't set up · ${String(err)}`; }
    finally { busy = false; }
  }
</script>

<dialog bind:this={dialog} oncancel={(e) => e.preventDefault()} aria-labelledby="setup-title">
  <form onsubmit={submit}>
    <h2 id="setup-title">soulseek account</h2>
    <p class="hint">tarab downloads from soulseek. new to it? any unused username and a password creates the account.</p>
    <label><span>username</span><input bind:value={username} required autocomplete="off" /></label>
    <label><span>password</span><input bind:value={password} type="password" required /></label>
    <label><span>music folder</span><input bind:value={hq_dir} /></label>
    <label class="check"><input type="checkbox" bind:checked={make_lq} /><span>also make 320k mp3 copies (old cdjs)</span></label>
    {#if make_lq}<label><span>mp3 folder</span><input bind:value={lq_dir} /></label>{/if}
    <label class="check"><input type="checkbox" bind:checked={share_hq} /><span>share my tarab music folder on soulseek</span></label>
    <p class="hint">sharing makes your downloads faster: many people let sharers skip their queues.</p>
    <div class="row">
      <span class="msg">{#if busy}<Ember on size={7} /> {/if}{msg}</span>
      <button class="pill primary" disabled={busy}>connect</button>
    </div>
  </form>
</dialog>

<style>
  dialog { background: var(--surface); color: var(--text); border: 0; border-radius: var(--r-lg); width: min(520px, calc(100vw - 32px)); padding: var(--sp-6);
    box-shadow: 0 30px 60px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--line-strong); }
  dialog::backdrop { background: rgba(20, 11, 8, 0.8); }
  form { display: flex; flex-direction: column; gap: var(--sp-3); }
  .hint { margin: 0; font-size: var(--fs-small); color: var(--text-dim); }
  label { display: grid; grid-template-columns: 120px 1fr; gap: var(--sp-3); align-items: center; }
  label span { color: var(--text-dim); font-size: var(--fs-small); }
  label input:not([type="checkbox"]) { background: var(--bg); }
  .check { grid-template-columns: auto 1fr; }
  .check span { color: var(--text); font-size: var(--fs-base); }
  .row { display: flex; align-items: center; gap: var(--sp-3); margin-top: var(--sp-2); }
  .msg { flex: 1; display: flex; align-items: center; gap: var(--sp-2); font-size: var(--fs-small); color: var(--text-dim); }
</style>
