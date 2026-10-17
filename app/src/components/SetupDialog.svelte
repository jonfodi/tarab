<script lang="ts">
  // First run: a Soulseek username and password. An unused username creates the account on first login.
  // Folders and sharing keep their defaults; they live in settings.
  import Ember from "./Ember.svelte";
  import { engine } from "../lib/engine";
  import { app, refreshStatus } from "../lib/store.svelte";

  let dialog: HTMLDialogElement | undefined = $state();
  let username = $state("");
  let password = $state("");
  let busy = $state(false);
  let msg = $state("");

  $effect(() => {
    if (app.setupNeeded && dialog && !dialog.open) dialog.showModal();
    if (!app.setupNeeded && dialog?.open) dialog.close();
  });
  $effect(() => engine.subscribe((m) => { if (m.kind === "setup" && busy) msg = m.message; }));

  async function submit(e: Event) {
    e.preventDefault();
    busy = true;
    msg = "connecting";
    try {
      const r = await engine.setup({ username: username.trim(), password });
      if (r.logged_in) { app.setupNeeded = false; refreshStatus(); }
      else msg = r.error || "couldn't log in · try again";
    } catch (err) { msg = `couldn't connect · ${String((err as Error).message || err)}`; }
    finally { busy = false; }
  }
</script>

<dialog bind:this={dialog} oncancel={(e) => e.preventDefault()} aria-labelledby="setup-title">
  <form onsubmit={submit}>
    <h2 id="setup-title">soulseek account</h2>
    <p class="hint">new to soulseek? any unused username and a password creates your account.</p>
    <label><span>username</span><input bind:value={username} required autocomplete="username" spellcheck="false" /></label>
    <label><span>password</span><input bind:value={password} type="password" required autocomplete="current-password" /></label>
    <div class="row">
      <span class="msg">{#if busy}<Ember on size={7} /> {/if}{#if msg.includes(" · ") && !busy}<span class="failed-word">{msg.split(" · ")[0]}</span> · {msg.split(" · ").slice(1).join(" · ")}{:else}{msg}{/if}</span>
      <button class="pill primary" disabled={busy}>connect</button>
    </div>
  </form>
</dialog>

<style>
  dialog { background: var(--surface); color: var(--text); border: 0; border-radius: var(--r-lg); width: min(440px, calc(100vw - 32px)); padding: var(--sp-6);
    box-shadow: 0 30px 60px rgba(0, 0, 0, 0.6), 0 0 0 1px var(--line-strong); }
  dialog::backdrop { background: rgba(20, 11, 8, 0.8); }
  form { display: flex; flex-direction: column; gap: var(--sp-3); }
  .hint { margin: 0; font-size: var(--fs-small); color: var(--text-dim); }
  label { display: grid; grid-template-columns: 90px 1fr; gap: var(--sp-3); align-items: center; }
  label span { color: var(--text-dim); font-size: var(--fs-small); }
  label input { background: var(--bg); }
  .row { display: flex; align-items: center; gap: var(--sp-3); margin-top: var(--sp-2); }
  .msg { flex: 1; display: flex; align-items: center; gap: var(--sp-2); font-size: var(--fs-small); color: var(--text-dim); }
</style>
