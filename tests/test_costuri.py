"""Zona 1: costuri și break-even.

Exemplele a), b) și c) sunt cele din `SPEC.md`, „Ce se poate verifica”, zona 1, confirmate de
autor. Recalculul independent din Anexa 3A vine când anexa e în depozit (datoria 14); până atunci,
testele pornesc din exemple. Ce nu e exemplu din SPEC e marcat „consistență”: verifică legăturile
dintre cifre, nu o cifră dintr-o sursă.
"""
import dataclasses
import unittest
from decimal import Decimal as D

from mymoneylab import costuri
from mymoneylab.costuri import BAZA_CU_DOBANDA, BAZA_PRET, rotunjeste

PROFILURI = costuri.incarca_profiluri()
ACTIUNI = PROFILURI["actiuni_bvb"]
FIDELIS_NOU = PROFILURI["fidelis_din_2025"]
# sintetic: comisionul Fidelis cu fixul de 0,3 euro, ca la emisiunile de dinainte de 2025 (scoase din aplicație);
# păstrează probele formulei fixului, pe care o folosesc și acțiunile
FIDELIS_VECHI = dataclasses.replace(FIDELIS_NOU, cheie="sintetic_fidelis_cu_fix", nume="sintetic", fix_eur=D("0.3"))
CURS = D("5.34")  # lei/euro, cifra autorului din exemplul a)


class ExempluA(unittest.TestCase):
    """100 de acțiuni la 10 lei, curs 5,34 → cumpărare 1.006,00 lei; break-even 10,1145 lei."""

    def test_cumpararea(self):
        o = costuri.cumparare(ACTIUNI, 100, D("10"), curs=CURS)
        self.assertEqual(o.valoare, D("1000"))
        self.assertEqual(rotunjeste(o.comision, 2), D("3.80"))
        self.assertEqual(rotunjeste(o.asf, 2), D("0.60"))
        self.assertEqual(rotunjeste(o.fix, 2), D("1.60"))
        self.assertEqual(rotunjeste(o.total, 2), D("1006.00"))

    def test_break_even(self):
        be = costuri.break_even(ACTIUNI, 100, D("10"), curs=CURS)
        self.assertEqual(rotunjeste(be, 4), D("10.1145"))


class EtfUri(unittest.TestCase):
    """100 de unități la 50 de lei, curs 5,34, recalculat de mână din Anexa 3A (1.08.2026): ETF pe grilă 0,38% →
    19,00; TVBETETF 0,35% (p. 2) → 17,50; ASF la ETF 0,04% (p. 4) → 2,00, nu 0,06% ca la acțiuni; fix 0,3 × 5,34 →
    1,60."""

    def test_etf_pe_grila(self):
        o = costuri.cumparare(PROFILURI["etf_bvb"], 100, D("50"), curs=CURS)
        self.assertEqual((rotunjeste(o.comision, 2), rotunjeste(o.asf, 2), rotunjeste(o.fix, 2), rotunjeste(o.total, 2)),
                         (D("19.00"), D("2.00"), D("1.60"), D("5022.60")))

    def test_tvbetetf(self):
        o = costuri.cumparare(PROFILURI["tvbetetf"], 100, D("50"), curs=CURS)
        self.assertEqual((rotunjeste(o.comision, 2), rotunjeste(o.asf, 2), rotunjeste(o.total, 2)),
                         (D("17.50"), D("2.00"), D("5021.10")))

    def test_vanzarea_fara_asf(self):
        o = costuri.vanzare(PROFILURI["tvbetetf"], 100, D("50"), curs=CURS)
        self.assertEqual((rotunjeste(o.comision, 2), o.asf), (D("17.50"), 0))


class ExempluB(unittest.TestCase):
    """Fidelis din 2025: 48 de titluri la 100,50, dobândă 3,00 la cumpărare și 4,00 la vânzare."""

    def be(self, baza):
        return costuri.break_even(FIDELIS_NOU, 48, D("100.50"), dobanda_cumparare=D("3.00"),
                                  dobanda_vanzare=D("4.00"), baza=baza)

    def test_comision_pe_valoarea_cu_dobanda(self):
        self.assertEqual(rotunjeste(self.be(BAZA_CU_DOBANDA), 2), D("100.71"))

    def test_comision_doar_pe_pret(self):
        self.assertEqual(rotunjeste(self.be(BAZA_PRET), 2), D("100.70"))

    def test_formula_din_spec(self):
        # SPEC: break-even = prețul de cumpărare × (1 + c) / (1 − c), cu c = 0,1%.
        c = D("0.001")
        self.assertEqual(self.be(BAZA_PRET), D("100.50") * (1 + c) / (1 - c))


