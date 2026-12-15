// Bundles the two third-party-backed scripts into the site folder.
//   object.js  the WebGL hero object (three.js r0.187, tree-shaken)
//   lenis.js   smooth scrolling for desktop pointers (Lenis 1.3)
// Usage: node build/bundle.mjs [site-dir]      (default: ../nasaqvia-site, or $NASAQVIA_SITE)
import { build } from 'esbuild';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import fs from 'node:fs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const site = path.resolve(process.argv[2] || process.env.NASAQVIA_SITE || path.join(root, '..', 'nasaqvia-site'));
const out = path.join(site, 'assets', 'sovereign');
const common = { bundle: true, minify: true, format: 'iife', target: 'es2019', legalComments: 'eof', absWorkingDir: root, logLevel: 'warning' };

await build({ ...common, entryPoints: ['build/src/object.js'], outfile: path.join(out, 'object.js') });
// Lenis ships no licence comment in its code, so its MIT notice is added here (audit WEB-21)
await build({ ...common, stdin: { contents: "import Lenis from 'lenis'; window.Lenis = Lenis;", resolveDir: root }, outfile: path.join(out, 'lenis.js'),
  banner: { js: '/*! Lenis 1.3.30 | MIT License | Copyright (c) 2024 darkroom.engineering | https://github.com/darkroomengineering/lenis */' } });

for (const f of ['object.js', 'lenis.js']) console.log(f, fs.statSync(path.join(out, f)).size, 'bytes');
