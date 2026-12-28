// Copies the repo-root simulation.html into web/public so Vite can serve it.
// The root file is the only edited copy; this derived one is gitignored.
import { copyFileSync, mkdirSync, existsSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = resolve(here, "../../simulation.html");
const dest = resolve(here, "../public/simulation.html");

if (!existsSync(src)) {
  console.error(`sync-simulation: missing ${src}`);
  process.exit(1);
}
mkdirSync(dirname(dest), { recursive: true });
copyFileSync(src, dest);
console.log(`sync-simulation: ${src} -> ${dest}`);
