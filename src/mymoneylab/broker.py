"""API-ul brokerului (datoriile 6 și 9; `docs/API-broker.md`, „Legătura” și „Planul”): clientul propriu,
biblioteca standard, numai citire.

- **Parola** stă în Windows Credential Manager, pusă o dată de autor (`TINTA`, de tip „generic”: codul de
  utilizator și parola); codul o citește cu `CredReadW`, prin `ctypes`. Nu intră în depozit, în teste, în
  `date/personal/` și nici în ce întoarce clientul: răspunsul la `login` o repetă în `prm`, iar `cere` o scoate.
- **Legătura**: WebSocket (RFC 6455) peste `socket` și `ssl`, subprotocolul `apitv`, o singură conexiune.
  Cererile pleacă una după alta: răspunsurile vin în ordinea cererilor, fără identificator, deci fiecare
  cerere își așteaptă răspunsul, cu același `cmd` și cu parametrii ei repetați în `prm` (altfel, răspunsurile
  s-au decalat). Un mesaj fără `cmd` se sare (`nesolicitate`, numai numele câmpurilor). O legătură ruptă sau
  decalată se redeschide, cu login, și cererea se reia o dată (`redeschideri`; 5.11.2026).
- **Limita** API-ului: 20 de comenzi la 10 secunde, peste ea răspunsul e o eroare. Clientul ține o fereastră
  glisantă de `LIMITA` cereri la `FEREASTRA` secunde (18, cu loc, ca `broker-api-mcp`) și așteaptă
  înainte de a trimite; e singurul loc care măsoară traficul.
- **Răspunsul**: `{"cmd", "prm", …}`; eroarea, în `err` (`EroareAPI`); tabelele, în `data`, pe coloane
  (un vector pe câmp), sau o listă de tabele; `randuri` le întoarce rând cu rând.

Comenzile care trimit ordine nu sunt aici și nu se adaugă (actul adițional, 4.2). Probat pe un server fals,
local (`tests/test_broker.py`); pe `api.example.com`, numai deschiderea (3.11.2026: TLS 1.3, `apitv`
acceptat, fără login). Neverificat până la activarea accesului: login-ul, forma răspunsurilor reale și a
datelor din `dstart` și `dend` (`zi_api`, după exemplul din documentație: „1nov20”).

`py -m mymoneylab.broker verifica [--demo]`: legătura și login-ul, fără să afișeze parola.
`py -m mymoneylab.broker istoric SIMBOL AAAA-LL-ZZ AAAA-LL-ZZ [--demo]`: `DailyValues` și `Trades` pe
interval, câte rânduri, prima și ultima zi (adâncimea, datoria 6).
`py -m mymoneylab.broker forma [--demo]`: `Portfolio`, `Orders` și `Activity` pe cont, numai câte rânduri,
numele câmpurilor și numărătorile pe `PType`, `Status`, `OpType` — nicio cantitate, niciun preț, niciun simbol.
"""
import base64
import ctypes
import hashlib
import json
import os
import socket
import ssl
import struct
import sys
import time
from collections import deque
from datetime import date
from urllib.parse import urlsplit

ADRESA = "wss://api.example.com:443"
SUBPROTOCOL = "apitv"
TINTA = "MyMoneyLab-Broker"
LIMITA, FEREASTRA = 18, 10.0
NESOLICITATE = 3      # mesaje fără `cmd` sărite la o cerere, înainte de a socoti legătura ruptă
_GUID = b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
_LUNI = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
CUM_SE_PUNE = (f'în „Command Prompt”: cmdkey /generic:{TINTA} /user:CODUL_DE_UTILIZATOR /pass '
               f'(cere parola, fără s-o afișeze)')


class EroareAPI(Exception):
    """Răspunsul serverului, cu `err`; sau o legătură care nu respectă protocolul."""


