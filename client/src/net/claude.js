// Segnaposto: trasporto per la stanza condivisa di Claude (scritto più avanti).
export function claudeRoom() { return { ready: async () => ({ ok: false, msg: '' }), transport: async () => { throw new Error('net'); } }; }
