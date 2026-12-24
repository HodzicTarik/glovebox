import { create } from 'zustand'
import * as api from '../services/api.js'

// status is one of:
// - loading: the app finds out who is logged in
// - loggedIn: user is { email }
// - loggedOut
// - error: there is a token, but the server can't be reached
export const useSession = create((set, get) => ({
  status: 'loading',
  user: null,

  // Finds the user of the saved token. Runs at the start, after every login and
  // when the user tries again.
  async loadUser() {
    if (!localStorage.getItem(api.TOKEN_KEY)) {
      get().logOut()
      return
    }
    set({ status: 'loading' })
    try {
      set({ status: 'loggedIn', user: await api.getMe() })
    } catch (error) {
      // After a 401, the user is already logged out.
      if (error.status !== 401) set({ status: 'error' })
    }
  },

  // Both throw an ApiError if the API refuses.
  async register(email, password) {
    const { access_token } = await api.register(email, password)
    localStorage.setItem(api.TOKEN_KEY, access_token)
    await get().loadUser()
  },

  async logIn(email, password) {
    const { access_token } = await api.logIn(email, password)
    localStorage.setItem(api.TOKEN_KEY, access_token)
    await get().loadUser()
  },

  logOut() {
    localStorage.removeItem(api.TOKEN_KEY)
    set({ status: 'loggedOut', user: null })
  },
}))

api.onRefusedLogin(() => useSession.getState().logOut())
