"""Pagina de start („/”): o scenă pe tot ecranul, după puntea din Jasmine, cu o hologramă de bursă în centru.

Cererile autorului (24.11.2026, un document de lucru privat, „Pasul 2, pagina de start”), pe rând:
- sferele ca butoane; numele scurte („BVB”, „ETF”), fără rândul
  de explicație;
- după prima probă: „ia mai mult din Jasmine”, fără bara de sus: praful de stele, geamurile arcuite cu dâre, pereții
  curbați, inelele podelei, sferele în chihlimbariu, fonturile ei;
- după a doua: „renunțăm la paranteze și facem sferele mai mari”; verdele și roșul neon „nu se potrivesc deloc cu
  portocaliul”; lumânările-personaje, „ca un desen de copii […] fă ceva interesant, ca un film SF, nu ca un priveghi”.
  De aici: sferele mari, în două coloane, fără tuburi; în centru, o hologramă: proiectorul de pe podea, conul de
  lumină și, deasupra, un grafic cu lumânări în relief, în paleta „teal and orange” a filmelor (turcoaz la creștere,
  roșu-cărămiziu la scădere, lângă chihlimbariu), cu raza care scanează, pâlpâirea și ultima lumânare care se mișcă;
- 25.11.2026: „mymoneylab nu se potrivește stilul cum e scris”: numele, în turcoazul hologramei, cu strălucire, fără
  literele în două culori; „renunțăm și la sfere, vom avea 8 proiecții ca cea din centru, cu același gen de culori, pe
  măsură ce trece raza se schimbă și culorile”: fiecare secțiune e o hologramă mică (proiectorul, conul, panoul cu
  lumânări, media, raza), iar raza ei scrie o serie nouă: lumânările din urma ei își schimbă valorile și culorile;
- apoi, tot 25.11.2026: „în loc de grafic e numele de ex. BVB și nu mai facem zig-zag, le aliniem stânga și dreapta”;
  „lasă și data și ora sub MyMoneyLab — scrie-l mai mic”; cifrele din geamuri „cam la jumătate și ele trebuie să se
  lungească când ies, ca și cum sunt trase într-o gaură neagră”. De aici: în panou, numele secțiunii, pe care raza îl rescrie în cealaltă culoare (turcoaz, apoi chihlimbariu); două coloane drepte; eticheta de sub
  proiecție, numai pentru cititorul de ecran și fără JavaScript.

Graficul hologramei e decor, nu date: o serie fixă (scade, apoi își revine), fără nicio cifră pe ecran. Singura cifră
e peste el, în mijloc: rezultatul net al contului, „P/L CONT” de pe „Portofoliu”, din același calcul
(`pagina.rezultat_start`), turcoaz la câștig și cărămiziu la pierdere (autorul: „verde sau roșu după caz”).
Desenul e în browser (`SCENA_JS`, un `<canvas>` cât fereastra); proiecțiile sunt legături `<a>` reale, peste desen (merg cu
Tab și fără JavaScript, din `left`/`top`). Cu „mișcare redusă” cerută de sistem, totul stă pe loc. Fonturile (SIL OFL,
`fonturi/CITESTE.md`) intră în pagină ca `data:`, fără cereri în afară.
"""
import base64
from functools import cache
from html import escape
from pathlib import Path

FONTURI = Path(__file__).with_name("fonturi")

# (adresa, numele, x, y): x și y, fracțiuni din fereastră; o coloană în stânga, una în dreapta, în oglindă (autorul,
# 25.11.2026: „nu mai facem zig-zag, le aliniem stânga și dreapta”; era zigzag, .11 și .18); „XTB”, pus aici
# în locul lui „Ponderi” pe 7.12.2026, a ieșit cu mutarea în myXTBmoney (12.12.2026), iar „Ponderi” și-a reluat locul
PROIECTII = (("/pozitii", "Portofoliu", .13, .2), ("/actiuni", "BVB", .13, .4), ("/etf", "ETF", .13, .6),
         ("/fidelis", "Fidelis", .13, .8),
         ("/ponderi", "Ponderi", .87, .2), ("/analize", "Analize", .87, .4), ("/forecasturi", "Forecast", .87, .6),
         ("/manual", "Manualul", .87, .8))

_EXT = ("U+0100-02BA, U+02BD-02C5, U+02C7-02CC, U+02CE-02D7, U+02DD-02FF, U+0304, U+0308, U+0329, U+1D00-1DBF, "
        "U+1E00-1E9F, U+1EF2-1EFF, U+2020, U+20A0-20AB, U+20AD-20C0, U+2113, U+2C60-2C7F, U+A720-A7FF")
_LAT = ("U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, "
        "U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD")


@cache
def fonturi_css() -> str:
    """`@font-face` pentru Saira Condensed (600, 700) și IBM Plex Mono (400), cu fișierele în pagină."""
    rez = []
    for familie, fisier, greutate in (("Saira Condensed", "saira-condensed-600", 600),
                                      ("Saira Condensed", "saira-condensed-700", 700),
                                      ("IBM Plex Mono", "ibm-plex-mono-400", 400)):
        for parte, interval in (("latin-ext", _EXT), ("latin", _LAT)):
            date = base64.b64encode((FONTURI / f"{fisier}-{parte}.woff2").read_bytes()).decode("ascii")
            rez.append(f"@font-face{{font-family:'{familie}';font-style:normal;font-weight:{greutate};"
                       f"font-display:swap;src:url(data:font/woff2;base64,{date}) format('woff2');"
                       f"unicode-range:{interval}}}")
    return "\n".join(rez)


