<script lang="ts">
  // Every shared component in each state, for review. Not linked from the app: #/dev/components
  import Avatar from "../components/Avatar.svelte";
  import DragChip from "../components/DragChip.svelte";
  import Ember from "../components/Ember.svelte";
  import PlaylistTile from "../components/PlaylistTile.svelte";
  import ProgressLine from "../components/ProgressLine.svelte";
  import SearchBar from "../components/SearchBar.svelte";
  import SyncDot from "../components/SyncDot.svelte";
  import TrackRow from "../components/TrackRow.svelte";
  import type { Row } from "../lib/store.svelte";

  const base: Row = { id: "x", key: "k", title: "Shades of Jae", artist: "Moodymann", release: "Silentintroduction", bpm: 121,
    musical_key: "5A", length: 370, added_at: 0, status: "done", percent: null, job: null, track: null, file: null };
  const ROWS: [string, Row][] = [
    ["queued", { ...base, status: "queued", release: null, bpm: null, musical_key: null }],
    ["working", { ...base, status: "working", release: null, bpm: null, musical_key: null }],
    ["downloading", { ...base, status: "downloading", percent: 62, release: null, bpm: null, musical_key: null }],
    ["done", base], ["done, selected", base],
    ["waiting", { ...base, status: "waiting", release: null, bpm: null, musical_key: null }],
    ["failed", { ...base, status: "failed", release: null, bpm: null, musical_key: null }],
    ["too long", { ...base, title: "A very long title that keeps going on and on (Someone's Extended Overdub Version)", artist: "An Artist With A Long Name And Friends" }],
  ];
  const pl = (name: string, synced: boolean | null) => ({ name, path: "", synced, created_at: 0, updated_at: 0, count: 3 });
</script>

<div class="page">
  <h1>components</h1>

  <section><h2>Ember</h2><div class="row"><Ember on /> on <Ember on={false} /> off <Ember on size={10} /> 10px</div></section>
  <section><h2>SyncDot</h2><div class="row"><SyncDot synced={true} /> synced <SyncDot synced={false} /> not synced <SyncDot synced={false} onsync={() => {}} /> not synced, can sync <SyncDot synced={false} onsync={() => {}} busy /> syncing <SyncDot synced={null} /> no usb</div></section>
  <section><h2>Avatar</h2><div class="row"><Avatar name="jon" /><Avatar name="maya" /><Avatar name="sam" size={16} /><Avatar name="you" size={48} /></div></section>
  <section><h2>ProgressLine</h2><div class="col"><ProgressLine percent={62} /><ProgressLine percent={0} /><ProgressLine percent={100} /><ProgressLine percent={null} /></div></section>
  <section><h2>DragChip</h2><div class="row"><DragChip count={1} /><DragChip count={3} /><DragChip count={120} /></div></section>
  <section><h2>SearchBar</h2><SearchBar onget={async () => {}} /></section>
  <section><h2>PlaylistTile</h2><div class="row tiles">
    <PlaylistTile playlist={pl("sunday warmup", false)} owner="you" />
    <PlaylistTile playlist={pl("basement 130+", true)} owner="you" />
    <PlaylistTile playlist={pl("late summer rollers", true)} owner="maya" />
    <PlaylistTile playlist={pl("no usb set", null)} owner="you" />
    <PlaylistTile playlist={pl("selected", true)} owner="you" selected />
  </div></section>
  <section><h2>TrackRow</h2>
    <div class="rows" style:--cols="minmax(0, 1.6fr) minmax(0, 1.3fr) minmax(0, 1.4fr) 48px 40px 52px 210px">
      {#each ROWS as [label, row] (label)}
        <span class="label">{label}</span>
        <TrackRow {row} selected={label.includes("selected")} />
      {/each}
    </div>
  </section>
  <section><h2>states copy</h2>
    <div class="col">
      <span class="faint">empty · no tracks yet · search above to get one</span>
      <span class="dim">waiting · not shared yet · on your wishlist</span>
      <span><span class="failed-word">couldn't download</span> · try again</span>
      <span class="dim">removed from sunday warmup · undo</span>
    </div>
  </section>
  <section><h2>buttons</h2><div class="row"><button class="pill primary">connect</button><button class="pill">add</button><button class="pill" disabled>disabled</button><button class="link">link</button><button class="link on">active</button></div></section>
</div>

<style>
  .page { max-width: 1240px; margin: 0 auto; padding: var(--sp-6) var(--sp-8) var(--sp-12); display: flex; flex-direction: column; gap: var(--sp-8); }
  section { display: flex; flex-direction: column; gap: var(--sp-3); }
  .row { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-4); color: var(--text-dim); font-size: var(--fs-small); }
  .col { display: flex; flex-direction: column; gap: var(--sp-3); max-width: 400px; }
  .tiles { align-items: flex-start; }
  .rows { display: flex; flex-direction: column; min-width: 880px; }
  .label { font-size: var(--fs-meta); color: var(--text-faint); padding: var(--sp-3) 10px 0; }
</style>