class LegaturaRupta(EroareAPI):
    """Legătura nu mai e bună: închisă de server, căzută, sau cu răspunsurile decalate față de cereri (un răspuns
    la altă cerere). Clientul logat o redeschide și reia cererea o dată (`Client.cere`)."""


# --- Parola, din Windows Credential Manager ---

class _CREDENTIALW(ctypes.Structure):
    _fields_ = [("Flags", ctypes.c_uint32), ("Type", ctypes.c_uint32), ("TargetName", ctypes.c_wchar_p),
                ("Comment", ctypes.c_wchar_p), ("LastWritten", ctypes.c_uint64),
                ("CredentialBlobSize", ctypes.c_uint32), ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
                ("Persist", ctypes.c_uint32), ("AttributeCount", ctypes.c_uint32), ("Attributes", ctypes.c_void_p),
                ("TargetAlias", ctypes.c_wchar_p), ("UserName", ctypes.c_wchar_p)]


_GENERIC = 1


def _advapi():
    a = ctypes.WinDLL("advapi32", use_last_error=True)
    a.CredReadW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32,
                            ctypes.POINTER(ctypes.POINTER(_CREDENTIALW))]
    a.CredReadW.restype = ctypes.c_bool
    a.CredFree.argtypes = [ctypes.c_void_p]
    return a


def citeste_parola(tinta: str = TINTA, cum_se_pune: str = CUM_SE_PUNE) -> tuple:
    """(codul de utilizator, parola) din credențialul generic `tinta`. Parola: blobul în UTF-16, cum o pune
    `cmdkey` și dialogul Windows."""
    if os.name != "nt":
        raise EroareAPI("parola se citește din Windows Credential Manager; sistemul nu e Windows")
    a, p = _advapi(), ctypes.POINTER(_CREDENTIALW)()
    if not a.CredReadW(tinta, _GENERIC, 0, ctypes.byref(p)):
        raise EroareAPI(f"credențialul „{tinta}” lipsește din Windows Credential Manager (eroarea "
                        f"{ctypes.get_last_error()}); se pune {cum_se_pune}")
    try:
        c = p.contents
        blob = ctypes.string_at(c.CredentialBlob, c.CredentialBlobSize)
        return c.UserName or "", blob.decode("utf-16-le")
    finally:
        a.CredFree(p)


# --- WebSocket, RFC 6455: numai ce cere un client ---

def _primeste_exact(sock, n: int) -> bytes:
    b = bytearray()
    while len(b) < n:
        x = sock.recv(n - len(b))
        if not x:
            raise LegaturaRupta("serverul a închis legătura")
        b += x
    return bytes(b)


def cadru(opcode: int, date_: bytes, masca: bytes | None = None) -> bytes:
    """Un cadru întreg (FIN). Clientul mascează (`masca`, 4 octeți); serverul, nu."""
    n = len(date_)
    m = 0x80 if masca else 0
    if n < 126:
        lungime = bytes([m | n])
    elif n < 65536:
        lungime = bytes([m | 126]) + struct.pack(">H", n)
    else:
        lungime = bytes([m | 127]) + struct.pack(">Q", n)
    cap = bytes([0x80 | opcode]) + lungime
    if not masca:
        return cap + date_
    return cap + masca + bytes(x ^ masca[i % 4] for i, x in enumerate(date_))


def citeste_cadru(sock) -> tuple:
    """(fin, opcode, date), cu masca scoasă dacă există."""
    b0, b1 = _primeste_exact(sock, 2)
    n = b1 & 0x7F
    if n == 126:
        n = struct.unpack(">H", _primeste_exact(sock, 2))[0]
    elif n == 127:
        n = struct.unpack(">Q", _primeste_exact(sock, 8))[0]
    masca = _primeste_exact(sock, 4) if b1 & 0x80 else None
    date_ = _primeste_exact(sock, n)
    if masca:
        date_ = bytes(x ^ masca[i % 4] for i, x in enumerate(date_))
    return bool(b0 & 0x80), b0 & 0x0F, date_