CSS = """
:root { --hull: #06080C; --lamp: #F0A342; --gold: #FFC46B; --iris: #C0563A; --ice: #9FD4F5;
        --mono: "IBM Plex Mono", ui-monospace, monospace; --lbl: "Saira Condensed", system-ui, sans-serif; }
* { box-sizing: border-box; margin: 0; padding: 0; }
html, body { height: 100%; overflow: hidden; }
body { background: var(--hull); color: var(--ice); font-family: var(--mono); -webkit-font-smoothing: antialiased; }
canvas#scena { position: fixed; inset: 0; width: 100%; height: 100%; display: block; }
.hud-sus { position: fixed; top: 0; left: 0; z-index: 5; pointer-events: none; padding: 18px 28px; }
/* numele, ca scris de hologramă (autorul, 25.11.2026: „nu se potrivește stilul cum e scris”): turcoazul ei, o singură
   culoare, cu strălucire; era cărămiziu cu majusculele chihlimbarii */
/* mai mic, cu data sub el (autorul, 25.11.2026: „lasă și data și ora sub MyMoneyLab — scrie-l mai mic”); era 22 px,
   cu data jos */
.marca { font-family: var(--lbl); font-weight: 600; font-size: 15px; letter-spacing: .3em; color: rgb(62, 226, 196);
         text-shadow: 0 0 2px rgba(62, 226, 196, .9), 0 0 10px rgba(62, 226, 196, .5); }
.hud-sus .sub { display: block; margin-top: 3px; font-size: 9.5px; letter-spacing: .05em; color: rgba(62, 226, 196, .55); }
.hud-jos { position: fixed; bottom: 0; left: 0; right: 0; z-index: 5; pointer-events: none; font-size: 9.5px;
           color: #3A4C5C; letter-spacing: .05em; padding: 14px 28px; text-align: center; }
a.proiectie { position: absolute; z-index: 4; transform: translate(-50%, -50%); width: 180px; height: 180px;
              text-decoration: none; outline: none; }
/* numele e scris de hologramă, în panou (autorul, 25.11.2026: „în loc de grafic e numele”); eticheta rămâne pentru
   cititorul de ecran și se vede numai fără JavaScript, când nu e desen */
a.proiectie b { position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%); white-space: nowrap;
            padding-left: .42em; font-family: var(--lbl); font-weight: 600; font-size: 15px;
            letter-spacing: .42em; text-transform: uppercase; color: rgba(240, 163, 66, .85); }
.js a.proiectie b { clip-path: inset(50%); width: 1px; height: 1px; overflow: hidden; }
/* rezultatul net al contului, sus în hologramă, numai cifra (autorul, 24.11.2026: „verde sau roșu după caz”, în paleta ei) */
a.rezultat { position: fixed; z-index: 4; left: 50%; top: 31%; transform: translate(-50%, -50%); display: flex;
             flex-direction: column; align-items: center; gap: 5px; padding: 12px 34px; text-decoration: none;
             text-align: center; background: radial-gradient(closest-side, rgba(6, 8, 12, .88), rgba(6, 8, 12, 0)); }
a.rezultat b { font-family: var(--lbl); font-weight: 700; font-size: clamp(22px, 2.5vw, 38px); line-height: 1.05;
               letter-spacing: .03em; color: #d6e2ee; white-space: nowrap; }
a.rezultat b .pc { display: block; font-size: .5em; margin-top: 2px; }   /* sub cifră, fără paranteze (autorul) */
a.rezultat.plus b { color: rgb(62, 226, 196); text-shadow: 0 0 18px rgba(62, 226, 196, .55); }
a.rezultat.minus b { color: rgb(232, 86, 62); text-shadow: 0 0 18px rgba(232, 86, 62, .55); }
/* cât contul se citește din nou la pornire: cifra veche, stinsă, cu „se actualizează…” sub ea (autorul, 8.12.2026) */
a.rezultat.vechi b { opacity: .55; }
a.rezultat .act { font-family: var(--lbl); font-size: 11px; letter-spacing: .3em; text-transform: uppercase;
                  color: rgba(240, 163, 66, .85); }
"""

