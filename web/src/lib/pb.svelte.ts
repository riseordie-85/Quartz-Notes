import PocketBase, { ClientResponseError } from "pocketbase"

/** The sync server: the same address the web app is served from. */
export const pb = new PocketBase(location.origin)
pb.autoCancellation(false)

/** Set when the server stops accepting this browser's sign-in, for the sign-in screen to explain. */
export const signIn = $state({ notice: null as string | null })

// The server turning down our sign-in (it ran out, or the account changed) is answered with 401 on any
// request. Drop it, so the app goes back to the sign-in screen rather than showing the error.
pb.afterSend = (response, data) => {
  if (response.status === 401 && pb.authStore.token && !response.url.includes("auth-with-password")) {
    signIn.notice = "You've been signed out. Sign in again to carry on."
    pb.authStore.clear()
  }
  return data
}

/** This browser's id, sent with every change so live updates of our own edits can be told apart. */
export const DEVICE: string = (() => {
  const key = "quartz-device"
  try {
    const existing = localStorage.getItem(key)
    if (existing) return existing
    const id = `web-${crypto.randomUUID()}`
    localStorage.setItem(key, id)
    return id
  } catch {
    return `web-${crypto.randomUUID()}`
  }
})()

export function errorMessage(e: unknown): string {
  if (e instanceof ClientResponseError) {
    if (e.status === 0) return "Can't reach the sync server"
    if (e.status === 400 && e.url.includes("auth-with-password")) return "That email and password didn't work"
    return e.message || `The server answered ${e.status}`
  }
  return e instanceof Error ? e.message : String(e)
}

export function isConflict(e: unknown): boolean {
  return e instanceof ClientResponseError && e.status === 409
}
