"""Confirmările brokerului din e-mail, pe texte sintetice și pe un server IMAP fals, local (127.0.0.1, fără TLS):
citirea confirmării (cu și fără YTM, vânzare, mai multe execuții, totalul greșit), textul mesajului (text, HTML,
ziua la București), netul din tranzacția BVB (seara, la cerere, lipsă, valoare greșită), fișierul, legătura numai
citire și ieșirea fără sume. Nu acoperă: TLS-ul și Gmail-ul real, forma reală a mesajelor brokerului (exemplul e
textul alertei, copiat de autor) și credențialul (citirea lui e probată în `test_broker.py`)."""
import io
import json
import re
import socket
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from dataclasses import replace
from datetime import date, time
from decimal import Decimal
from email.message import EmailMessage
from imaplib import IMAP4
from pathlib import Path

from mymoneylab import confirmari as cf
from mymoneylab import broker
from mymoneylab.descarca_bvb import ANTET_TRANZACTII, LA_CERERE

EXEMPLU = ("S-au executat urmatoarele tranzactii (-1,065.90 RON): cumparat 10 R3112A la 106.59 , YTM 7.47% , "
           "ora 13:08:50, #31825471")
ZI = date(2026, 11, 4)


def mesaj(corp: str, data: str = "Wed, 04 Nov 2026 13:09:02 +0200", html: bool = False) -> bytes:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"], m["Date"] = "alerte@exemplu.ro", "autor@exemplu.ro", "Alerta", data
    m.set_content(corp, subtype="html" if html else "plain", cte="quoted-printable")
    return m.as_bytes()


class Citire(unittest.TestCase):
    def test_exemplul(self):
        (c,) = cf.citeste(EXEMPLU, ZI)
        self.assertEqual((c.numar, c.zi, c.ora, c.sens, c.simbol, c.cantitate, c.pret_brut, c.ytm),
                         ("31825471", ZI, time(13, 8, 50), "cumparare", "R3112A", 10, Decimal("106.59"),
                          Decimal("7.47")))
        self.assertEqual(c.valoare, Decimal("1065.90"))
        self.assertIsNone(c.pret_net)

    def test_vanzare_fara_ytm_si_mai_multe_executii(self):
        text = ("S-au executat urmatoarele tranzactii (2,091.00 RON): vandut 100 TLV la 20.91 , ora 10:00:00, #1 "
                "S-au executat urmatoarele tranzactii (-200.00 RON): cumparat 1 R2709A la 100 , YTM 6.1% , "
                "ora 11:00:00, #2 cumparat 1 R2709A la 100.00 , YTM 6.1% , ora 11:00:01, #3")
        cc = cf.citeste(text, ZI)
        self.assertEqual([(c.numar, c.sens, c.ytm) for c in cc],
                         [("1", "vanzare", None), ("2", "cumparare", Decimal("6.1")), ("3", "cumparare", Decimal("6.1"))])

    def test_cantitatea_cu_mii_si_profitul_la_vanzare(self):
        """B34: formele din 9 și 10.11.2026, pe cifre sintetice: cantitatea cu separatorul miilor, iar la vânzare
        „profit N” (întreg, cu zecimale sau negativ) înaintea YTM-ului."""
        text = ("S-au executat urmatoarele tranzactii (-1,500.00 RON): cumparat 1,000 XY la 1.5000 , ora 10:00:00, "
                "#11111111 S-au executat urmatoarele tranzactii (703.01 RON): vandut 7 R3003A la 100.43 , profit 3 , "
                "YTM 6.12% , ora 11:00:00, #22222222 S-au executat urmatoarele tranzactii (100.00 RON): vandut 1 "
                "R2709A la 100.00 , profit -1,234.56 , YTM 6.1% , ora 12:00:00, #33333333")
        cc = cf.citeste(text, ZI)
        self.assertEqual([(c.numar, c.sens, c.simbol, c.cantitate, c.pret_brut, c.ytm) for c in cc],
                         [("11111111", "cumparare", "XY", 1000, Decimal("1.5000"), None),
                          ("22222222", "vanzare", "R3003A", 7, Decimal("100.43"), Decimal("6.12")),
                          ("33333333", "vanzare", "R2709A", 1, Decimal("100.00"), Decimal("6.1"))])

    def test_totalul_gresit_opreste_fara_sume(self):
        with self.assertRaises(cf.EroareConfirmare) as e:
            cf.citeste(EXEMPLU.replace("-1,065.90", "-1,065.91"), ZI)
        self.assertNotRegex(str(e.exception), r"1065|1,065|R3112A")

    def test_cap_fara_executie_opreste(self):
        with self.assertRaises(cf.EroareConfirmare):
            cf.citeste("S-au executat urmatoarele tranzactii (-1.00 RON): ceva nou", ZI)

    def test_alt_mesaj_nu_e_confirmare(self):
        self.assertEqual(cf.citeste("Extrasul lunar e disponibil.", ZI), ())


