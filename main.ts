// The World in One Day — 6 December 2026 (news-image-20261206).
// Entry program: copies the pre-rendered front page into the harness
// output directory. Deterministic by construction: a byte-for-byte copy,
// no network, no clock, no randomness, no dependencies (Node stdlib only).
import { copyFileSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "frontpage.png");
// Output dir: argv[3] (driver passes input,output), else the env mount,
// else argv[2] (local test), else the default /output.
const outDir =
  process.argv[3] ||
  process.env.MAKEFUN_OUTPUT_DIR ||
  process.argv[2] ||
  "/output";
mkdirSync(outDir, { recursive: true });
copyFileSync(src, join(outDir, "entry.png"));
