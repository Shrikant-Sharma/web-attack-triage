import { cloudflare } from "@cloudflare/vite-plugin";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import agents from "agents/vite";

export default defineConfig(({ command, mode }) => ({
  plugins: [agents(), react(), cloudflare({
    remoteBindings: mode === "live",
    config(config) {
      if (command === "serve" && mode !== "live") delete config.ai;
    }
  })]
}));