class Mesaj(unittest.TestCase):
    def test_text(self):
        self.assertEqual(cf.text_mesaj(mesaj("Buna ziua,\n" + EXEMPLU + "\n")), (ZI, "Buna ziua, " + EXEMPLU))

    def test_html(self):
        corp = "<html><style>p{x:1}</style><p>S-au executat urmatoarele tranzactii (-1,065.90&nbsp;RON):</p>" \
               "<b>cumparat 10 R3112A</b> la 106.59 , YTM 7.47% , ora 13:08:50, #31825471</html>"
        zi, text = cf.text_mesaj(mesaj(corp, html=True))
        self.assertEqual(len(cf.citeste(text, zi)), 1)

    def test_ziua_la_bucuresti(self):
        self.assertEqual(cf.text_mesaj(mesaj("x", "Wed, 04 Nov 2026 22:30:00 +0000"))[0], date(2026, 11, 5))


def scrie_executii(dosar: Path, rel: str, randuri, zi=ZI, ora_descarcarii=None):
    d = dosar / "descarcari" / zi.isoformat() / rel
    (d / "tranzactii").mkdir(parents=True, exist_ok=True)
    (d / "tranzactii" / "R3112A.csv").write_bytes(b"\r\n".join([ANTET_TRANZACTII, *(r.encode() for r in randuri)]))
    if ora_descarcarii:
        (d / "sursa.json").write_text(json.dumps({"descarcat": f"{zi.isoformat()}T{ora_descarcarii}"}),
                                      encoding="utf-8")


BVB = "R3112A;REGT;99,9350;10;1065,9000;04.11.2026 13:08:50"