SCENA_JS = """
"use strict";
(function(){
const cv = document.getElementById('scena'), cx = cv.getContext('2d');
let W = 0, H = 0, t = 0, mx = .5, my = .5;
const DPR = Math.min(devicePixelRatio || 1, 2), RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
const LAMP = '240,163,66', IRIS = '192,86,58', SUS = '62,226,196', JOS = '232,86,62';   // turcoaz și cărămiziu
function resize(){ W = innerWidth; H = innerHeight; cv.width = W * DPR; cv.height = H * DPR; cx.setTransform(DPR, 0, 0, DPR, 0, 0); }
addEventListener('resize', resize); resize();
addEventListener('mousemove', function(e){ mx = e.clientX / W; my = e.clientY / H; }, {passive: true});
const luni = ['ian','feb','mar','apr','mai','iun','iul','aug','sep','oct','nov','dec'], d0 = new Date();
const p2 = function(n){ return String(n).padStart(2, '0'); };
document.getElementById('data').textContent = p2(d0.getDate()) + ' ' + luni[d0.getMonth()] + ' ' + d0.getFullYear()
  + ' · ' + p2(d0.getHours()) + ':' + p2(d0.getMinutes());

/* ── Proiecțiile ──────────────────────────────────────
   În locul sferelor, opt proiecții mici ca holograma din centru (autorul, 25.11.2026); în panou, numele secțiunii, nu un
   grafic („în loc de grafic e numele de ex. BVB”). Raza îl rescrie la fiecare trecere în cealaltă culoare (turcoaz,
   apoi chihlimbariu): literele din urma ei au culoarea nouă, deci culorile se schimbă când trece ea. */
document.documentElement.classList.add('js');                                       // eticheta HTML se ascunde
const N = [], REZ = document.querySelector('a.rezultat'), CUL = [SUS, LAMP];
let LITERA = .3;
document.querySelectorAll('a.proiectie').forEach(function(a){
  const n = {a: a, x: +a.dataset.x, y: +a.dataset.y, r: 86, px: 0, py: 0, cr: 86, hov: 0, h: 0,
             nume: a.textContent.trim().toUpperCase(), k: Math.random() < .5 ? 0 : 1, f: Math.random(),
             v: .16 + Math.random() * .08, ph: Math.random() * 6.283};
  a.addEventListener('mouseenter', function(){ n.h = 1; }); a.addEventListener('mouseleave', function(){ n.h = 0; });
  a.addEventListener('focus', function(){ n.h = 1; }); a.addEventListener('blur', function(){ n.h = 0; });
  N.push(n);
});

function proiectie(n){
  const R = n.cr * (1 + n.hov * .06), cxm = n.px, hv = 1 + n.hov * .6;
  const pal = RM ? 1 : (.9 + .1 * Math.sin(t * 23 + n.ph) * Math.sin(t * 7.3 + n.ph));   // pâlpâirea, pe rând
  const bob = RM ? 0 : Math.sin(t * .8 + n.ph) * 2, glitch = !RM && ((t + n.ph) % 7.3) < .08;
  const pw = R * 2.05, ph = R * 1.05, x0 = cxm - pw / 2, y0 = n.py - R * .98 + bob, yb = n.py + R * .9;
  /* proiectorul */
  const prx = pw * .3;
  for (let i = 0; i < 3; i++){
    cx.beginPath(); cx.ellipse(cxm, yb, prx * (1 - i * .25), prx * (1 - i * .25) * .17, 0, 0, 7);
    cx.strokeStyle = 'rgba(' + (i % 2 ? SUS : LAMP) + ',' + Math.min(1, (.5 - i * .12) * hv) + ')'; cx.lineWidth = 1.2;
    if (i === 1){ cx.setLineDash([8, 6]); cx.lineDashOffset = -t * 24; }
    cx.stroke(); cx.setLineDash([]);
  }
  const mz = cx.createRadialGradient(cxm, yb, 0, cxm, yb, prx * .6);
  mz.addColorStop(0, 'rgba(' + SUS + ',' + Math.min(1, .5 * hv) + ')'); mz.addColorStop(1, 'rgba(' + SUS + ',0)');
  cx.fillStyle = mz; cx.beginPath(); cx.ellipse(cxm, yb, prx * .6, prx * .1, 0, 0, 7); cx.fill();
  /* conul */
  const ybot = y0 + ph + 8, con = cx.createLinearGradient(0, yb, 0, ybot);
  con.addColorStop(0, 'rgba(' + SUS + ',' + (.15 * pal * hv) + ')'); con.addColorStop(1, 'rgba(' + SUS + ',.015)');
  cx.fillStyle = con; cx.beginPath(); cx.moveTo(cxm - prx * .5, yb); cx.lineTo(x0 + pw * .05, ybot);
  cx.lineTo(x0 + pw * .95, ybot); cx.lineTo(cxm + prx * .5, yb); cx.closePath(); cx.fill();
  /* panoul: grila și colțurile */
  cx.save(); cx.globalAlpha = pal;
  const pan = cx.createLinearGradient(0, y0, 0, y0 + ph);
  pan.addColorStop(0, 'rgba(' + SUS + ',.02)'); pan.addColorStop(1, 'rgba(' + SUS + ',' + (.07 * hv) + ')');
  cx.fillStyle = pan; cx.fillRect(x0, y0, pw, ph);
  cx.strokeStyle = 'rgba(' + SUS + ',.08)'; cx.lineWidth = 1;
  for (let i = 1; i < 4; i++){ const y = y0 + ph * i / 4; cx.beginPath(); cx.moveTo(x0, y); cx.lineTo(x0 + pw, y); cx.stroke(); }
  for (let i = 1; i < 6; i++){ const x = x0 + pw * i / 6; cx.beginPath(); cx.moveTo(x, y0); cx.lineTo(x, y0 + ph); cx.stroke(); }
  cx.strokeStyle = 'rgba(' + LAMP + ',' + Math.min(1, .75 * hv) + ')'; cx.lineWidth = 1.3; const k = R * .16;
  [[x0, y0, 1, 1], [x0 + pw, y0, -1, 1], [x0, y0 + ph, 1, -1], [x0 + pw, y0 + ph, -1, -1]].forEach(function(c){
    cx.beginPath(); cx.moveTo(c[0] + c[2] * k, c[1]); cx.lineTo(c[0], c[1]); cx.lineTo(c[0], c[1] + c[3] * k); cx.stroke();
  });
  cx.beginPath(); cx.rect(x0, y0, pw, ph); cx.clip();
  /* raza rescrie numele în cealaltă culoare; la capăt, rămâne culoarea nouă și începe alta */
  if (!RM){ n.f += n.v * .016; if (n.f >= 1){ n.f -= 1; n.k = 1 - n.k; } }
  const scan = x0 + (RM ? 0 : n.f) * pw;
  if (!RM){                                                                          // raza
    const sg = cx.createLinearGradient(scan - 26, 0, scan + 1, 0);
    sg.addColorStop(0, 'rgba(' + SUS + ',0)'); sg.addColorStop(1, 'rgba(' + SUS + ',.18)');
    cx.fillStyle = sg; cx.fillRect(scan - 26, y0, 27, ph);
    cx.fillStyle = 'rgba(190,255,240,.6)'; cx.fillRect(scan, y0, 1, ph);
  }
  cx.fillStyle = 'rgba(6,8,12,.28)';                                                 // liniile de hologramă
  for (let y = y0 + ((t * 20) % 3); y < y0 + ph; y += 3) cx.fillRect(x0, y, pw, 1);
  /* numele, citeț (autorul, 25.11.2026: „scrie-le citeț, așa umplute nu se citesc bine”; „p de la portofoliu pare să
     aibă altă mărime decât b de la bvb”): litere pline, fără relief, contur și linii de hologramă peste ele, deasupra
     lor; aceeași mărime la toate opt, după cel mai lung nume (`LITERA`, în `cadru`) */
  const fs = LITERA * R, sp = fs * .12, yt = y0 + ph * .5;
  cx.font = '600 ' + fs.toFixed(1) + 'px "Saira Condensed"'; cx.textAlign = 'left'; cx.textBaseline = 'middle';
  const lat = Array.from(n.nume).map(function(c){ return cx.measureText(c).width; });
  const tot = lat.reduce(function(s, w){ return s + w; }, 0) + sp * (lat.length - 1);
  function litere(dx, alfa, cul){
    let x = cxm - tot / 2 + dx;
    Array.from(n.nume).forEach(function(c, i){
      const xc = x + lat[i] / 2, col = cul || (xc < scan ? CUL[1 - n.k] : CUL[n.k]);
      const ap = Math.max(0, 1 - Math.abs(xc - scan) / (fs * .9));
      cx.shadowColor = 'rgba(' + col + ',.55)'; cx.shadowBlur = 4 + ap * 6 + n.hov * 4;
      cx.fillStyle = 'rgba(' + col + ',' + alfa + ')'; cx.fillText(c, x, yt);
      x += lat[i] + sp;
    });
    cx.shadowBlur = 0;
  }
  if (glitch){ litere(3, .3, JOS); litere(-3, .3, SUS); }
  litere(0, .95);
  cx.strokeStyle = 'rgba(' + LAMP + ',.6)'; cx.lineWidth = 1;                      // linia de sub nume, chihlimbarie
  cx.beginPath(); cx.moveTo(cxm - tot / 2, yt + fs * .62); cx.lineTo(cxm + tot / 2, yt + fs * .62); cx.stroke();
  cx.restore();
}

/* ── Fundalul, din Jasmine ───────────────────────────── */
const DUST = []; for (let i = 0; i < 160; i++) DUST.push({x: Math.random(), y: Math.random(), z: .3 + Math.random() * .7, s: .4 + Math.random() * 1.1});
const WIN = [{rx1: .36, ry1: .255, rx2: .47, ry2: .325, tint: '250,185,100', speed: .075, stars: []},
             {rx1: .22, ry1: .135, rx2: .34, ry2: .23, tint: IRIS, speed: .05, stars: []}];
/* În geamuri, în locul stelelor, cifre: procente și sume, turcoaz la creștere, cărămizii la scădere, care zboară pe
   arc (autorul, 24.11.2026). 25.11.2026: „cam la jumătate și ele trebuie să se lungească când ies, ca și cum sunt trase
   într-o gaură neagră”: mici (apoi: „ai exagerat”, la mijloc: 7–9 px; au fost 10–12, apoi 5–6) și strânse cât zboară; spre marginea de sus pe unde ies, se întind
   tot mai mult în lungul drumului, se subțiază, grăbesc și se sting. Decor: se trag la întâmplare, nu vin din date. */
function cifra(){
  const sus = Math.random() < .55, mic = Math.random() < .75, v = mic ? Math.random() * 9.99 : 10 + Math.random() * 240;
  return {sus: sus, txt: (sus ? '+' : '−') + v.toFixed(2).replace('.', ',') + (mic ? '%' : '')};
}
WIN.forEach(function(w){ for (let i = 0; i < 20; i++) w.stars.push(Object.assign({u: Math.random(), f: .1 + Math.random() * .8, b: .4 + Math.random() * .6, len: .01 + Math.random() * .018}, cifra())); });

function geamuri(){
  const cxm = W / 2, cy = -.16 * H;
  WIN.forEach(function(w){
    const rxm = (w.rx1 + w.rx2) / 2, rym = (w.ry1 + w.ry2) / 2;
    cx.beginPath(); cx.ellipse(cxm, cy, rxm * W, rym * H, 0, Math.PI * .08, Math.PI * .92);
    cx.strokeStyle = 'rgba(' + w.tint + ',.08)'; cx.lineWidth = (w.ry2 - w.ry1) * H; cx.stroke();
    w.stars.forEach(function(st){
      const rx = (w.rx1 + (w.rx2 - w.rx1) * st.f) * W, ry = (w.ry1 + (w.ry2 - w.ry1) * st.f) * H;
      /* unde iese: arcul taie marginea de sus în stânga; „gaura” trage din ultimul sfert de drum până acolo */
      const uE = ((Math.PI - Math.asin(Math.min(1, -cy / ry))) / Math.PI - .08) / .84;
      const ex = Math.max(0, Math.min(1, (st.u - (uE - .2)) / .2)), tras = ex * ex;
      if (!RM){ const u0 = st.u; st.u = (st.u + w.speed * (.5 + st.f) * (1 + 2.5 * tras) * .016) % 1; if (st.u < u0) Object.assign(st, cifra()); }
      const ang = Math.PI * .08 + st.u * Math.PI * .84;
      const x1 = cxm + Math.cos(ang) * rx, y1 = cy + Math.sin(ang) * ry, a2 = ang - st.len * 8 * (1 + 4 * tras);
      const x2 = cxm + Math.cos(a2) * rx, y2 = cy + Math.sin(a2) * ry;
      if (y1 < -6 && y2 < -6) return;
      const col = st.sus ? SUS : JOS, a = (.4 + st.b * .5) * (1 - .6 * tras);
      cx.beginPath(); cx.moveTo(x1, y1); cx.lineTo(x2, y2);                       // dâra din urmă
      cx.strokeStyle = 'rgba(' + col + ',' + (a * .35) + ')'; cx.lineWidth = 1; cx.stroke();
      cx.save(); cx.translate(x1, y1); cx.rotate(Math.atan2(y2 - y1, x2 - x1));   // capul în față, cifra în urmă
      cx.scale(1 + 9 * tras, 1 - .65 * ex);                                        // întinsă și subțiată spre ieșire
      cx.font = '600 ' + (6 + st.b * 3).toFixed(1) + 'px "Saira Condensed"'; cx.textAlign = 'left'; cx.textBaseline = 'middle';
      cx.fillStyle = 'rgba(' + col + ',' + a + ')'; cx.fillText(st.txt, 0, 0); cx.restore();
    });
    [[w.rx1, w.ry1], [w.rx2, w.ry2]].forEach(function(r){
      cx.beginPath(); cx.ellipse(cxm, cy, r[0] * W, r[1] * H, 0, Math.PI * .06, Math.PI * .94);
      cx.strokeStyle = 'rgba(' + w.tint + ',.5)'; cx.lineWidth = 1.6; cx.stroke();
    });
  });
}

function mediu(){
  const cxm = W / 2;
  DUST.forEach(function(d){
    const dx = d.x * W + (mx - .5) * 60 * d.z * (RM ? 0 : 1), dy = d.y * H + (my - .5) * 44 * d.z * (RM ? 0 : 1);
    cx.beginPath(); cx.arc(dx, dy, d.s * d.z, 0, 7); cx.fillStyle = 'rgba(159,212,245,' + (.05 + d.z * .07) + ')'; cx.fill();
  });
  geamuri();
  for (const s of [-1, 1]) for (let i = 0; i < 3; i++){
    cx.beginPath(); cx.ellipse(cxm + s * (.60 + i * .13) * W, H * .5, (.17 + i * .05) * W, (.64 + i * .08) * H, 0, 0, Math.PI * 2);
    cx.strokeStyle = 'rgba(' + LAMP + ',' + (.18 - i * .05) + ')'; cx.lineWidth = 1.8 - i * .4; cx.stroke();
  }
  for (let i = 0; i < 3; i++){
    cx.beginPath(); cx.ellipse(cxm, H * 1.07, (.26 + i * .19) * W, (.13 + i * .075) * H, 0, Math.PI, Math.PI * 2);
    cx.strokeStyle = 'rgba(' + LAMP + ',' + (.22 - i * .06) + ')'; cx.lineWidth = 1.8; cx.stroke();
  }
}

/* ── Holograma ───────────────────────────────────────────
   Seria e fixă, ca să arate la fel la fiecare deschidere (un generator cu sămânță): întâi scade, apoi își revine.
   Decor, nu date: nicio cifră pe ecran. */
const SERIE = (function(){
  let a = 7; const rnd = function(){ a = (a * 16807) % 2147483647; return a / 2147483647; };
  const r = []; let c = 100;
  for (let i = 0; i < 32; i++){
    const tend = i < 13 ? -1.5 : (i < 17 ? .2 : 1.6), o = c;
    c = o + tend + (rnd() - .5) * 4.2;
    r.push({o: o, c: c, h: Math.max(o, c) + rnd() * 1.8 + .3, l: Math.min(o, c) - rnd() * 1.8 - .3});
  }
  return r;
})();

function holograma(){
  const cxm = W / 2, bob = RM ? 0 : Math.sin(t * .8) * 4;
  const pw = Math.min(W * .5, H * 1.05), ph = H * .4, x0 = cxm - pw / 2, y0 = H * .19 + bob, yb = H * .86;
  const pal = RM ? 1 : (.9 + .1 * Math.sin(t * 23) * Math.sin(t * 7.3));               // pâlpâirea
  const glitch = !RM && (t % 6.1) < .1;
  /* proiectorul: inelele de pe podea și miezul */
  const prx = pw * .3;
  for (let i = 0; i < 4; i++){
    cx.beginPath(); cx.ellipse(cxm, yb, prx * (1 - i * .2), prx * (1 - i * .2) * .16, 0, 0, 7);
    cx.strokeStyle = 'rgba(' + (i % 2 ? SUS : LAMP) + ',' + (.55 - i * .1) + ')'; cx.lineWidth = 1.4;
    if (i === 1){ cx.setLineDash([14, 10]); cx.lineDashOffset = -t * 30; }
    cx.stroke(); cx.setLineDash([]);
  }
  const mz = cx.createRadialGradient(cxm, yb, 0, cxm, yb, prx * .6);
  mz.addColorStop(0, 'rgba(' + SUS + ',.55)'); mz.addColorStop(1, 'rgba(' + SUS + ',0)');
  cx.fillStyle = mz; cx.beginPath(); cx.ellipse(cxm, yb, prx * .6, prx * .1, 0, 0, 7); cx.fill();
  /* conul de lumină */
  const ybot = y0 + ph + 14;
  const con = cx.createLinearGradient(0, yb, 0, ybot);
  con.addColorStop(0, 'rgba(' + SUS + ',' + (.16 * pal) + ')'); con.addColorStop(1, 'rgba(' + SUS + ',.015)');
  cx.fillStyle = con; cx.beginPath(); cx.moveTo(cxm - prx * .55, yb); cx.lineTo(x0 + pw * .04, ybot);
  cx.lineTo(x0 + pw * .96, ybot); cx.lineTo(cxm + prx * .55, yb); cx.closePath(); cx.fill();
  for (let i = 0; i < 9; i++){                                                     // razele din con
    const f = (i + .5) / 9, xa = cxm - prx * .55 + f * prx * 1.1, xb = x0 + pw * (.04 + f * .92);
    cx.beginPath(); cx.moveTo(xa, yb); cx.lineTo(xb, ybot);
    cx.strokeStyle = 'rgba(' + SUS + ',' + (.05 + .05 * Math.sin(t * 2 + i)) * pal + ')'; cx.lineWidth = 1; cx.stroke();
  }
  /* panoul: grila și colțurile */
  cx.save(); cx.globalAlpha = pal;
  const pan = cx.createLinearGradient(0, y0, 0, y0 + ph);
  pan.addColorStop(0, 'rgba(' + SUS + ',.02)'); pan.addColorStop(1, 'rgba(' + SUS + ',.07)');
  cx.fillStyle = pan; cx.fillRect(x0, y0, pw, ph);
  cx.strokeStyle = 'rgba(' + SUS + ',.09)'; cx.lineWidth = 1;
  for (let i = 1; i < 6; i++){ const y = y0 + ph * i / 6; cx.beginPath(); cx.moveTo(x0, y); cx.lineTo(x0 + pw, y); cx.stroke(); }
  for (let i = 1; i < 8; i++){ const x = x0 + pw * i / 8; cx.beginPath(); cx.moveTo(x, y0); cx.lineTo(x, y0 + ph); cx.stroke(); }
  cx.strokeStyle = 'rgba(' + LAMP + ',.8)'; cx.lineWidth = 1.6; const k = 22;
  [[x0, y0, 1, 1], [x0 + pw, y0, -1, 1], [x0, y0 + ph, 1, -1], [x0 + pw, y0 + ph, -1, -1]].forEach(function(c){
    cx.beginPath(); cx.moveTo(c[0] + c[2] * k, c[1]); cx.lineTo(c[0], c[1]); cx.lineTo(c[0], c[1] + c[3] * k); cx.stroke();
  });
  for (let i = 0; i <= 32; i += 4){                                               // gradațiile, fără cifre
    const x = x0 + pw * (i + .5) / 33; cx.beginPath(); cx.moveTo(x, y0 + ph); cx.lineTo(x, y0 + ph + 6);
    cx.strokeStyle = 'rgba(' + LAMP + ',.5)'; cx.stroke();
  }
  /* lumânările, în relief */
  const ser = SERIE.map(function(c){ return Object.assign({}, c); }), u = ser[ser.length - 1];
  if (!RM){ u.c = u.o + 3.2 + Math.sin(t * 1.3) * 2.2 + Math.sin(t * 4.1) * .6; u.h = Math.max(u.h, u.c + .4); }
  let lo = 1e9, hi = -1e9; ser.forEach(function(c){ lo = Math.min(lo, c.l); hi = Math.max(hi, c.h); });
  const Y = function(v){ return y0 + ph * .08 + (hi - v) / (hi - lo) * ph * .84; };
  const slot = pw / (ser.length + 1), bw = slot * .56, ad = slot * .26;
  const scan = x0 + ((t * .09) % 1) * pw;
  function lumanari(dx, culoare, alfa){
    ser.forEach(function(c, i){
      const x = x0 + slot * (i + 1) - bw / 2 + dx, col = culoare || (c.c >= c.o ? SUS : JOS);
      const yt = Y(Math.max(c.o, c.c)), ybt = Math.max(Y(Math.min(c.o, c.c)), yt + 2);
      const ap = Math.max(0, 1 - Math.abs(x + bw / 2 - scan) / (slot * 2.5));         // raza aprinde ce atinge
      const a = alfa * (.75 + ap * .5);
      cx.shadowColor = 'rgba(' + col + ',.6)';
      cx.strokeStyle = 'rgba(' + col + ',' + Math.min(1, .8 * a) + ')'; cx.lineWidth = 1.3;
      cx.beginPath(); cx.moveTo(x + bw / 2 + ad / 2, Y(c.h) - ad / 2); cx.lineTo(x + bw / 2 + ad / 2, Y(c.l) - ad / 2); cx.stroke();
      cx.fillStyle = 'rgba(' + col + ',' + .16 * a + ')';                              // latura
      cx.beginPath(); cx.moveTo(x + bw, yt); cx.lineTo(x + bw + ad, yt - ad); cx.lineTo(x + bw + ad, ybt - ad); cx.lineTo(x + bw, ybt); cx.fill();
      cx.fillStyle = 'rgba(' + col + ',' + .5 * a + ')';                               // capacul
      cx.beginPath(); cx.moveTo(x, yt); cx.lineTo(x + ad, yt - ad); cx.lineTo(x + bw + ad, yt - ad); cx.lineTo(x + bw, yt); cx.fill();
      cx.fillStyle = 'rgba(' + col + ',' + .3 * a + ')'; cx.fillRect(x, yt, bw, ybt - yt);   // fața
      cx.strokeStyle = 'rgba(' + col + ',' + Math.min(1, .95 * a) + ')'; cx.lineWidth = 1.2; cx.strokeRect(x, yt, bw, ybt - yt);
    });
  }
  cx.shadowBlur = 14;
  if (glitch){ lumanari(5, JOS, .35); lumanari(-5, SUS, .35); }
  lumanari(0, null, 1);
  cx.shadowBlur = 0;
  /* media mobilă, chihlimbarie */
  cx.beginPath();
  ser.forEach(function(c, i){
    let s = 0, n = 0; for (let j = Math.max(0, i - 4); j <= i; j++){ s += ser[j].c; n++; }
    const x = x0 + slot * (i + 1), y = Y(s / n); i ? cx.lineTo(x, y) : cx.moveTo(x, y);
  });
  cx.strokeStyle = 'rgba(' + LAMP + ',.85)'; cx.lineWidth = 1.6; cx.shadowBlur = 10; cx.shadowColor = 'rgba(' + LAMP + ',.8)'; cx.stroke();
  cx.shadowBlur = 0;
  /* ultima lumânare: linia ei până la margine și punctul care pulsează */
  const yu = Y(u.c), xu = x0 + slot * ser.length + bw / 2;
  cx.setLineDash([4, 5]); cx.strokeStyle = 'rgba(' + SUS + ',.6)'; cx.lineWidth = 1;
  cx.beginPath(); cx.moveTo(xu, yu); cx.lineTo(x0 + pw, yu); cx.stroke(); cx.setLineDash([]);
  cx.beginPath(); cx.arc(x0 + pw, yu, 3 + (RM ? 0 : Math.sin(t * 4) * 1.2), 0, 7); cx.fillStyle = 'rgba(' + SUS + ',1)'; cx.fill();
  /* raza care scanează */
  const sg = cx.createLinearGradient(scan - 40, 0, scan + 2, 0);
  sg.addColorStop(0, 'rgba(' + SUS + ',0)'); sg.addColorStop(1, 'rgba(' + SUS + ',.16)');
  cx.fillStyle = sg; cx.fillRect(scan - 40, y0, 42, ph);
  cx.fillStyle = 'rgba(190,255,240,.55)'; cx.fillRect(scan, y0, 1.2, ph);
  /* liniile de hologramă */
  cx.fillStyle = 'rgba(6,8,12,.28)';
  for (let y = y0 + ((t * 20) % 3); y < y0 + ph; y += 3) cx.fillRect(x0, y, pw, 1);
  cx.restore();
  if (REZ){ REZ.style.top = (y0 + ph * .3) + 'px'; REZ.style.opacity = glitch ? .55 : Math.min(1, .25 + pal * .8); }
}

function cadru(){
  t += RM ? 0 : .016;
  const s = Math.min(1, H / 1000, W / 1600), ingust = W < 900, par = RM ? 0 : 1;
  N.forEach(function(n){
    const x = ingust ? (n.x < .5 ? .1 : .9) : n.x;   // pe ecran îngust, mai spre margini
    const tx = x * W + (mx - .5) * 26 * par, ty = n.y * H + (my - .5) * 18 * par, tr = n.r * s;
    if (!n.gata){ n.px = tx; n.py = ty; n.gata = 1; }
    n.px += (tx - n.px) * .08; n.py += (ty - n.py) * .08; n.cr += (tr - n.cr) * .08;
    n.hov += (n.h - n.hov) * .15;
    n.a.style.left = n.px + 'px'; n.a.style.top = n.py + 'px';
    n.a.style.width = n.a.style.height = (2.1 * n.cr) + 'px';
  });
  cx.font = '600 100px "Saira Condensed"';                                        // mărimea comună a numelor
  let lung = 0; N.forEach(function(n){ lung = Math.max(lung, cx.measureText(n.nume).width + 12 * (n.nume.length - 1)); });
  LITERA = lung ? Math.min(.7 * .5 * 1.05, 100 * 2.05 * .78 / lung) : .3;           // × R: panoul e 2,05 R pe 1,05 R
  cx.clearRect(0, 0, W, H);
  mediu(); holograma(); N.forEach(proiectie);
  requestAnimationFrame(cadru);
}
cadru();
})();
"""


