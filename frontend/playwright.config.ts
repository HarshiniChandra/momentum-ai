import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  use: { baseURL: "http://localhost:5765", viewport: { width: 390, height: 844 } },
  webServer: {
    command: "rm -f ../backend/e2e-demo.db && MOMENTUM_DB=e2e-demo.db API_PORT=8765 UI_PORT=5765 sh ../scripts/demo.sh",
    url: "http://localhost:5765/api/today",
    reuseExistingServer: false,
  },
});