class Net(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.dosar = Path(self.t.name)
        (self.c,) = cf.citeste(EXEMPLU, ZI)

    def tearDown(self):
        self.t.cleanup()

    def test_seara(self):
        scrie_executii(self.dosar, "", ["R3112A;REGT;99,9000;10;1065,6000;04.11.2026 13:08:49", BVB])
        c = cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar))
        self.assertEqual((c.pret_net, c.sursa_net), (Decimal("99.9350"), "seara"))

    def test_la_cerere_fara_seara(self):
        scrie_executii(self.dosar, f"{LA_CERERE}/134640", [BVB], ora_descarcarii="13:46:40")
        c = cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar))
        self.assertEqual((c.pret_net, c.sursa_net), (Decimal("99.9350"), "la 13:46:40"))

    def test_zi_nedescarcata_lasa_netul_gol(self):
        self.assertEqual(cf.executiile_zilei("R3112A", ZI, self.dosar), ((), None))
        self.assertIsNone(cf.potriveste(self.c, (), None).pret_net)

    def test_alta_cantitate_sau_ora_nu_se_potriveste(self):
        scrie_executii(self.dosar, "", ["R3112A;REGT;99,9350;5;532,9500;04.11.2026 13:08:50",
                                        "R3112A;REGT;99,9350;10;1065,9000;04.11.2026 13:08:51"])
        self.assertIsNone(cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar)).pret_net)

    def test_aceeasi_ora_si_cantitate_le_deosebeste_valoarea(self):
        # două execuții la 13:08:50 cu câte 10 titluri: a confirmării e cea cu valoarea 10 × 106,59
        scrie_executii(self.dosar, "", ["R3112A;REGT;99,9000;10;1065,6000;04.11.2026 13:08:50", BVB])
        c = cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar))
        self.assertEqual(c.pret_net, Decimal("99.9350"))

    def test_aceeasi_ora_si_cantitate_fara_valoarea_opreste(self):
        scrie_executii(self.dosar, "", ["R3112A;REGT;99,9000;10;1065,6000;04.11.2026 13:08:50",
                                        BVB.replace("99,9350", "99,9400").replace("1065,9000", "1065,9500")])
        with self.assertRaises(cf.EroareConfirmare):
            cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar))

    def test_etf_din_titlurile_din_portofoliu(self):
        # o acțiune sau un ETF, fără YTM: tranzacția e în arborele titlurilor, pe REGS; brutul e chiar prețul
        (c,) = cf.citeste("S-au executat urmatoarele tranzactii (-1,770.60 RON): cumparat 30 ETFX la 59.02 , "
                          "ora 12:00:00, #99", ZI)
        d = self.dosar / "titluri" / "descarcari" / ZI.isoformat()
        (d / "tranzactii").mkdir(parents=True)
        # comasată de API cu alte execuții (50, nu 30) și cu o secundă mai devreme decât confirmarea
        (d / "tranzactii" / "ETFX.csv").write_bytes(b"\r\n".join([
            ANTET_TRANZACTII, b"ETFX;REGS;59,0200;50;2951,0000;04.11.2026 11:59:59"]))
        (d / "sursa.json").write_text(json.dumps({"fara_dobanda": ["ETFX"]}), encoding="utf-8")
        ex = cf.executiile_zilei("ETFX", ZI, self.dosar / "istoric", self.dosar / "titluri")
        self.assertEqual(ex[1], cf.FARA_DOBANDA)
        self.assertEqual(cf.potriveste(c, *ex).pret_net, Decimal("59.02"))
        # alt preț, sau la două secunde: netul rămâne gol
        self.assertIsNone(cf.potriveste(replace(c, pret_brut=Decimal("59.03")), *ex).pret_net)
        self.assertIsNone(cf.potriveste(replace(c, ora=time(12, 0, 1)), *ex).pret_net)

    def test_valoarea_alta_opreste(self):
        scrie_executii(self.dosar, "", [BVB.replace("1065,9000", "1065,8000")])
        with self.assertRaises(cf.EroareConfirmare):
            cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar))

    def test_fisierul_dus_intors(self):
        scrie_executii(self.dosar, "", [BVB])
        c = cf.potriveste(self.c, *cf.executiile_zilei("R3112A", ZI, self.dosar))
        f = self.dosar / "personal" / "confirmari.json"
        cf.salveaza({c.numar: c, "9": replace(self.c, numar="9", ytm=None)}, f)
        self.assertEqual(cf.incarca(f)["31825471"], c)
        self.assertIsNone(cf.incarca(f)["9"].pret_net)
        self.assertEqual([p.name for p in f.parent.iterdir()], ["confirmari.json"])


# --- Server IMAP fals ---

_ATOM = re.compile(r'"(?:[^"\\]|\\.)*"|\(.*\)|\S+')


class ServerImap:
    """Conexiuni una după alta; ține comenzile primite. Eticheta `ETICHETA` are mesajele date, cu UID 1, 2, …"""

    def __init__(self, mesaje, parola="abcdefghijklmnop", eticheta=cf.ETICHETA):   # clientul o dă cu spații
        self.mesaje, self.parola, self.eticheta = mesaje, parola, eticheta
        self.comenzi = []
        self.s = socket.create_server(("127.0.0.1", 0))
        self.port = self.s.getsockname()[1]
        threading.Thread(target=self._serveste, daemon=True).start()

    def conectare(self):
        return IMAP4("127.0.0.1", self.port, timeout=5)

    def _serveste(self):
        while True:
            try:
                c, _ = self.s.accept()
            except OSError:
                return
            with c, c.makefile("rb") as f:
                c.sendall(b"* OK fals\r\n")
                for linie in f:
                    tag, _, rest = linie.decode().rstrip("\r\n").partition(" ")
                    arg = _ATOM.findall(rest)
                    self.comenzi.append("LOGIN" if arg[0].upper() == "LOGIN" else " ".join(arg))
                    c.sendall(self._raspunde(tag, arg))
                    if arg[0] == "LOGOUT":
                        break

    def _raspunde(self, tag, arg) -> bytes:
        cmd = arg[0].upper()
        ok = f"{tag} OK gata\r\n".encode()
        if cmd == "CAPABILITY":
            return b"* CAPABILITY IMAP4rev1\r\n" + ok
        if cmd == "LOGIN":
            return ok if arg[2].strip('"') == self.parola else f"{tag} NO parola\r\n".encode()
        if cmd == "EXAMINE":
            if arg[1].strip('"') != self.eticheta:
                return f"{tag} NO nu exista\r\n".encode()
            return f"* {len(self.mesaje)} EXISTS\r\n{tag} OK [READ-ONLY] gata\r\n".encode()
        if cmd == "UID" and arg[1].upper() == "SEARCH":
            return f"* SEARCH {' '.join(str(i + 1) for i in range(len(self.mesaje)))}\r\n".encode() + ok
        if cmd == "UID" and arg[1].upper() == "FETCH":
            m = self.mesaje[int(arg[2]) - 1]
            return f"* {arg[2]} FETCH (UID {arg[2]} BODY[] {{{len(m)}}}\r\n".encode() + m + b")\r\n" + ok
        if cmd == "LOGOUT":
            return b"* BYE\r\n" + ok
        return f"{tag} BAD necunoscuta\r\n".encode()

    def inchide(self):
        self.s.close()


