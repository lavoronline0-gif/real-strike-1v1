// Compila il banco di prova in .dev/ e collega gli asset
import { build } from 'esbuild'; import { mkdirSync, copyFileSync, symlinkSync, existsSync } from 'node:fs';
mkdirSync('.dev', { recursive: true }); await build({ entryPoints: ['client/src/dev.js'], bundle: true, format: 'esm', outfile: '.dev/dev.js', sourcemap: 'inline', logLevel: 'error', target: 'es2021' }); copyFileSync('client/dev/index.html', '.dev/index.html');
for (const d of ['tex', 'models', 'data', 'env', 'maps', 'audio', 'fx', 'ui']) if (!existsSync('.dev/' + d)) { mkdirSync('client/static/' + d, { recursive: true }); symlinkSync('../client/static/' + d, '.dev/' + d); }