def accept(cheie: str) -> str:
    return base64.b64encode(hashlib.sha1(cheie.encode() + _GUID).digest()).decode()


class WebSocket:
    def __init__(self, adresa: str, subprotocol: str = SUBPROTOCOL, timeout: float = 30,
                 context: ssl.SSLContext | None = None):
        u = urlsplit(adresa)
        if u.scheme not in ("ws", "wss"):
            raise EroareAPI(f"adresa „{adresa}” nu e ws:// sau wss://")
        port = u.port or (443 if u.scheme == "wss" else 80)
        s = socket.create_connection((u.hostname, port), timeout=timeout)
        if u.scheme == "wss":
            s = (context or ssl.create_default_context()).wrap_socket(s, server_hostname=u.hostname)
        self.sock = s
        try:
            self._strangere_de_mana(u.hostname, port, u.path or "/", subprotocol)
        except BaseException:
            s.close()
            raise

    def _strangere_de_mana(self, gazda, port, cale, subprotocol):
        cheie = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {cale} HTTP/1.1\r\nHost: {gazda}:{port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {cheie}\r\nSec-WebSocket-Version: 13\r\n"
                           f"Sec-WebSocket-Protocol: {subprotocol}\r\n\r\n").encode())
        cap = b""
        while b"\r\n\r\n" not in cap:
            x = self.sock.recv(4096)
            if not x:
                raise EroareAPI("serverul a închis legătura la deschidere")
            cap += x
            if len(cap) > 65536:
                raise EroareAPI("răspunsul la deschidere nu se termină")
        cap, rest = cap.split(b"\r\n\r\n", 1)
        if rest:
            raise EroareAPI("serverul a trimis date înainte de a fi întrebat")
        linii = cap.decode("latin-1").split("\r\n")
        if len(linii[0].split()) < 2 or linii[0].split()[1] != "101":
            raise EroareAPI(f"serverul n-a deschis WebSocket-ul: {linii[0]}")
        antet = {k.strip().lower(): v.strip() for k, _, v in (x.partition(":") for x in linii[1:])}
        if antet.get("sec-websocket-accept") != accept(cheie):
            raise EroareAPI("Sec-WebSocket-Accept nu corespunde cheii trimise")
        if antet.get("sec-websocket-protocol") != subprotocol:
            raise EroareAPI(f"serverul n-a acceptat subprotocolul „{subprotocol}”")

    def trimite(self, text: str):
        self.sock.sendall(cadru(0x1, text.encode("utf-8"), os.urandom(4)))

    def primeste(self) -> str:
        """Următorul mesaj text, din cadrele lui; la ping răspunde cu pong."""
        bucati, opcode = [], None
        while True:
            fin, op, date_ = citeste_cadru(self.sock)
            if op == 0x9:
                self.sock.sendall(cadru(0xA, date_, os.urandom(4)))
                continue
            if op == 0xA:
                continue
            if op == 0x8:
                cod = struct.unpack(">H", date_[:2])[0] if len(date_) >= 2 else None
                raise LegaturaRupta(f"serverul a închis legătura (codul {cod}: {date_[2:].decode('utf-8', 'replace')})")
            if op != 0x0:
                opcode = op
            bucati.append(date_)
            if fin:
                break
        if opcode != 0x1:
            raise EroareAPI(f"mesaj de tipul {opcode}, nu text")
        return b"".join(bucati).decode("utf-8")

    def inchide(self):
        try:
            self.sock.sendall(cadru(0x8, struct.pack(">H", 1000), os.urandom(4)))
        except OSError:
            pass
        self.sock.close()


# --- Clientul ---

def zi_api(d: date) -> str:
    """Forma din exemplele documentației: 2 noiembrie 2026 → „2nov26”."""
    return f"{d.day}{_LUNI[d.month - 1]}{d:%y}"


