<script lang="ts">
  import { onMount } from "svelte"
  import { pb, errorMessage, signIn } from "./lib/pb.svelte"
  import { store } from "./lib/store.svelte"
  import { router } from "./lib/router.svelte"
  import { theme } from "./lib/theme.svelte"
  import Login from "./components/Login.svelte"
  import Sidebar from "./components/Sidebar.svelte"
  import { panels } from "./lib/panels.svelte"
  import NotesGrid from "./components/NotesGrid.svelte"
  import NoteScreen from "./components/NoteScreen.svelte"
  import NotebookScreen from "./components/NotebookScreen.svelte"
  import SearchScreen from "./components/SearchScreen.svelte"
  import Lightbox from "./components/Lightbox.svelte"

  let signedIn = $state(pb.authStore.isValid)
  let loadError = $state<string | null>(null)
  let drawer = $state(false)
  // Opens the drawer on a narrow screen; brings a tucked-away sidebar back on a wide one.
  function openMenu() {
    if (panels.narrow) drawer = true
    else panels.toggleSidebar(false)
  }

  async function start() {
    loadError = null
    try {
      // Renew the sign-in (they last 30 days), then load everything.
      await pb.collection("users").authRefresh()
      await store.load()
    } catch (e) {
      // A sign-in the server turns down is cleared on the way (see pb), which brings back the sign-in screen.
      if (!pb.authStore.isValid) {
        signedIn = false
        store.reset()
        return
      }
      loadError = errorMessage(e)
    }
  }

  onMount(() => {
    if (signedIn) start()
    return pb.authStore.onChange(() => {
      if (!pb.authStore.isValid && signedIn) {
        signedIn = false
        store.reset()
      }
    })
  })

  function signOut() {
    signIn.notice = null
    store.reset()
    pb.authStore.clear()
    signedIn = false
  }

  // Light/dark and the app's accent and background colours.
  $effect(() => theme.apply(store.prefs))

  // Close the drawer when moving to another screen.
  $effect(() => {
    router.route
    drawer = false
  })
</script>

{#if !signedIn}
  <Login
    notice={signIn.notice}
    onSignedIn={() => {
      signIn.notice = null
      signedIn = true
      start()
    }}
  />
{:else if loadError}
  <div class="center">
    <p>Couldn't load your notes: {loadError}</p>
    <button class="pill-btn" onclick={start}>Try again</button>
  </div>
{:else if !store.loaded}
  <div class="center"><p>Loading your notes…</p></div>
{:else}
  <div class="shell">
    {#if !panels.sidebarHidden || panels.narrow}<Sidebar open={drawer} onClose={() => (drawer = false)} {signOut} />{/if}
    <main>
      {#key router.route.name === "notebook" ? `nb:${router.route.id}` : router.route.name === "note" ? `note:${router.route.id}` : router.route.name}
        {#if router.route.name === "notes"}
          <NotesGrid archive={false} onMenu={openMenu} />
        {:else if router.route.name === "archive"}
          <NotesGrid archive={true} onMenu={openMenu} />
        {:else if router.route.name === "note"}
          <NoteScreen id={router.route.id} onMenu={openMenu} />
        {:else if router.route.name === "notebook"}
          <NotebookScreen id={router.route.id} pageId={router.route.page} onMenu={openMenu} />
        {:else if router.route.name === "search"}
          <SearchScreen q={router.route.q} onMenu={openMenu} />
        {/if}
      {/key}
    </main>
  </div>
  <Lightbox />
{/if}

<style>
  .shell {
    display: flex;
    height: 100%;
  }
  main {
    flex: 1;
    min-width: 0;
    height: 100%;
    overflow: auto;
  }
  .center {
    height: 100%;
    display: grid;
    place-content: center;
    gap: 12px;
    text-align: center;
    color: var(--muted);
  }
</style>
