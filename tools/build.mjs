// Compila il gioco in dist/: bundle unico, stile, asset. "node tools/build.mjs [--dev] [--claude]"
// --claude: versione da pubblicare come pagina su claude.ai (in dist-claude/): là i file binari non sono ammessi, quindi modelli e geometrie diventano JSON in base64
import { build } from 'esbuild';
import { rmSync, mkdirSync, cpSync, readFileSync, writeFileSync, readdirSync, statSync, existsSync, unlinkSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { join, dirname, extname } from 'node:path';
import { fileURLToPath } from 'node:url';
const R = join(dirname(fileURLToPath(import.meta.url)), '..'), page = process.argv.includes('--claude'), D = join(R, process.env.OUT || (page ? 'dist-claude' : 'dist')), dev = process.argv.includes('--dev'), t0 = Date.now();
rmSync(D, { recursive: true, force: true }); mkdirSync(D, { recursive: true });
const r = await build({ entryPoints: [join(R, 'client/src/main.js')], bundle: true, format: 'esm', outfile: join(D, 'app.js'), minify: !dev, sourcemap: dev ? 'inline' : false, target: ['es2021', 'safari15'], legalComments: 'none', logLevel: 'warning', metafile: true, define: { __CLAUDE_PAGE__: String(page) } });
await build({ entryPoints: [join(R, 'client/src/ui/style.css')], bundle: true, minify: !dev, outfile: join(D, 'style.css'), external: ['*.woff2', '*.webp'], logLevel: 'warning', target: ['safari15'] });
// solo i materiali usati davvero dalle mappe: il resto della libreria resta fuori dal pacchetto
const used = new Set(); for (const id of readdirSync(join(R, 'client/static/maps'))) { const f = join(R, 'client/static/maps', id, 'map.json'); if (existsSync(f)) for (const m of readFileSync(f, 'utf8').match(/\bt_\w+/g) || []) used.add(m); }
cpSync(join(R, 'client/static'), D, { recursive: true, filter: (f) => { if (/\/(\.|_)[^/]*$/.test(f)) return false; const m = /\/tex\/(t_\w+?)_[cn]\.\w+$/.exec(f); return !m || used.has(m[1]); } });
writeFileSync(join(D, 'index.html'), readFileSync(join(R, 'client/index.html'), 'utf8').replace('<!--head-->', ''));
let n = 0, tot = 0, gz = 0; const walk = (d) => { for (const f of readdirSync(d)) { const p = join(d, f), s = statSync(p); if (s.isDirectory()) { walk(p); continue; } n++; if (page && /\.(bin|glb)$/.test(f)) { const j = `{"type":"${f.endsWith('.glb') ? 'model/gltf-binary' : 'application/octet-stream'}","encoding":"base64","data":"${readFileSync(p).toString('base64')}"}`; writeFileSync(p + '.json', j); unlinkSync(p); tot += j.length; continue; } tot += s.size; if (!dev && !page && /\.(js|css|html|json|bin|glb|svg)$/.test(extname(f)) && s.size > 1500) { const z = gzipSync(readFileSync(p), { level: 9 }); if (z.length < s.size * 0.92) { writeFileSync(p + '.gz', z); gz += z.length; } } } }; walk(D);
console.log(`${page ? 'dist-claude' : 'dist'} pronto in ${((Date.now() - t0) / 1000).toFixed(1)} s: ${n} file, ${(tot / 1048576).toFixed(1)} MB, app.js ${(statSync(join(D, 'app.js')).size / 1024).toFixed(0)} KB${gz ? `, versioni compresse ${(gz / 1048576).toFixed(1)} MB` : ''}`);