def _proiectie(adresa: str, nume: str, x: float, y: float) -> str:
    return (f'<a class="proiectie" href="{escape(adresa)}" data-x="{x}" data-y="{y}" '
            f'style="left:{x * 100:g}%;top:{y * 100:g}%"><b>{escape(nume)}</b></a>')


def _rezultat(r: dict | None) -> str:
    """Rezultatul net al contului, sus în mijlocul hologramei, numai cifra (autorul, 24.11.2026: „e bun, dar e prea
    mare; fără explicație în cuvinte; un pic mai sus”); `r`: `pl` (pentru semn), `suma`, `procent`, iar la mouse
    `explicatie` (Manualul, P/L CONT), `compunere` și `citit`: sursa rămâne la un pas. Fără cifră, nimic."""
    if not r:
        return ""
    fel = "plus" if r["pl"] > 0 else "minus" if r["pl"] < 0 else ""
    procent = f'<span class="pc">{escape(r["procent"])}</span>' if r.get("procent") else ""
    titlu = chr(10).join(x for x in (r.get("explicatie"), r.get("compunere"), r.get("citit")) if x)
    return (f'<a class="rezultat {fel}" href="/pozitii" title="{escape(titlu)}">'
            f'<b>{escape(r["suma"])}{procent}</b></a>')


