// Prova di percorribilità: node tools/walk.mjs <mappa> "x,y,z,yaw,secondi[,salta]" ... : cammina in avanti e stampa dove arriva
import { readFileSync } from 'node:fs'; import { World } from '../shared/collision.js'; import * as MV from '../shared/movement.js'; import { DT, B } from '../shared/constants.js';
const [id, ...runs] = process.argv.slice(2), W = new World(JSON.parse(readFileSync(`shared/maps/${id}.json`, 'utf8')));
for (const r of runs) {
  const [x, y, z, yaw, t, j] = r.split(',').map(Number), s = MV.newPlayerState(); MV.giveLoadout(s, { primary: 'm4a1', secondary: 'p9' }); Object.assign(s, { x, y, z, yaw, vx: 0, vy: 0, vz: 0, pitch: 0, hp: 100 }); const L = [];
  for (let i = 0; i < t / DT; i++) { MV.stepPlayer(s, { mx: 0, my: 1, yaw, pitch: 0, b: j && i % 30 === 5 ? B.JUMP : 0 }, W, null); if (i % 60 === 59) L.push([s.x, s.y, s.z].map((q) => +q.toFixed(2)).join(' ')); }
  console.log(r, '=>', L.join(' | '));
}
