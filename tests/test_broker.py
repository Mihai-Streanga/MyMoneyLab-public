"""Clientul brokerului pe un server WebSocket fals, local (127.0.0.1, fără TLS): strângerea de mână, cadrele,
erorile, limita de cereri, parola scoasă din răspuns; citirea parolei pe un credențial temporar din Windows
Credential Manager. Nu acoperă: TLS-ul (probat o dată de mână pe api.example.com, fără login) și forma reală
a răspunsurilor (după activare)."""
import io
import json
import os
import socket
import struct
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date

from mymoneylab import broker as tv


class ServerFals:
    """Un client; conexiunile, una după alta (`conexiuni`, numărate). `raspunde(mesaj) -> [cadre]` dă cadrele trimise
    înapoi la fiecare cerere; `INCHIDE` în loc de cadre închide legătura, fără cadru de închidere."""

    def __init__(self, raspunde, protocol=tv.SUBPROTOCOL, accept_gresit=False):
        self.raspunde, self.protocol, self.accept_gresit = raspunde, protocol, accept_gresit
        self.primite, self.pong, self.nemascate, self.cap, self.conexiuni = [], [], 0, "", 0
        self.s = socket.create_server(("127.0.0.1", 0))
        self.adresa = f"ws://127.0.0.1:{self.s.getsockname()[1]}"
        self.fir = threading.Thread(target=self._serveste, daemon=True)
        self.fir.start()

    def _serveste(self):
        while True:
            try:
                c, _ = self.s.accept()
            except OSError:
                return
            self.conexiuni += 1
            self._conexiune(c)

    def _conexiune(self, c):
        with c:
            cap = b""
            while b"\r\n\r\n" not in cap:
                cap += c.recv(4096)
            self.cap = cap.decode()
            antet = {k.strip().lower(): v.strip() for k, _, v in (x.partition(":") for x in self.cap.split("\r\n")[1:])}
            cheie = "x" if self.accept_gresit else antet["sec-websocket-key"]
            c.sendall((f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                       f"Sec-WebSocket-Accept: {tv.accept(cheie)}\r\nSec-WebSocket-Protocol: {self.protocol}\r\n\r\n")
                      .encode())
            try:
                while True:
                    c.settimeout(5)
                    b1 = c.recv(2, socket.MSG_PEEK)[1:2]
                    if b1 and not b1[0] & 0x80:
                        self.nemascate += 1
                    fin, op, date_ = tv.citeste_cadru(c)
                    if op == 0x8:
                        return
                    if op == 0xA:
                        self.pong.append(date_)
                        continue
                    m = json.loads(date_)
                    self.primite.append(m)
                    cadre = self.raspunde(m)
                    if cadre is INCHIDE:
                        return
                    for x in cadre:
                        c.sendall(x)
            except (tv.EroareAPI, OSError, IndexError):
                return

    def inchide(self):
        self.s.close()
        self.fir.join(5)


INCHIDE = object()


def text(obiect) -> bytes:
    return tv.cadru(0x1, json.dumps(obiect).encode())


def ecou(m):
    """Răspunsul ca în documentație: comanda și parametrii repetați, cu `OK`; la `login`, cu parola."""
    return [text({"cmd": m["cmd"], "prm": m["prm"], "OK": True})]


