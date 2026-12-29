// Testi e metadati mostrati nell'interfaccia.
export const MAPS = {
  industrial: { name: 'Deposito 47', kind: 'Area industriale', desc: 'Container, magazzino con soppalco e gru: duelli ravvicinati e corsie lunghe.' },
  base: { name: 'Fort Raven', kind: 'Base militare', desc: 'Avamposto nel deserto: hangar, torre di guardia, tende e trincee di sacchi.' },
  city: { name: 'Viale Centrale', kind: 'Città moderna', desc: 'Incrocio, negozi, vicoli e scale antincendio al calare del sole.' },
};
export const TIPS = [
  'Spingi la levetta fino in fondo per correre. Abbassati in corsa per scivolare.',
  'Salta davanti a un ostacolo basso per scavalcarlo.',
  'Mirare riduce molto la dispersione: a distanza è indispensabile.',
  'Il fucile a pompa è letale entro 8 metri, quasi inutile oltre i 20.',
  'I barili rossi esplodono: tienili tra te e chi ti insegue.',
  'Tieni premuta la granata per farla scoppiare prima dopo il lancio.',
  'Muoversi da abbassati fa pochissimo rumore. Con le cuffie si sente tutto.',
  'La salute si rigenera dopo 5 secondi senza subire danni. I medikit sono immediati.',
  'Passare alla pistola è più veloce che ricaricare.',
  'Con il cecchino bolt‑action un colpo alla testa o al petto elimina quasi sempre.',
  'Il rinculo ha uno schema fisso per ogni arma: impara a compensarlo verso il basso.',
  'Puoi cambiare equipaggiamento dalla pausa: vale dal rientro successivo.',
];
export const WSTAT = [['power', 'Potenza'], ['control', 'Controllo'], ['range', 'Gittata'], ['mobility', 'Mobilità']];
export const BOTS = [['Recluta', 'Per prendere confidenza'], ['Veterano', 'Una sfida equilibrata'], ['Élite', 'Mira e riflessi rapidi']];
export const ERR = { noroom: 'Nessuna stanza con questo codice. Controlla le lettere e che chi l’ha creata abbia il gioco aperto sullo schermo, poi riprova.', full: 'La stanza è già al completo.', version: 'Le due pagine hanno versioni diverse: ricaricatele entrambe.', busy: 'Il server è pieno in questo momento. Riprova tra poco.', slow: 'Troppi tentativi: aspetta un minuto.', net: 'Server non raggiungibile. Controlla la connessione.', timeout: 'Il server non risponde. Riprova.', guest: 'Per giocare online qui serve l’accesso a Claude con un account che può vedere questa pagina.' };