def randuri(data) -> list:
    """Tabelul pe coloane (`{"Symbol": [...], "Close": [...]}`), sau o listă de tabele, rând cu rând."""
    if data is None:
        return []
    if isinstance(data, list):
        return [r for t in data for r in randuri(t)]
    coloane = list(data)
    if not coloane or not isinstance(data[coloane[0]], list):
        return [data]
    n = len(data[coloane[0]])
    if any(len(data[c]) != n for c in coloane):
        raise EroareAPI("coloanele tabelului au lungimi diferite")
    return [{c: data[c][i] for c in coloane} for i in range(n)]


def fara_dobanda(simbol_: dict) -> bool:
    """Titlul n-are dobândă acumulată (acțiune, ETF): `Symbol` fără scadență și fără cupon; netul = prețul. Probat
    5.11.2026: TVBETETF și TLV, `FinalDate` și `CouponY` nule; R3202A, amândouă date."""
    return bool(simbol_) and not simbol_.get("FinalDate") and simbol_.get("CouponY") is None


def piata(simbol_: dict) -> str:
    """Piața principală din `Market`: „(BVB) REGS” → „REGS”."""
    m = str(simbol_.get("Market") or "").split()
    if not m:
        raise EroareAPI(f"{simbol_.get('Symbol')}: `Symbol` fără `Market`")
    return m[-1]


