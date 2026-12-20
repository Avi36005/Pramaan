import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
// base "./" so the built dashboard opens from any static host or sub-path
export default defineConfig({ plugins: [react()], base: "./" });
