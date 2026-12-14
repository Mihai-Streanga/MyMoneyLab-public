import tempfile
import unittest
from datetime import date
from email.message import EmailMessage
from pathlib import Path

from mymoneylab import macro_scor, pagina
from mymoneylab import stiri_macro as s

CORP = """La Prima Ora
19 Noiembrie 2026
Stirile macro ale zilei: (https://portal.example.com/diverse/LPO.htm?utm_source=x)
* Necesarul brut de finantare scade in 2027 (https://portal.example.com/diverse/LPO.htm?data=2026-11-19&utm=1)
* Deficit bugetar record in SUA pentru luna octombrie (https://portal.example.com/x)
* Economia creste cu 2.1% in T3 (https://portal.example.com/x)
Companiile zilei: (https://portal.example.com/x)
* Sipex (https://portal.example.com/x)  - incheie trimestrul trei pe pierdere
https://app.example.com/p?pagina=fidelis
Unsubscribe (https://portal.example.com/diverse/Unsubscribe.htm?lista=LPO&cid=
abc
)
"""


def mesaj(corp=CORP, zi="Thu, 19 Nov 2026 08:43:00 +0200"):
    m = EmailMessage()
    m["From"], m["Date"], m["Subject"] = "La Prima Ora <research@example.com>", zi, "titlu"
    m.set_content(corp)
    return m


class Titluri(unittest.TestCase):
    def test_macro_si_companii_fara_legaturi(self):
        macro, comp = s.titluri(s.text_mesaj(mesaj()))
        self.assertEqual(macro, ["Necesarul brut de finantare scade in 2027",
                                 "Deficit bugetar record in SUA pentru luna octombrie", "Economia creste cu 2.1% in T3"])
        self.assertEqual(comp, ["Sipex – incheie trimestrul trei pe pierdere"])

    def test_nota_fara_lista_macro_nu_intra(self):
        self.assertEqual(s.titluri("16 Noiembrie 2026\nProfit dublat, discount persistent"), ([], []))


class Atinse(unittest.TestCase):
    def test_randul_romanesc_si_tara_straina(self):
        self.assertEqual(s.atinse("Necesarul brut de finantare scade in 2027"), ["deficitul bugetar și guvernul"])
        self.assertEqual(s.atinse("Deficit bugetar record in SUA pentru luna octombrie"), [])
        self.assertEqual(s.atinse("Economia Japoniei se contracta neasteptat"), [])
        self.assertEqual(s.atinse("Economia creste cu 2.1% in T3"),
                         ["PIB-ul, creșterea față de același trimestru al anului trecut"])

    def test_randurile_straine_raman_pe_titluri_straine(self):
        self.assertEqual(s.atinse("Fed lasa dobanzile neschimbate"), ["dobânda Fed (limita de sus)"])
        self.assertEqual(s.atinse("Federatia patronala cere taxe mai mici"), [])

    def test_cheile_sunt_randurile_scorului(self):
        self.assertTrue(set(s.CUVINTE) <= {f.ce for f in macro_scor.FACTORI})
        self.assertTrue(set(s.ROMANESTI) <= set(s.CUVINTE))


class Fisier(unittest.TestCase):
    def test_adauga_o_zi_o_data_si_recente(self):
        with tempfile.TemporaryDirectory(prefix="tmp-") as d:
            f = Path(d) / "s.json"
            self.assertEqual(s.adauga([mesaj(), mesaj(corp="nota fara lista")], f, date(2026, 11, 19)), 1)
            self.assertEqual(s.adauga([mesaj()], f, date(2026, 11, 19)), 0)
            text = f.read_text(encoding="utf-8")
            self.assertNotIn("http", text)
            self.assertNotIn("abc", text)
            rr = s.recente(date(2026, 11, 19), f)
            self.assertEqual(len(rr), 3)
            self.assertEqual(s.recente(date(2026, 11, 26), f), [])
            self.assertEqual(list(s.pe_randuri(date(2026, 11, 19), f)),
                             ["deficitul bugetar și guvernul",
                              "PIB-ul, creșterea față de același trimestru al anului trecut"])


class Imap(unittest.TestCase):
    def test_numai_citire_in_toate_mesajele(self):
        jurnal = []

        class Fals:
            def login(self, u, p): jurnal.append("login")
            def list(self): return "OK", [rb'(\HasNoChildren) "/" "INBOX"',
                                          rb'(\All \HasNoChildren) "/" "[Gmail]/Toate mesajele"']
            def select(self, nume, readonly=False): jurnal.append((nume, readonly)); return "OK", [b"1"]
            def search(self, *a): jurnal.append(a); return "OK", [b"1"]
            def fetch(self, i, ce): jurnal.append(ce); return "OK", [(b"1", bytes(mesaj()))]
            def logout(self): jurnal.append("logout")

        mm = s.mesaje("u", "p a r", conectare=Fals)
        self.assertEqual(len(mm), 1)
        self.assertIn(('"[Gmail]/Toate mesajele"', True), jurnal)
        self.assertIn("(BODY.PEEK[])", jurnal)
        self.assertEqual(jurnal[-1], "logout")


class Pagina(unittest.TestCase):
    def test_sectiunea_stirilor_pe_pagina(self):
        h = pagina.html_stiri_macro(date(2026, 11, 19))
        self.assertIn('id="stiri"', h)
        self.assertNotIn("/actiuni?simbol=", h)


class Lamurire(unittest.TestCase):
    def test_titlul_pib_spune_fata_de_trimestrul_anterior(self):
        l = s.lamurire("2026-11-16", "Economia creste cu 2.1% in T3")
        self.assertIn("față de trimestrul II 2026", l)
        self.assertIn("+0,3%", l)
        self.assertEqual(s.lamurire("2026-11-16", "alt titlu"), "")

    def test_pe_pagina_lamurirea_in_locul_lui_de_verificat(self):
        from unittest import mock
        stiri = {"PIB-ul, creșterea față de același trimestru al anului trecut":
                 [("2026-11-16", "Economia creste cu 2.1% in T3")]}
        from mymoneylab import macro_la_zi as mz
        azi = date(2026, 11, 19)
        ff, cc = mz.factori(azi)
        with mock.patch.object(pagina, "_stiri_pe_randuri", return_value=stiri):
            h = pagina.html_cifre_macro(ff, cc, azi)
        self.assertIn("verificat: 2,1% e creșterea față de trimestrul II 2026", h)
        self.assertNotIn("de verificat</span>", h)


if __name__ == "__main__":
    unittest.main()