# Cât contul se citește din nou (`citeste`), pagina întreabă `/rezultat-start` la 2 secunde și, la sfârșit, pune
# cifra nouă în același element (scena îl ține în `REZ`: se schimbă conținutul, nu elementul).
# Cât așteaptă, cifrele se amestecă (autorul, 8.12.2026: „cifre care se schimbă până se termină actualizarea și arată
# cifra corectă”): numai cifrele; semnul, punctele, virgula și „lei” stau pe loc. La sosire, cifra corectă se fixează
# de la stânga la dreapta, în ~1 secundă (`FIXARE`). Ce s-a fixat e textul serverului, neschimbat.
ACTUALIZARE_JS = r"""
(function(){
  const rez = document.querySelector('a.rezultat');
  if (!rez) return;
  const PAS = 60, FIXARE = 1000;
  const cifra = () => String(Math.floor(Math.random() * 10));
  const amestec = (t, de_la) => t.replace(/\d/g, (c, i) => i < de_la ? c : cifra());
  function parti(a){        // [nodul sumei, nodul procentului] din <b>suma<span class="pc">procent</span></b>
    const b = a.querySelector('b'); if (!b) return [];
    const suma = [...b.childNodes].find(n => n.nodeType === 3), pc = b.querySelector('.pc');
    return [suma, pc].filter(Boolean);
  }
  const inceput = parti(rez).map(n => n.textContent);
  let tinta = inceput, cronometru = setInterval(() => {
    parti(rez).forEach((n, k) => { n.textContent = amestec(tinta[k], 0); });
  }, PAS);
  function fixeaza(nou){
    clearInterval(cronometru);
    rez.className = nou.className; rez.title = nou.title; rez.innerHTML = nou.innerHTML;   // culoarea, după semn
    const noduri = parti(rez), finale = noduri.map(n => n.textContent), t0 = performance.now();
    (function cadru(){
      const f = Math.min(1, (performance.now() - t0) / FIXARE);
      noduri.forEach((n, k) => { n.textContent = amestec(finale[k], Math.ceil(f * finale[k].length)); });
      if (f < 1) requestAnimationFrame(cadru);
      else noduri.forEach((n, k) => { n.textContent = finale[k]; });
    })();
  }
  function opreste(){        // fără cifră nouă: rămâne ultima citire, cum era
    clearInterval(cronometru);
    parti(rez).forEach((n, k) => { n.textContent = inceput[k]; });
    rez.classList.remove('vechi'); const a = rez.querySelector('.act'); if (a) a.remove();
  }
  function intreaba(){
    fetch('/rezultat-start', {cache: 'no-store'}).then(r => r.json()).then(s => {
      if (s.citeste) { setTimeout(intreaba, 2000); return; }
      const t = document.createElement('div'); t.innerHTML = s.html || '';
      const nou = t.querySelector('a.rezultat');
      if (nou) fixeaza(nou); else opreste();
      if (s.eroare) rez.title = s.eroare + '; se arată ultima citire.\n' + rez.title;
    }).catch(() => setTimeout(intreaba, 5000));
  }
  setTimeout(intreaba, 2000);
})();
"""


