# REAL STRIKE 1V1

Sparatutto in prima persona, uno contro uno, da giocare su due telefoni diversi: una persona crea la stanza, l'altra inserisce il codice.

- **3 mappe**: Deposito 47 (area industriale), Fort Raven (base militare), Viale Centrale (città al tramonto)
- **7 armi + granate**: M4A1, AK‑47, SR762, KSR‑29, M870, P9, M1911, MK2; ognuna con danni, rinculo, suoni e ricarica propri
- **4 modalità**: Primo a 10, A tempo (5 minuti), Lampo (primo a 3), Deathmatch (20 eliminazioni o 10 minuti)
- Rivincita immediata, classifica delle vittorie tra voi due, allenamento contro il computer

## Provarlo subito sul proprio computer

Serve [Node.js](https://nodejs.org) 20 o successivo.

```bash
npm install
```

```bash
npm run build
```

```bash
npm start
```

Poi apri `http://localhost:8080`. Dallo stesso Wi‑Fi i telefoni entrano con `http://INDIRIZZO-DEL-PC:8080`.

## Giocare da due case diverse

Il gioco è un unico programma Node: pagina e server di gioco stanno insieme sulla stessa porta. Va bene qualsiasi servizio che esegua Node o Docker e lasci passare i WebSocket.

- **Render.com** (piano gratuito): apri [questo link](https://render.com/deploy?repo=https://github.com/lavoronline0-gif/real-strike-1v1), accedi e conferma; `render.yaml` contiene già tutto. In alternativa: *New → Blueprint* e scegli il repository. Il piano gratuito si addormenta quando nessuno gioca: la prima apertura può richiedere circa un minuto.
- **Railway, Fly.io, un VPS…**: usa il `Dockerfile`.
- **Senza pubblicare niente**: con il gioco acceso sul computer, un tunnel gli dà un indirizzo pubblico temporaneo.

```bash
cloudflared tunnel --url http://localhost:8080
```

Scegli una regione vicina a voi (per l'Italia, Francoforte o Milano): il ritardo è la cosa che si sente di più.

### Come pagina su claude.ai

Lo stesso gioco può vivere in una pagina pubblicata su claude.ai, senza alcun server: i due telefoni si parlano attraverso la stanza condivisa della pagina (`client/src/net/claude.js`). Chi entra deve avere un account Claude ed essere invitato alla pagina. In questa versione l'arbitro della partita gira sul telefono di chi crea la stanza; con il server Node, invece, l'arbitro è il server.

```bash
node tools/build.mjs --claude
```

Il risultato è in `dist-claude/` (là i file binari non sono ammessi, quindi modelli e geometrie diventano JSON).

| Variabile | Significato | Valore iniziale |
| --- | --- | --- |
| `PORT` | porta | `8080` |
| `DATA_FILE` | file con le vittorie tra coppie di giocatori | `data/store.json` |

## Comandi

| Telefono | Computer |
| --- | --- |
| Levetta a sinistra: muoversi, a fondo per correre | W A S D, Maiusc per correre |
| Dito a destra: guardare | Mouse |
| Pulsanti: fuoco, mira, salto, abbassati/scivola, ricarica, cambio arma, granata | Sinistro, destro, Spazio, C, R, Q, G |
| Granata: tieni premuto per prepararla, rilascia per lanciarla | uguale |

Sensibilità (visuale, mira, cannocchiale), grandezza e trasparenza dei pulsanti, aiuto alla mira, fuoco automatico e secondo pulsante di fuoco si regolano in *Impostazioni*.

## Com'è fatto

- `shared/`: regole del gioco, identiche su telefono e server (movimento, armi, collisioni, granate, partita)
- `server/`: stanze, codici, riconnessione. Il server riceve solo i comandi (levetta, visuale, pulsanti) e decide lui posizione, colpi, danni e punteggio
- `client/`: grafica (three.js), effetti, audio, interfaccia, comandi touch
- `tools/`: strumenti che hanno generato mappe, armi, soldati, texture e suoni (Blender/Python) e prove automatiche

```bash
npm test
```

Prova completa con due telefoni emulati, uno contro l'altro, tramite il server vero (serve Playwright):

```bash
node tools/build.mjs --dev && node tools/duel.mjs server prove/
```

Controlli automatici sulla geometria delle mappe (richiedono Blender per Python e i file grezzi della cottura in `/opt/build/raw`):

| Script in `tools/blender/` | Che cosa trova |
|---|---|
| `scansione.py <mappa>` | muri bucati e oggetti visibili ma attraversabili |
| `invisibili.py <mappa>` | muri invisibili: il giocatore si ferma dove non si vede niente |
| `retro.py <mappa>` | punti da cui si vede dentro un muro |
| `coincidenti.py <mappa>` | superfici sovrapposte che sfarfallano |


Autori e licenze del materiale usato: [CREDITS.md](CREDITS.md).