class ExempluC(unittest.TestCase):
    """Fidelis emis înainte de 2025, ca la b), plus 0,3 euro pe ordin → ≈100,77."""

    def be(self, baza):
        return costuri.break_even(FIDELIS_VECHI, 48, D("100.50"), dobanda_cumparare=D("3.00"),
                                  dobanda_vanzare=D("4.00"), baza=baza, curs=CURS)

    def test_comision_doar_pe_pret(self):
        self.assertEqual(rotunjeste(self.be(BAZA_PRET), 2), D("100.77"))

    def test_comision_pe_valoarea_cu_dobanda(self):
        # SPEC dă „≈100,77” fără să aleagă baza; pe valoarea cu dobândă iese 100,775.
        self.assertLessEqual(abs(self.be(BAZA_CU_DOBANDA) - D("100.77")), D("0.01"))


class ParametriiDeschisi(unittest.TestCase):
    """Baza comisionului și cursul rămân ale apelantului (datoriile 3 și 4): nu se aleg în cod."""

    def test_baza_ceruta_cand_exista_dobanda(self):
        with self.assertRaises(ValueError):
            costuri.break_even(FIDELIS_NOU, 48, D("100.50"), dobanda_cumparare=D("3"),
                               dobanda_vanzare=D("4"))

    def test_baza_nu_conteaza_fara_dobanda(self):
        self.assertEqual(costuri.break_even(FIDELIS_NOU, 48, D("100.50")),
                         costuri.break_even(FIDELIS_NOU, 48, D("100.50"), baza=BAZA_PRET))

    def test_baza_necunoscuta(self):
        with self.assertRaises(ValueError):
            costuri.cumparare(FIDELIS_NOU, 48, D("100.50"), dobanda=D("3"), baza="curat")

    def test_curs_cerut_cand_exista_fix(self):
        with self.assertRaises(ValueError):
            costuri.cumparare(FIDELIS_VECHI, 48, D("100.50"))
        with self.assertRaises(ValueError):
            costuri.cumparare(ACTIUNI, 100, D("10"))

    def test_curs_nu_trebuie_fara_fix(self):
        costuri.cumparare(FIDELIS_NOU, 48, D("100.50"))

    def test_bani_doar_decimal(self):
        with self.assertRaises(TypeError):
            costuri.cumparare(FIDELIS_NOU, 48, 100.50)


class Profit(unittest.TestCase):
    """Consistență: profitul net și separarea rezultatului din preț de dobândă."""

    def test_la_break_even_rezultatul_din_pret_e_zero(self):
        for baza in (BAZA_PRET, BAZA_CU_DOBANDA):
            args = dict(dobanda_cumparare=D("3"), dobanda_vanzare=D("4"), baza=baza, curs=CURS)
            be = costuri.break_even(FIDELIS_VECHI, 48, D("100.50"), **args)
            r = costuri.profit(FIDELIS_VECHI, 48, D("100.50"), be, **args)
            self.assertEqual(rotunjeste(r.din_pret, 10), 0)
            self.assertEqual(r.dobanda, D("48"))  # 48 × (4,00 − 3,00)
            self.assertEqual(r.net, r.din_pret + r.dobanda)

    def test_net_e_banii_primiti_minus_banii_platiti(self):
        r = costuri.profit(FIDELIS_NOU, 48, D("100.50"), D("101.20"), dobanda_cumparare=D("3"),
                           dobanda_vanzare=D("4"), baza=BAZA_PRET)
        self.assertEqual(r.net, r.vanzare.total - r.cumparare.total)
        # de mână: 48 × 101,20 × 0,999 + 48 × 4 − (48 × 100,50 × 1,001 + 48 × 3)
        self.assertEqual(r.net, D("4852.7424") + 192 - D("4828.824") - 144)

    def test_actiuni_aceeasi_zi(self):
        o = costuri.cumparare(ACTIUNI, 100, D("10"), curs=CURS, aceeasi_zi=True)
        self.assertEqual(o.comision, D("3.50"))
        v = costuri.vanzare(ACTIUNI, 100, D("10"), curs=CURS, aceeasi_zi=True)
        self.assertEqual(v.comision, D("3.50"))
        self.assertEqual(v.asf, 0)  # ASF numai la cumpărare


