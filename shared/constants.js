// Costanti condivise tra server e client. La simulazione gira sempre a TICK_RATE fisso.
export const PROTOCOL = 3;
export const TICK_RATE = 60;
export const DT = 1 / TICK_RATE;
export const SNAP_EVERY = 2;          // uno snapshot ogni 2 tick (30 Hz)
export const HISTORY_TICKS = 60;      // 1 s di storico per la compensazione della latenza
export const MAX_REWIND = 0.40;       // secondi massimi di rewind concessi

export const B = { FIRE: 1, ADS: 2, JUMP: 4, CROUCH: 8, SPRINT: 16, RELOAD: 32, NADE: 64, USE: 128 };

export const PLAYER = {
  radius: 0.32, height: 1.80, crouchHeight: 1.20, eye: 1.66, crouchEye: 1.06, slideEye: 0.86,
  step: 0.46, airStep: 0.30, probe: 0.24,
  walk: 4.5, sprint: 6.7, crouch: 2.25, ads: 2.75,
  accel: 52, friction: 44, airAccel: 11, gravity: 16.5, jump: 5.55, maxFall: 38,
  slideSpeed: 8.6, slideTime: 0.72, slideCooldown: 0.9,
  health: 100, regenDelay: 5.0, regenRate: 22,
  respawn: 3.0, spawnShield: 1.4,
};

export const EV = {
  FIRE: 1, HIT: 2, DEATH: 3, SPAWN: 4, NADE: 5, BOOM: 6, ENT: 7, PICKUP: 8, RELOAD: 9, SWITCH: 10,
  LAND: 11, JUMP: 12, DRY: 13, MANTLE: 14, SLIDE: 15, THROW: 16, SHELL: 17, BOLT: 18, HEAD: 19,
};

export const MODES = {
  ten:   { id: 'ten',   name: 'Primo a 10',   desc: 'Vince chi arriva per primo a 10 eliminazioni.', kills: 10, time: 0 },
  timed: { id: 'timed', name: 'A tempo',      desc: '5 minuti: chi ha più eliminazioni vince.',      kills: 0,  time: 300 },
  flash: { id: 'flash', name: 'Lampo',        desc: 'Sfida veloce: primo a 3 eliminazioni.',         kills: 3,  time: 0 },
  dm:    { id: 'dm',    name: 'Deathmatch',   desc: 'Duello lungo: 20 eliminazioni o 10 minuti.',    kills: 20, time: 600 },
};

export const PHASE = { LOBBY: 0, COUNTDOWN: 1, LIVE: 2, OVER: 3 };
export const COUNTDOWN_TIME = 4;

// Materiali superficie: indice usato nei collider, negli effetti d'impatto e nei passi.
export const SURF = ['concrete', 'metal', 'wood', 'dirt', 'glass', 'fabric', 'asphalt', 'brick', 'grass', 'water', 'flesh', 'rubber'];
export const surfId = (n) => Math.max(0, SURF.indexOf(n));
