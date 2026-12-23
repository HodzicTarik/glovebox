import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'

export default defineConfig(({ command, mode }) => {
  // Reads .env and the shell. The empty prefix also loads FRONTEND_PORT.
  const env = loadEnv(mode, import.meta.dirname, '')

  // A build has no port, but without the API's address it would be broken.
  const required =
    command === 'build' ? ['VITE_API_URL'] : ['VITE_API_URL', 'FRONTEND_PORT']
  for (const name of required) {
    if (!env[name]) {
      throw new Error(`${name} is not set. See frontend/.env.example.`)
    }
  }

  // Without strictPort, Vite would move to the next free port, and CORS would
  // then block every call to the API.
  const server = { port: Number(env.FRONTEND_PORT), strictPort: true }

  return {
    plugins: [react(), tailwindcss()],
    ...(command === 'build' ? {} : { server, preview: server }),
  }
})