class Profilurile(unittest.TestCase):
    """Profilurile sunt date, cu sursa lor; cifrele, transcrise de mână din Anexa 3A
    (`docs/broker-Anexa3A-3B.pdf`): 0,38% și 0,35% intra-day, categoria Standard (p. 1);
    0,3 euro pe ordin, în afară de Fidelis emis din 2025 (p. 1); 0,1% la titlurile de stat (p. 3);
    ASF 0,06% la acțiuni, 0% la titlurile de stat; intra-day nu se aplică titlurilor de stat (p. 4)."""

    def test_cifrele(self):
        self.assertEqual((ACTIUNI.comision, ACTIUNI.comision_aceeasi_zi, ACTIUNI.fix_eur,
                          ACTIUNI.asf_cumparare), (D("0.0038"), D("0.0035"), D("0.3"), D("0.0006")))
        self.assertEqual((FIDELIS_NOU.comision, FIDELIS_NOU.fix_eur, FIDELIS_NOU.asf_cumparare),
                         (D("0.001"), 0, 0))
        self.assertEqual((FIDELIS_VECHI.comision, FIDELIS_VECHI.fix_eur), (D("0.001"), D("0.3")))

    def test_sursa(self):
        for p in PROFILURI.values():
            self.assertIn("Anexa 3A", p.sursa)

    def test_euro_separat_si_ca_in_lei(self):
        """Datoria 21: Anexa 3A, citită pe 11.11.2026: 0,1% în lei și euro la titlurile de stat, fără fix, ASF 0%."""
        eur = costuri.incarca_profiluri(moneda="EUR")
        self.assertEqual(list(eur), ["fidelis_eur_din_2025"])
        p = eur["fidelis_eur_din_2025"]
        self.assertEqual((p.comision, p.comision_aceeasi_zi, p.fix_eur, p.asf_cumparare), (D("0.001"), None, 0, 0))
        self.assertIn("citită pe 11.11.2026", p.sursa)
        self.assertNotIn("fidelis_eur_din_2025", costuri.incarca_profiluri())
        with self.assertRaises(ValueError):
            costuri.incarca_profiluri(moneda="USD")

    def test_profil_incomplet_opreste_incarcarea(self):
        import json, tempfile, os
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as f:
            json.dump({"sursa": "Anexa 3A", "profiluri": {"x": {"nume": "x", "comision": "0.001"}}}, f)
        try:
            with self.assertRaises(ValueError):
                costuri.incarca_profiluri(f.name)
        finally:
            os.unlink(f.name)


class OrdinulDeProba(unittest.TestCase):
    """Ordinul real: R3202A, Fidelis emis în 2026, 2 titluri la 98,00 net, dobânda 5,14 pe titlu.
    Brokerul: notificarea 206,28 lei; raportul „Comisioane” 0,21 lei; raportul „Tranzactii” −206,49."""

    def test_comisionul_e_pe_valoarea_cu_dobanda(self):
        o = costuri.cumparare(FIDELIS_NOU, 2, D("98.00"), dobanda=D("5.14"), baza=BAZA_CU_DOBANDA)
        self.assertEqual(o.valoare + o.dobanda, D("206.28"))
        self.assertEqual(rotunjeste(o.comision, 2), D("0.21"))
        self.assertEqual(rotunjeste(o.total, 2), D("206.49"))

    def test_doar_pe_pret_nu_se_potriveste(self):
        o = costuri.cumparare(FIDELIS_NOU, 2, D("98.00"), dobanda=D("5.14"), baza=BAZA_PRET)
        self.assertEqual(rotunjeste(o.comision, 2), D("0.20"))


if __name__ == "__main__":
    unittest.main()
