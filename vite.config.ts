import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev only: `npm run dev` forwards /api to a backend on port 8000.
// The app itself always calls relative URLs such as /api/jobs.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: { "/api": "http://localhost:8000" },
  },
});