class Legatura(unittest.TestCase):
    def server(self, raspunde=ecou, **k):
        s = ServerFals(raspunde, **k)
        self.addCleanup(s.inchide)
        return s

    def test_login_trimite_parola_si_n_o_intoarce(self):
        s = self.server()
        with tv.Client(s.adresa) as c:
            r = c.login("cod", "secret", demo=True)
        self.assertEqual(s.primite, [{"cmd": "login", "prm": {"coduser": "cod", "parola": "secret", "demo": True}}])
        self.assertEqual(r["prm"], {"coduser": "cod", "demo": True})
        self.assertNotIn("secret", json.dumps(r))
        self.assertIn("Sec-WebSocket-Protocol: apitv", s.cap)
        self.assertEqual(s.nemascate, 0)

    def test_eroarea_din_err(self):
        s = self.server(lambda m: [text({"cmd": m["cmd"], "prm": m["prm"], "err": "maxim 20 comenzi in 10 secunde"})])
        with tv.Client(s.adresa) as c, self.assertRaisesRegex(tv.EroareAPI, "maxim 20 comenzi"):
            c.cere("Portfolio", data=None)

    def test_login_refuzat(self):
        s = self.server(lambda m: [text({"cmd": "login", "prm": {}, "OK": False})])
        with tv.Client(s.adresa) as c, self.assertRaisesRegex(tv.EroareAPI, "login refuzat"):
            c.login("cod", "gresit")

    def test_raspunsul_la_alta_comanda(self):
        s = self.server(lambda m: [text({"cmd": "Portfolio", "prm": {}})])
        with tv.Client(s.adresa) as c, self.assertRaisesRegex(tv.EroareAPI, "am cerut Symbol"):
            c.cere("Symbol", symbol="R3202A")

    def test_mesajul_fara_cmd_se_sare(self):
        """5.11.2026, dimineața: un mesaj fără `cmd` înaintea răspunsului; se sare și se notează numai câmpurile."""
        s = self.server(lambda m: [text({"Tip": "x", "Mesaj": "y"}), *ecou(m)])
        with tv.Client(s.adresa) as c:
            self.assertEqual(c.cere("Trades", symbol="R3003C")["prm"]["symbol"], "R3003C")
            self.assertEqual(c.cere("Trades", symbol="R3004A")["prm"]["symbol"], "R3004A")    # nedecalat
            self.assertEqual(c.nesolicitate, ["la Trades: câmpurile ['Mesaj', 'Tip']"] * 2)

    def test_prea_multe_mesaje_fara_cmd(self):
        s = self.server(lambda m: [text({"Tip": "x"})] * (tv.NESOLICITATE + 1))
        with tv.Client(s.adresa) as c, self.assertRaisesRegex(tv.LegaturaRupta, "mesaje fără `cmd`"):
            c.cere("Trades", symbol="R3003C")

    def decalat_pe_prima(self, m):
        """Pe prima conexiune, la `Trades`, răspunsul altei cereri (cum a ieșit dimineața); pe a doua, ecoul."""
        if m["cmd"] == "Trades" and self.s.conexiuni == 1:
            return [text({"cmd": "Trades", "prm": {**m["prm"], "symbol": "R3003C"}, "data": None})]
        return ecou(m)

    def test_raspunsul_decalat_redeschide_si_reia(self):
        self.s = self.server(self.decalat_pe_prima)
        with tv.Client(self.s.adresa) as c:
            c.login("cod", "secret")
            self.assertEqual(c.cere("Trades", symbol="R3004A")["prm"]["symbol"], "R3004A")
            self.assertEqual(self.s.conexiuni, 2)
            self.assertEqual([m["cmd"] for m in self.s.primite], ["login", "Trades", "login", "Trades"])
            self.assertEqual(len(c.redeschideri), 1)
            self.assertIn("symbol=R3004A", c.redeschideri[0])
            self.assertNotIn("secret", " ".join(c.redeschideri))

    def test_raspunsul_decalat_fara_login_nu_redeschide(self):
        self.s = self.server(self.decalat_pe_prima)
        with tv.Client(self.s.adresa) as c, self.assertRaisesRegex(tv.LegaturaRupta, "R3004A"):
            c.cere("Trades", symbol="R3004A")
        self.assertEqual(self.s.conexiuni, 1)

    def test_legatura_inchisa_redeschide_si_reia(self):
        """5.11.2026, 13:00: serverul a închis legătura fără cadru de închidere; cererile următoare au plecat pe ea."""
        def raspunde(m):
            if m["cmd"] == "Trades" and s.conexiuni == 1 and len(s.primite) == 3:
                return INCHIDE
            return ecou(m)
        s = self.server(raspunde)
        with tv.Client(s.adresa) as c:
            c.login("cod", "secret")
            self.assertEqual(c.cere("Trades", symbol="R2907A")["prm"]["symbol"], "R2907A")
            self.assertEqual(c.cere("Trades", symbol="R2908C")["prm"]["symbol"], "R2908C")
            self.assertEqual(c.cere("Trades", symbol="R2909A")["prm"]["symbol"], "R2909A")
            self.assertEqual(s.conexiuni, 2)
            self.assertEqual(len(c.redeschideri), 1)

    def test_subprotocolul_refuzat(self):
        s = self.server(protocol="altul")
        with self.assertRaisesRegex(tv.EroareAPI, "subprotocolul"):
            tv.Client(s.adresa).__enter__()

    def test_accept_gresit(self):
        s = self.server(accept_gresit=True)
        with self.assertRaisesRegex(tv.EroareAPI, "Accept"):
            tv.Client(s.adresa).__enter__()

    def test_ping_primeste_pong(self):
        s = self.server(lambda m: [tv.cadru(0x9, b"viu")] + ecou(m))
        with tv.Client(s.adresa) as c:
            c.cere("Symbol", symbol="R3202A")
        s.inchide()                      # firul serverului citește pong-ul și închiderea
        self.assertEqual(s.pong, [b"viu"])

    def test_mesaj_in_bucati(self):
        def bucati(m):
            b = json.dumps({"cmd": m["cmd"], "prm": m["prm"], "data": {"Symbol": ["R3202A"]}}).encode()
            return [bytes([0x01, 5]) + b[:5], bytes([0x00, 5]) + b[5:10], bytes([0x80, len(b) - 10]) + b[10:]]
        s = self.server(bucati)
        with tv.Client(s.adresa) as c:
            self.assertEqual(c.cere("Symbol")["data"], {"Symbol": ["R3202A"]})

    def test_lungimile_de_16_si_64_de_biti(self):
        for n in (300, 70_000):
            s = self.server(lambda m, n=n: [text({"cmd": m["cmd"], "prm": {}, "data": {"x": ["a" * n]}})])
            with tv.Client(s.adresa) as c:
                self.assertEqual(len(c.cere("Q", y="b" * n)["data"]["x"][0]), n)
            self.assertEqual(len(s.primite[0]["prm"]["y"]), n)

    def test_inchiderea_de_server(self):
        s = self.server(lambda m: [tv.cadru(0x8, struct.pack(">H", 1008) + b"maxim 2 conexiuni per user !")])
        with tv.Client(s.adresa) as c, self.assertRaisesRegex(tv.EroareAPI, "1008: maxim 2 conexiuni"):
            c.cere("Portfolio")

    def test_daily_values_pe_randuri_si_zilele_ca_in_documentatie(self):
        tabel = {"Symbol": ["R3202A", "R3202A"], "Date": ["2026-10-30", "2026-11-02"], "Close": [98.2, 98.0]}
        s = self.server(lambda m: [text({"cmd": m["cmd"], "prm": m["prm"], "data": tabel})])
        with tv.Client(s.adresa) as c:
            rr = c.daily_values("R3202A", date(2026, 10, 30), date(2026, 11, 2))
        self.assertEqual(s.primite[0]["prm"], {"symbol": "R3202A", "dstart": "30oct26", "dend": "2nov26"})
        self.assertEqual(rr[1], {"Symbol": "R3202A", "Date": "2026-11-02", "Close": 98.0})