class Client:
    """O conexiune, cererile pe rând, în limita de `LIMITA` la `FEREASTRA` secunde."""

    def __init__(self, adresa: str = ADRESA, *, timeout: float = 30, context: ssl.SSLContext | None = None,
                 limita: int = LIMITA, fereastra: float = FEREASTRA, ceas=time.monotonic, dormi=time.sleep):
        self.adresa, self.timeout, self.context = adresa, timeout, context
        self.limita, self.fereastra, self.ceas, self.dormi = limita, fereastra, ceas, dormi
        self._trimise, self.ws = deque(), None
        self._login = None          # (coduser, parola, demo), pentru redeschidere; numai în memorie
        self.nesolicitate = []      # mesajele fără `cmd`, numai numele câmpurilor (nicio valoare: pot fi din cont)
        self.redeschideri = []      # motivul fiecărei redeschideri a legăturii

    def __enter__(self):
        self.ws = WebSocket(self.adresa, timeout=self.timeout, context=self.context)
        return self

    def __exit__(self, *_):
        if self.ws:
            self.ws.inchide()
            self.ws = None

    def _asteapta_randul(self):
        while True:
            acum = self.ceas()
            while self._trimise and acum - self._trimise[0] >= self.fereastra:
                self._trimise.popleft()
            if len(self._trimise) < self.limita:
                self._trimise.append(acum)
                return
            self.dormi(self.fereastra - (acum - self._trimise[0]))

    def cere(self, cmd: str, **prm) -> dict:
        """Răspunsul la `cmd`, fără parola; `EroareAPI` pe `err` sau pe un răspuns la altă cerere. Pe o legătură
        ruptă (`LegaturaRupta`: închisă, căzută, decalată), clientul logat o redeschide, cu login, și reia cererea o
        dată (5.11.2026: un mesaj fără `cmd` a decalat răspunsurile dimineața; la 13:00 serverul a închis legătura și
        37 de cereri au plecat pe ea)."""
        if self.ws is None:
            raise EroareAPI("clientul nu e deschis (`with Client() as c:`)")
        try:
            return self._cere(cmd, prm)
        except (LegaturaRupta, OSError) as ex:
            if self._login is None or cmd == "login":
                if isinstance(ex, OSError):
                    raise LegaturaRupta(f"legătura a căzut: {ex}") from ex
                raise
            self.redeschideri.append(f"{cmd}: {ex}")
            self._redeschide()
            try:
                return self._cere(cmd, prm)
            except OSError as ex2:
                raise LegaturaRupta(f"legătura a căzut și după redeschidere: {ex2}") from ex2

    def _redeschide(self):
        try:
            self.ws.inchide()
        except OSError:
            pass
        self.ws = WebSocket(self.adresa, timeout=self.timeout, context=self.context)
        coduser, parola, demo = self._login
        self._verifica_login(self._cere("login", {"coduser": coduser, "parola": parola, "demo": demo}))

    def _cere(self, cmd: str, prm: dict) -> dict:
        self._asteapta_randul()
        self.ws.trimite(json.dumps({"cmd": cmd, "prm": prm}))
        for _ in range(NESOLICITATE + 1):
            try:
                r = json.loads(self.ws.primeste())
            except json.JSONDecodeError as ex:
                raise LegaturaRupta(f"răspunsul la {cmd} nu e JSON: {ex}")
            if not isinstance(r, dict):
                raise LegaturaRupta(f"răspunsul la {cmd} nu e un obiect JSON")
            if isinstance(r.get("prm"), dict):
                r["prm"].pop("parola", None)
            if r.get("err"):
                raise EroareAPI(f"{cmd}: {r['err']}")
            if r.get("cmd"):
                break
            self.nesolicitate.append(f"la {cmd}: câmpurile {sorted(r)}")
        else:
            raise LegaturaRupta(f"la {cmd}, {NESOLICITATE + 1} mesaje fără `cmd` la rând")
        if str(r["cmd"]).lower() != cmd.lower():
            raise LegaturaRupta(f"am cerut {cmd} și a venit răspunsul la {r['cmd']}")
        ecou = r.get("prm")
        if isinstance(ecou, dict):
            diferite = [k for k, v in prm.items() if k != "parola" and not isinstance(v, bool) and k in ecou
                        and str(ecou[k]) != str(v)]
            if diferite:
                raise LegaturaRupta(f"am cerut {cmd} cu {', '.join(f'{k}={prm[k]}' for k in diferite)} și a venit "
                                    f"răspunsul cu {', '.join(f'{k}={ecou[k]}' for k in diferite)}")
        return r

    @staticmethod
    def _verifica_login(r: dict) -> dict:
        if r.get("OK") is False:
            raise EroareAPI("login refuzat")
        return r

    def login(self, coduser: str, parola: str, demo: bool = False) -> dict:
        r = self._verifica_login(self.cere("login", coduser=coduser, parola=parola, demo=demo))
        self._login = (coduser, parola, demo)
        return r

    def daily_values(self, simbol: str, dstart: date, dend: date) -> list:
        return randuri(self.cere("DailyValues", symbol=simbol, dstart=zi_api(dstart), dend=zi_api(dend)).get("data"))

    def trades(self, simbol: str, dstart: date, dend: date) -> list:
        return randuri(self.cere("Trades", symbol=simbol, dstart=zi_api(dstart), dend=zi_api(dend)).get("data"))

    def symbol(self, simbol: str) -> dict:
        """Datele simbolului: `Market` („(BVB) REGT”, „(BVB) REGS”), la obligațiuni și `FinalDate`, `CouponY`."""
        r = randuri(self.cere("Symbol", symbol=simbol).get("data"))
        return r[0] if r else {}

    def level2(self, simbol: str, niveluri: int = 5) -> list:
        """Registrul de acum, de sus în jos: `BidQ`, `Bid`, `Ask`, `AskQ` și `BidNo`, `AskNo` (ordinele pe nivel)."""
        return randuri(self.cere("Level2", symbol=simbol, levels=niveluri).get("data"))

    # Parametrii celor trei, din documentația brokerului vândută în `broker-api-mcp` (`doc/index.html`,
    # `src/apiTools.ts`): `Portfolio` cu `data` null = azi; `Activity` cu `symbol` null = toate; `Orders` cu
    # `symbol` (obligatoriu, după documentație) și `dstart` null = fără filtru. Neprobat pe contul real până la `forma`.
    def portfolio(self, zi: date | None = None) -> list:
        return randuri(self.cere("Portfolio", data=zi_api(zi) if zi else None).get("data"))

    def activity(self, dstart: date, dend: date, simbol: str | None = None) -> list:
        return randuri(self.cere("Activity", symbol=simbol, dstart=zi_api(dstart), dend=zi_api(dend)).get("data"))

    def orders(self, simbol: str | None, dstart: date | None = None) -> list:
        return randuri(self.cere("Orders", symbol=simbol, dstart=zi_api(dstart) if dstart else None).get("data"))