def document(rezultat: dict | None = None, citeste: bool = False) -> str:
    """Pagina întreagă, fără bara de sus a celorlalte pagini (autorul: „nu își mai are rostul” aici). `citeste`: contul
    se citește din nou acum; cifra de pe ecran e ultima citire, stinsă, și se înlocuiește singură (`ACTUALIZARE_JS`)."""
    rez = _rezultat(rezultat)
    if citeste:
        act = '<span class="act">se actualizează…</span>'
        rez = (rez.replace('class="rezultat ', 'class="rezultat vechi ', 1).replace("</b></a>", f"</b>{act}</a>", 1)
               if rez else f'<a class="rezultat vechi" href="/pozitii">{act}</a>')
    elif not rez:    # B76 (auditul v2): centrul gol părea o eroare; spune de ce lipsește cifra
        rez = ('<a class="rezultat" href="/pozitii" title="Contul brokerului nu e citit încă: pe „Portofoliu”, '
               '„Actualizează API”."><span class="act">contul necitit</span></a>')
    return ('<!doctype html><html lang="ro"><head><meta charset="utf-8"><title>MyMoneyLab</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'<style>{fonturi_css()}{CSS}</style></head><body>'
            '<canvas id="scena" role="img" aria-label="O hologramă: un grafic cu lumânări care scade, apoi își '
            'revine, proiectat deasupra podelei."></canvas>'
            '<div class="hud-sus"><div class="marca">MyMoneyLab</div><span class="sub" id="data"></span></div>'
            '<nav class="proiectii" aria-label="Secțiunile">' + "".join(_proiectie(*x) for x in PROIECTII) + '</nav>'
            + rez +
            '<div class="hud-jos">MyMoneyLab · contul brokerului și bursa de la București, pe acest PC</div>'
            f'<script>{SCENA_JS}</script>' + (f'<script>{ACTUALIZARE_JS}</script>' if citeste else '')
            + '</body></html>')