class Limita(unittest.TestCase):
    def test_a_patra_cerere_asteapta_fereastra(self):
        acum, somn = [100.0], []

        def dormi(s):
            somn.append(round(s, 6))
            acum[0] += s
        c = tv.Client("ws://nefolosit", limita=3, fereastra=10, ceas=lambda: acum[0], dormi=dormi)
        for pas in (0, 1, 1):
            acum[0] += pas
            c._asteapta_randul()
        self.assertEqual(somn, [])
        c._asteapta_randul()             # la 102: prima a plecat la 100, deci 8 s
        self.assertEqual(somn, [8.0])
        acum[0] += 0.5
        c._asteapta_randul()             # la 110,5: a doua, la 101, iese la 111
        self.assertEqual(somn, [8.0, 0.5])


class Randuri(unittest.TestCase):
    def test_formele(self):
        self.assertEqual(tv.randuri({"A": [1, 2], "B": ["x", "y"]}), [{"A": 1, "B": "x"}, {"A": 2, "B": "y"}])
        self.assertEqual(tv.randuri([{"A": [1]}, {"A": [2]}]), [{"A": 1}, {"A": 2}])
        self.assertEqual(tv.randuri({"raspuns": "Ok"}), [{"raspuns": "Ok"}])
        self.assertEqual(tv.randuri(None), [])
        with self.assertRaisesRegex(tv.EroareAPI, "lungimi"):
            tv.randuri({"A": [1, 2], "B": [1]})

    def test_zi_api(self):
        self.assertEqual(tv.zi_api(date(2020, 11, 1)), "1nov20")