def _rezumat(nume: str, rr: list) -> str:
    if not rr:
        return f"{nume}: niciun rând"
    zile = sorted(str(r.get("Date", ""))[:10] for r in rr)
    return f"{nume}: {len(rr)} rânduri, de la {zile[0]} la {zile[-1]}"


def _forma_tabel(nume: str, rr: list, dupa: str) -> str:
    """Câte rânduri, numele câmpurilor (în ordinea primei apariții) și câte pe fiecare valoare a lui `dupa` —
    o categorie, nu o cifră a contului."""
    campuri = list(dict.fromkeys(k for r in rr for k in r))
    pe = {}
    for r in rr:
        pe[str(r.get(dupa))] = pe.get(str(r.get(dupa)), 0) + 1
    return (f"{nume}: {len(rr)} rânduri; câmpuri: {', '.join(campuri) or '—'}"
            + (f"; {dupa}: " + ", ".join(f"{k} {n}" for k, n in sorted(pe.items())) if dupa in campuri else ""))


def forma(c: "Client", azi: date) -> list:
    """Liniile pentru `forma`: fiecare comandă separat, ca o eroare pe una să nu le oprească pe celelalte.
    `Orders` se cere întâi cu simbolul gol; dacă serverul îl refuză, pe fiecare simbol din `Portfolio`."""
    linii, simboluri, dstart = [], [], date(azi.year - 1, 1, 1)
    try:
        p = c.portfolio()
        simboluri = list(dict.fromkeys(str(r["Symbol"]) for r in p if r.get("Symbol")))
        linii.append(_forma_tabel("Portfolio", p, "PType") + f"; simboluri distincte: {len(simboluri)}")
    except EroareAPI as ex:
        linii.append(f"Portfolio: eroare: {ex}")
    try:
        linii.append(_forma_tabel("Orders (simbolul gol)", c.orders(None, dstart), "Status"))
    except EroareAPI as ex:
        linii.append(f"Orders (simbolul gol): eroare: {ex}")
        rr, erori = [], 0
        for s in simboluri:
            try:
                rr += c.orders(s, dstart)
            except EroareAPI:
                erori += 1
        linii.append(_forma_tabel(f"Orders (pe {len(simboluri)} simboluri, {erori} cu eroare)", rr, "Status"))
    try:
        linii.append(_forma_tabel(f"Activity ({dstart.isoformat()} – {azi.isoformat()})",
                                  c.activity(dstart, azi), "OpType"))
    except EroareAPI as ex:
        linii.append(f"Activity: eroare: {ex}")
    return linii


def main(argv, client=Client, parola=citeste_parola, azi=None) -> int:
    demo = "--demo" in argv
    argv = [a for a in argv if a != "--demo"]
    if not argv or argv[0] not in ("verifica", "istoric", "forma") or (argv[0] == "istoric" and len(argv) != 4):
        print(__doc__.strip().split("\n\n")[-1])
        return 2
    try:
        coduser, p = parola()
        with client() as c:
            c.login(coduser, p, demo)
            print(f"login: OK ({'demo' if demo else 'cont real, numai citire'})")
            if argv[0] == "istoric":
                simbol, a, b = argv[1].upper(), date.fromisoformat(argv[2]), date.fromisoformat(argv[3])
                print(_rezumat("DailyValues", c.daily_values(simbol, a, b)))
                print(_rezumat("Trades", c.trades(simbol, a, b)))
            if argv[0] == "forma":
                print("\n".join(forma(c, azi or date.today())))
    except (EroareAPI, OSError, ValueError) as ex:
        print(f"nu merge: {ex}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