class Imap(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.dosar = Path(self.t.name)
        self.fisier = self.dosar / "personal" / "confirmari.json"
        scrie_executii(self.dosar, "", [BVB])
        self.server = ServerImap([mesaj(EXEMPLU), mesaj("Newsletter"), mesaj(EXEMPLU)])

    def tearDown(self):
        self.server.inchide()
        self.t.cleanup()

    def ruleaza(self, argv, parola="abcd efgh ijkl mnop"):
        iesire, erori = io.StringIO(), io.StringIO()
        with redirect_stdout(iesire), redirect_stderr(erori):
            cod = cf.main(argv, self.server.conectare, lambda: ("autor@exemplu.ro", parola), self.fisier, self.dosar)
        return cod, iesire.getvalue(), erori.getvalue()

    def test_actualizeaza_numai_citire(self):
        cod, iesire, _ = self.ruleaza([])
        self.assertEqual(cod, 0)
        self.assertIn("mesaje citite: 3 (fără forma de confirmare: 1, necitite: 0); confirmări: 1 (noi: 1), "
                      "cu netul din BVB: 1", iesire)
        self.assertNotRegex(iesire, r"R3112A|106|99[.,]9|autor@|abcd")
        (c,) = cf.incarca(self.fisier).values()
        self.assertEqual(c.pret_net, Decimal("99.9350"))
        cerute = {x.split()[0] if not x.startswith("UID") else " ".join(x.split()[:2]) for x in self.server.comenzi}
        self.assertEqual(cerute, {"CAPABILITY", "LOGIN", "EXAMINE", "UID SEARCH", "UID FETCH", "LOGOUT"})

    def test_a_doua_rulare_ia_si_mesajele_vechi_etichetate_intre_timp(self):
        self.ruleaza([])
        vechi = EXEMPLU.replace("#31825471", "#5").replace("13:08:50", "11:00:00")
        self.server.mesaje.insert(0, mesaj(vechi, "Fri, 30 Oct 2026 11:00:05 +0200"))
        self.server.comenzi.clear()
        cod, iesire, _ = self.ruleaza([])
        self.assertIn("UID SEARCH ALL", self.server.comenzi)
        self.assertIn("confirmări: 2 (noi: 1), cu netul din BVB: 1; fără net: ziua nedescărcată 1, "
                      "descărcată înaintea execuției 0, fără execuția potrivită 0", iesire)
        self.assertEqual(cod, 0)

    def test_fara_executia_potrivita_se_numara(self):
        self.server.mesaje.append(mesaj(EXEMPLU.replace("#31825471", "#6").replace("13:08:50", "13:08:51")))
        _, iesire, _ = self.ruleaza([])
        self.assertIn("fără net: ziua nedescărcată 0, descărcată înaintea execuției 0, fără execuția potrivită 1", iesire)

    def test_descarcarea_dinaintea_executiei_se_numara_aparte(self):
        scrie_executii(self.dosar, f"{LA_CERERE}/134640", [BVB], ora_descarcarii="13:46:40")
        (self.dosar / "descarcari" / ZI.isoformat() / "tranzactii" / "R3112A.csv").unlink()
        self.server.mesaje.append(mesaj(EXEMPLU.replace("#31825471", "#6").replace("13:08:50", "15:30:23")))
        _, iesire, _ = self.ruleaza([])
        self.assertIn("cu netul din BVB: 1; fără net: ziua nedescărcată 0, descărcată înaintea execuției 1, "
                      "fără execuția potrivită 0", iesire)

    def test_login_refuzat(self):
        cod, _, erori = self.ruleaza([], parola="gresita")
        self.assertEqual(cod, 1)
        self.assertIn("login refuzat", erori)
        self.assertNotIn("gresita", erori)
        self.assertFalse(self.fisier.exists())

    def test_eticheta_lipsa(self):
        self.server.eticheta = "Alta"
        cod, _, erori = self.ruleaza(["verifica"])
        self.assertEqual(cod, 1)
        self.assertIn("nu se deschide", erori)

    def test_verifica(self):
        cod, iesire, _ = self.ruleaza(["verifica"])
        self.assertEqual(cod, 0)
        self.assertIn("3 mesaje, deschisă numai pentru citire", iesire)
        self.assertFalse(self.fisier.exists())

    def test_mesaj_necitibil_nu_opreste_restul(self):
        self.server.mesaje.append(mesaj(EXEMPLU.replace("-1,065.90", "-9.99").replace("#31825471", "#7")))
        cod, iesire, erori = self.ruleaza([])
        self.assertEqual(cod, 1)
        self.assertIn("necitite: 1", iesire)
        self.assertIn("totalul nu e suma execuțiilor", erori)
        self.assertEqual(list(cf.incarca(self.fisier)), ["31825471"])

    def test_parola_goala_opreste_inainte_de_legatura(self):
        cod, _, erori = self.ruleaza(["verifica"], parola="")
        self.assertEqual(cod, 2)
        self.assertIn("parola goală", erori)
        self.assertEqual(self.server.comenzi, [])

    def test_jurnalul_de_seara_numai_cu_numaratori(self):
        self.server.mesaje.append(mesaj(EXEMPLU.replace("#31825471", "#6").replace("13:08:50", "15:30:23")))
        cred = lambda: ("autor@exemplu.ro", "abcd efgh ijkl mnop")
        self.assertEqual(cf.pentru_jurnal(self.dosar, self.fisier, self.server.conectare, cred),
                         "; confirmări: 2, cu net: 1, fără net: 1")

    def test_jurnalul_de_seara_nu_se_opreste_la_erori(self):
        def lipsa():
            raise broker.EroareAPI("credențialul lipsește\nal doilea rând")
        def cade():
            raise OSError("fără rețea")
        cred = lambda: ("autor@exemplu.ro", "abcd efgh ijkl mnop")
        self.assertEqual(cf.pentru_jurnal(self.dosar, self.fisier, self.server.conectare, lipsa),
                         "; confirmări: eroare: credențialul lipsește")
        self.assertEqual(cf.pentru_jurnal(self.dosar, self.fisier, self.server.conectare, lambda: ("a", " ")),
                         f"; confirmări: credențialul „{cf.TINTA}” are parola goală")
        self.assertIn("legătura nu s-a deschis", cf.pentru_jurnal(self.dosar, self.fisier, cade, cred))

    def test_fara_credential(self):
        def lipsa():
            raise broker.EroareAPI(f"credențialul lipsește; se pune {cf.CUM_SE_PUNE}")
        erori = io.StringIO()
        with redirect_stderr(erori):
            self.assertEqual(cf.main([], self.server.conectare, lipsa, self.fisier, self.dosar), 2)
        self.assertIn(f"cmdkey /generic:{cf.TINTA}", erori.getvalue())

    def test_credentialul_lipsa_spune_cum_se_pune_cel_de_gmail(self):
        with self.assertRaises(broker.EroareAPI) as e:
            broker.citeste_parola("MyMoneyLab-Test-Inexistent", cf.CUM_SE_PUNE)
        self.assertIn(f"cmdkey /generic:{cf.TINTA} /user:ADRESA_GMAIL", str(e.exception))
        self.assertNotIn(broker.TINTA, str(e.exception))


if __name__ == "__main__":
    unittest.main()
