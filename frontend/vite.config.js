import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// port 5173 hi chahiye, API isi ko allow karti hai
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
});