@unittest.skipUnless(os.name == "nt", "Windows Credential Manager")
class Parola(unittest.TestCase):
    TINTA = f"tmp-MyMoneyLab-test-{os.getpid()}"

    def test_citeste_si_lipseste(self):
        import ctypes
        a = ctypes.WinDLL("advapi32", use_last_error=True)
        a.CredWriteW.argtypes = [ctypes.POINTER(tv._CREDENTIALW), ctypes.c_uint32]
        a.CredDeleteW.argtypes = [ctypes.c_wchar_p, ctypes.c_uint32, ctypes.c_uint32]
        blob = "parolă-de-probă".encode("utf-16-le")
        buf = (ctypes.c_ubyte * len(blob)).from_buffer_copy(blob)
        c = tv._CREDENTIALW(Type=1, TargetName=self.TINTA, CredentialBlobSize=len(blob),
                            CredentialBlob=ctypes.cast(buf, ctypes.POINTER(ctypes.c_ubyte)), Persist=1,
                            UserName="utilizator-de-proba")
        self.assertTrue(a.CredWriteW(ctypes.byref(c), 0), ctypes.get_last_error())
        try:
            self.assertEqual(tv.citeste_parola(self.TINTA), ("utilizator-de-proba", "parolă-de-probă"))
        finally:
            a.CredDeleteW(self.TINTA, 1, 0)
        with self.assertRaisesRegex(tv.EroareAPI, "cmdkey /generic:"):
            tv.citeste_parola(self.TINTA)


class Comanda(unittest.TestCase):
    def test_verifica_nu_afiseaza_parola(self):
        s = ServerFals(ecou)
        self.addCleanup(s.inchide)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            cod = tv.main(["verifica", "--demo"], client=lambda: tv.Client(s.adresa), parola=lambda: ("cod", "secret"))
        self.assertEqual(cod, 0, err.getvalue())
        self.assertEqual(out.getvalue().strip(), "login: OK (demo)")
        self.assertNotIn("secret", out.getvalue() + err.getvalue())

    def test_forma_numai_numaratori_si_campuri(self):
        """`Orders` refuzat cu simbolul gol, apoi cerut pe fiecare simbol; pe ecran nicio cifră și niciun simbol."""
        def raspunde(m):
            cmd, prm = m["cmd"], m["prm"]
            if cmd == "Portfolio":
                d = {"Account": ["X", "X", "X"], "Symbol": ["R3202A", "R2709A", "RON"],
                     "Quantity": [12, 10, 4321.5], "AvgPrice": [103.2431, 99.955, 1], "PType": ["B", "B", "C"]}
            elif cmd == "Orders" and prm["symbol"] is None:
                return [text({"cmd": cmd, "prm": prm, "err": "simbolul e obligatoriu"})]
            elif cmd == "Orders":
                d = {"OrderId": [7], "Symbol": [prm["symbol"]], "Status": ["Activ"], "NetPrice": [100.46]}
            elif cmd == "Activity":
                d = [{"Date": ["2026-10-30T10:00:00Z"], "OpType": ["Buy"], "Price": [100.1003], "Comission": [1.0]}]
            else:
                return ecou(m)
            return [text({"cmd": cmd, "prm": prm, "data": d})]
        s = ServerFals(raspunde)
        self.addCleanup(s.inchide)
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            cod = tv.main(["forma"], client=lambda: tv.Client(s.adresa), parola=lambda: ("cod", "secret"),
                          azi=date(2026, 11, 4))
        self.assertEqual(cod, 0, err.getvalue())
        o = out.getvalue()
        self.assertIn("Portfolio: 3 rânduri; câmpuri: Account, Symbol, Quantity, AvgPrice, PType; PType: B 2, C 1; "
                      "simboluri distincte: 3", o)
        self.assertIn("Orders (simbolul gol): eroare: Orders: simbolul e obligatoriu", o)
        self.assertIn("Orders (pe 3 simboluri, 0 cu eroare): 3 rânduri; câmpuri: OrderId, Symbol, Status, NetPrice; "
                      "Status: Activ 3", o)
        self.assertIn("Activity (2025-01-01 – 2026-11-04): 1 rânduri; câmpuri: Date, OpType, Price, Comission; "
                      "OpType: Buy 1", o)
        for nu in ("R3202A", "R2709A", "103", "99.9", "4321", "100.46", "100.1", "secret"):
            self.assertNotIn(nu, o + err.getvalue())
        self.assertEqual([m["prm"].get("dstart") for m in s.primite if m["cmd"] == "Activity"], ["1jan25"])

    def test_fara_credential(self):
        def lipsa():
            raise tv.EroareAPI("credențialul lipsește")
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(tv.main(["verifica"], parola=lipsa), 1)
        self.assertIn("credențialul lipsește", err.getvalue())


if __name__ == "__main__":
    unittest.main()
