"""Manualul coloanelor (cererea autorului, 3 nov. 2026): ce înseamnă fiecare titlu din tabelul pe „toate”, din
portofoliu și din paginile acțiunilor, în cuvinte pentru cine nu e din domeniu, la ce folosește, cum se calculează și un exemplu.

Rescris pe 9.11.2026 (cererea autorului, datoria 23 b): întâi ce înseamnă, în cuvinte obișnuite, iar termenul
tehnic în paranteză, după explicație, ca în `docs/Strategii-actiuni.md` de pe ramura `v2`.

Formula nu se scrie aici a doua oară: e rândul din legenda modulului care calculează (`raport.LEGENDA`,
`portofoliu.LEGENDA`), căutat după început, ca manualul să nu poată spune altceva decât codul. Exemplul îl pune pagina:
secțiunea din raportul unei emisiuni (`raport.text`) și rândul ei din tabel, pe datele de acum. Aici sunt numai
textele și legătura coloană → termen.
"""
import re
from dataclasses import dataclass

from mymoneylab import fisa_actiune, jurnal_forecast, lichiditate, portofoliu, prima_pagina, raport


@dataclass(frozen=True)
class Termen:
    cheie: str
    titlu: str             # cum apare în tabel
    nume: str              # cum se citește
    pe_scurt: str
    la_ce: str
    formula: tuple = ()    # (modulul, începutul rândului din legenda lui)
    sectiune: int | None = None   # secțiunea din raportul emisiunii care arată calculul
    atentie: str = ""
    tabel: str = "toate"   # „toate”, „portofoliu”, „fisa”, „acasa” sau „forecast” (F5, F6): unde e coloana
    pe_larg: tuple = ()     # paragrafele explicației lungi (cererea autorului, 15.11.2026: la indicatori, „pe lung”)


TERMENI = {t.cheie: t for t in (
    Termen("simbol", "simbol", "Simbolul titlului",
           "Numele scurt sub care se găsește titlul la bursă (simbolul). „R” înseamnă titlu de stat Fidelis în lei; "
           "următoarele două cifre sunt anul în care statul îți dă banii înapoi (R32… = 2032), apoi luna (…02 = "
           "februarie); litera de la sfârșit deosebește titlurile care se termină în aceeași lună. R3202A: banii "
           "înapoi în februarie 2032.",
           "După el cauți titlul în platforma brokerului. În tabel, un clic pe simbol deschide pagina titlului, cu fiecare "
           "calcul pas cu pas."),
    Termen("emisa", "emisă", "Ziua emiterii",
           "Ziua în care statul a vândut prima dată titlurile, la 100 de lei bucata (emiterea). De atunci curge "
           "dobânda, iar dobânda pe un an (cuponul) se plătește în fiecare an în aceeași zi și lună. R3202A: emis "
           "pe 18.02.2026.",
           "Spune cât de nou e titlul: unul emis de curând s-a tranzacționat puține zile la bursă, deci procentele "
           "din tabele stau pe puține zile.",
           (raport, "Emisă:"),
           atentie="Pagina bursei (BVB) nu dă ziua emiterii: aplicația o socotește din scadență și din prima zi la "
                   "bursă (listarea): aceeași zi și lună ca scadența, cel târziu în ziua listării."),
    Termen("ani", "ani", "Anii titlului",
           "Pe câți ani a împrumutat statul banii: de la emitere până în ziua în care îi dă înapoi (scadența). "
           "R3202A: emis pe 18.02.2026, banii înapoi pe 18.02.2032, deci 6 ani.",
           "Deosebește titlurile după cât de lung era drumul de la început (la cele din 2025 încoace, între 2 și 10 "
           "ani), chiar când se termină la date apropiate. Cât a mai rămas se vede la „scadența” și la „Dm”.",
           (raport, "Emisă:")),
    Termen("scadenta", "scadența", "Scadența",
           "Ziua în care statul îți dă înapoi 100 de lei pe fiecare titlu (valoarea nominală), împreună cu ultima "
           "dobândă pe un an (cuponul). Până atunci, poți vinde titlul oricând la bursă, la prețul zilei.",
           "Spune cât de departe e capătul drumului. Cu cât e mai departe, cu atât prețul se mișcă mai tare când se "
           "schimbă dobânzile din piață (vezi „Dm”).", sectiune=None),
    Termen("pret", "preț", "Prețul",
           "Cât a costat un titlu la ultima tranzacție a zilei (prețul de închidere), în lei, fără dobânda strânsă "
           "până atunci. Statul îți dă 100 de lei pe titlu la scadență: la 98,20 plătești 98,20 pentru ceva ce "
           "primești înapoi cu 100. Sub 100, câștigi și diferența până la 100; peste 100, o pierzi până la scadență.",
           "E punctul de plecare al unui ordin. În platforma brokerului se numește „Pret referinta”.",
           (raport, "Preț:"), 1),
    Termen("ziua", "ziua", "Ziua prețului",
           "Ziua (zi.lună) ultimei tranzacții din care vine prețul. Dacă e mai veche decât ultima zi de bursă, nimeni "
           "n-a mai cumpărat sau vândut titlul de atunci.",
           "Un preț vechi poate să nu mai fie cel de acum: piața s-a putut mișca între timp fără titlul acesta.",
           (raport, "Preț:"), 1),
    Termen("dobanda", "dobânda", "Dobânda acumulată",
           "Dobânda strânsă de la ultima plată anuală (cuponul) până în ziua în care cumpărarea se încheie "
           "de-adevăratelea: banii pleacă din cont și titlurile intră, a doua zi de bursă după ordin (decontarea, "
           "T+2). Cumpărătorul i-o plătește vânzătorului peste preț, iar la următoarea plată anuală o primește înapoi "
           "de la stat, odată cu toată dobânda pe an. Nu e un cost: e dobânda câștigată de vânzător cât a ținut "
           "titlul (dobânda acumulată).",
           "Prețul plus dobânda (prețul brut) e cât iese din cont pe titlu. La ordinul de probă: 98,00 + 5,14 = "
           "103,14.",
           (raport, "Dobânda:"), 2),
    Termen("randament", "y %", "Câștigul pe an până la scadență (randamentul)",
           "Cât câștigi pe an, în procente, dacă cumperi azi la prețul acesta și ții titlul până la scadență: "
           "dobânzile anuale plus diferența până la 100, împărțite pe ani (randamentul până la scadență). Tabelul e "
           "ordonat după el.",
           "E singura cifră care face comparabile titluri cu dobânzi, prețuri și scadențe diferite: o dobândă mare "
           "la un preț mare poate da mai puțin decât una mică la un preț mic.",
           (raport, "y:"), 3,
           "Presupune că ții titlul până la capăt și că dobânzile încasate le pui din nou la același câștig; nu scade "
           "comisioanele (calculatorul le scade)."),
    Termen("durata", "Dm", "Cât de sensibil e prețul (durata modificată)",
           "Cât de tare se mișcă prețul când se schimbă dobânzile din piață (durata modificată). Dm 4 înseamnă: dacă "
           "dobânzile din piață cresc cu 1 punct (de pildă de la 7% la 8%), prețul scade cu aproximativ 4%; dacă "
           "scad cu 1 punct, crește cu cam atât.",
           "Măsoară riscul de preț. Titlurile cu scadența departe au Dm mare: câștigi mai mult dacă dobânzile scad "
           "și pierzi mai mult dacă vinzi după ce au crescut. Ținut până la scadență, titlul îți dă oricum 100.",
           (raport, "Dm:"), 4),
    Termen("volum", "vol.med.", "Câte titluri se schimbă de obicei pe zi (volumul median)",
           "Câte titluri se cumpără și se vând de obicei într-o zi în care titlul se tranzacționează. „De obicei” "
           "(mediana): în jumătate din zile s-au schimbat mai multe, în jumătate mai puține. Se socotește pe zilele "
           "luate în calcul (fereastra, cam ultimele 6 luni).",
           "Arată dacă piața e destul de mare pentru suma ta: la un titlu cu puține schimburi, un ordin mare mută "
           "prețul sau așteaptă zile întregi.",
           (raport, "Vol. med.:"), 5,
           "Spune cât s-a schimbat, nu cât stătea de vânzare într-un moment (în lista de ordine, registrul)."),
    Termen("acopera", "acoperă", "Zilele care îți acoperă suma",
           f"Din zilele de bursă luate în calcul (cam ultimele 6 luni), în câte s-au schimbat cel puțin atâtea titluri "
           f"câte cumperi cu {lichiditate.SUMA_TEXT} de lei. 82% înseamnă că în 82 din 100 de zile ai fi găsit "
           f"destule.",
           "Un procent mic înseamnă că s-ar putea să aștepți ca să cumperi sau să vinzi, ori să plătești mai mult ca "
           "ordinul să se execute.",
           (raport, "Vol. med.:"), 5,
           "Pragul de la care „acoperă” e destul nu e ales încă: îl alegi tu, din cifre."),
    Termen("bid_ask", "b-a %", "Distanța dintre prețul oferit și cel cerut (bid-ask)",
           "La fiecare titlu, bursa ține o listă cu ordinele care așteaptă (registrul de ordine). De o parte, cei care "
           "vor să cumpere: cel mai mare preț oferit (bid). De cealaltă, cei care vor să vândă: cel mai mic preț cerut "
           "(ask). Coloana arată distanța dintre ele, în procente din mijlocul lor. R3202A, seara de 02.11.2026: "
           "oferit 98,00, cerut 98,2099, deci 0,21%.",
           "Cine cumpără acum la prețul cerut și vinde imediat la cel oferit pierde diferența, pe lângă comisioane. "
           "O distanță mică înseamnă o piață strânsă; una mare, că intri și ieși scump.",
           (raport, "B-a %:"), 5,
           "E lista de ordine dintr-un singur moment (seara, după închidere), nu cea din ziua ordinului tău."),
    Termen("registru_cost", "reg. lei", "Cât costă să cumperi pe loc (prin registru)",
           f"Câți lei ai plăti peste prețul de mijloc dacă ai cumpăra pe loc toate titlurile de {lichiditate.SUMA_TEXT} "
           "de lei, luând ofertele de vânzare din listă de la cea mai ieftină în sus. R3202A, 02.11.2026, la suma de "
           "atunci, 5.000 de lei: 48 de titluri, 15 la 98,2099 și 33 la 98,21, deci 5,04 lei peste mijloc.",
           "Pune în bani cât costă graba: un ordin la prețul cerut se execută acum, dar plătește distanța și urcă pe "
           "listă; unul pus mai jos poate aștepta.",
           (raport, "Reg. lei:"), 5,
           "Se văd numai primele 5 prețuri din listă; „parțial” înseamnă că ele n-au toată cantitatea. Ordinele "
           "ascunse nu se văd."),
    Termen("curba", "curba p.", "Abaterea față de curbă, în puncte",
           "Comparația titlului cu toate celelalte în aceeași zi. Din câștigurile pe an ale tuturor (randamentele) se "
           "trage o linie netedă, după scadență (curba de randament). Plus: titlul dă mai mult decât ar da, după "
           "linie, unul cu aceeași scadență, deci e mai ieftin decât vecinii lui. Minus: e mai scump.",
           "Arată titlurile care ies din rând, la o scadență dată.",
           (raport, "Curba:"), 6,
           "O abatere poate fi o ocazie sau o capcană: un titlu greu de vândut poate sta ieftin pe bună dreptate. "
           "Judeci tu (docs/Curba.md)."),
    Termen("curba_lei", "lei", "Abaterea față de curbă, în lei",
           "Aceeași abatere, în lei pe titlu: cât ar costa titlul la câștigul pe an de pe linie, minus prețul de acum. "
           "+0,64 înseamnă că, după linie, titlul ar costa cu 0,64 lei mai mult.",
           "Pune abaterea în bani, ca s-o compari cu comisioanele unei cumpărări urmate de vânzare.",
           (raport, "Curba:"), 6),
    Termen("editia", "ediția", "Ediția Fidelis",
           "Ministerul Finanțelor vinde aproape în fiecare lună titluri Fidelis noi, la 100 (o ediție). Coloana arată "
           "luna (lună.an) ultimei ediții la care s-a putut măsura cum a mișcat prețul acestui titlu.",
           "Când ediția nouă vine cu dobânzi mai mari, titlurile vechi tind să se ieftinească; cu dobânzi mai mici, să "
           "se scumpească. Ediția următoare e în pagina titlului, la calendar.",
           (raport, "Ediția:"), 7),
    Termen("editia_estimat", "est.", "Efectul ediției, socotit",
           "Cât ar fi trebuit să se miște prețul, în lei pe titlu, după cât s-a schimbat dobânda ediției față de cea "
           "de dinainte și după cât de sensibil e titlul (Dm).",
           "Alături de „obs.”, arată dacă prețul a urmat socoteala.",
           (raport, "Ediția:"), 7),
    Termen("editia_observat", "obs.", "Efectul ediției, văzut",
           "Cât s-a mișcat de fapt prețul mediu al titlului când a început vânzarea ediției noi (subscrierea), față de "
           "prețul din ultima zi cu tranzacții de cu vreo 10 zile înainte.",
           "Comparat cu „est.”, arată cât de bine prezice Dm efectul edițiilor (docs/Durata.md).",
           (raport, "Ediția:"), 7),
    Termen("p_titluri", "titluri", "Titlurile",
           "Câte bucăți ai din titlul acesta acum, cum le arată brokerul (cantitatea).",
           "Toate sumele de pe rând sunt pe toate bucățile deodată: costul, profitul, dobânda.",
           tabel="portofoliu"),
    Termen("p_data", "data", "Ziua cumpărării",
           "Ziua în care ai cumpărat, din istoricul contului citit din API. Dacă ai cumpărat în mai multe zile (în tranșe), apar toate zilele.",
           "De la ea se socotesc dobânda plătită la cumpărare și cât ai ținut titlul.",
           (portofoliu, "Cumpărarea:"), tabel="portofoliu"),
    Termen("p_net", "preț net (brut)", "Prețul tău net",
           "Prețul pe care l-ai dat pe un titlu, fără dobânda strânsă până atunci (prețul net, cum se vede la bursă). În paranteză, prețul cu dobânda adăugată (prețul brut): ce ai plătit de fapt pe bucată, fără comision.",
           "E punctul de pornire pentru „evoluția”: arată dacă prețul de acum e peste sau sub cel dat de tine.",
           (portofoliu, "Cumpărarea:"), tabel="portofoliu"),
    Termen("p_cost", "cost pe titlu (total)", "Costul pe titlu",
           "Cât te-a costat de fapt un titlu: tot ce ai plătit (prețul, dobânda strânsă și comisionul), împărțit la numărul de titluri. În paranteză, totalul plătit. „≠ platforma” apare când totalul nu iese la ban cu cel de la broker.",
           "E suma față de care se măsoară orice câștig sau pierdere de pe rând.",
           (portofoliu, "Cumpărarea:"), tabel="portofoliu"),
    Termen("p_randament", "randament", "Randamentul la cumpărare",
           "Cât câștigi pe an, în procente, dacă ții titlul până când statul îți dă banii înapoi, la prețul la care l-ai cumpărat (randamentul până la scadență, y).",
           "Îl compari cu randamentul altor titluri sau cu dobânda unui depozit: spune cât de bună a fost cumpărarea, dacă nu vinzi înainte.",
           (portofoliu, "Cumpărarea:"), tabel="portofoliu"),
    Termen("p_ultimul", "ultimul preț (când)", "Ultimul preț",
           "Cel mai nou preț la care s-a vândut titlul la bursă, fără dobânda strânsă (net): ultima tranzacție de azi, la ora citirii contului (lângă el scrie „azi”, fără ora tranzacției); dacă azi n-a fost niciuna, prețul de închidere al ultimei zile cu tranzacții, cu data ei.",
           "Din el se socotesc evoluția, profitul dacă vinzi acum și randamentul de acum.",
           (portofoliu, "Acum:"), tabel="portofoliu"),
    Termen("p_evolutia", "evoluția", "Evoluția prețului",
           "Cu cât s-a mișcat prețul de la cumpărarea ta: ultimul preț față de prețul tău net, în procente. Verde, a crescut; roșu, a scăzut; nuanța e mai tare cu cât mișcarea e mai mare.",
           "Arată dintr-o privire dacă piața a mers în favoarea ta, fără comisioane și fără dobândă; câștigul adevărat e la „profit net”.",
           (portofoliu, "Acum:"), tabel="portofoliu"),
    Termen("p_profit", "profit net (lei)", "Profitul net, dacă vinzi acum",
           "Cât ți-ar rămâne câștig sau pierdere dacă ai vinde acum, la ultimul preț, după toate comisioanele și cu dobânda încasată la vânzare (profitul net), în procente din cât ai plătit; în paranteză, în lei. Verde, câștig; roșu, pierdere.",
           "Spune dacă o vânzare azi te-ar lăsa pe plus. Banii din vânzare ajung în cont după două zile de bursă (decontarea), iar calculul socotește dobânda până atunci.",
           (portofoliu, "Acum:"), tabel="portofoliu"),
    Termen("p_dobanda", "dobânda ta (lei)", "Dobânda ta",
           "Cât ai câștigat din dobânda titlului (cupon) de când îl ai, dacă vinzi în ședința vânzării: dobânda strânsă până la vânzare, minus cea plătită la cumpărare, plus cupoanele încasate între timp; în procente din cât ai plătit, în paranteză în lei.",
           "Desparte câștigul din dobândă de cel din preț: chiar cu prețul pe loc, dobânda crește în fiecare zi.",
           (portofoliu, "Acum:"), tabel="portofoliu"),
    Termen("p_cupon", "cuponul (referința)", "Cuponul următor",
           "Ziua în care statul plătește următoarea dobândă pe un an (cuponul). În paranteză, ziua după care cine are titlul primește cuponul (data de referință); cu „~”, data e socotită, nu confirmată.",
           "Dacă vinzi înainte de data din paranteză, cuponul îl ia cumpărătorul, dar îți plătește în preț dobânda strânsă până atunci; după ea, cuponul îl primești tu.",
           (portofoliu, "Acum:"), tabel="portofoliu"),
    Termen("p_prag", "break-even", "Break-even",
           "Prețul la care, dacă vinzi, ieși exact pe zero din preț: fără câștig și fără pierdere, după toate comisioanele (punctul de echilibru). Dobânda strânsă nu intră: ea vine peste, ca „dobânda ta”.",
           "Sub el, o vânzare te costă; peste el, câștigi. Îl compari cu ultimul preț.",
           (portofoliu, "Acum:"), tabel="portofoliu"),
    Termen("p_tinta", "prețul (profitul)", "Prețul țintă",
           "Cel mai mic preț la care ar trebui să vinzi ca să-ți rămână câștigul ales din preț (ținta, implicit 0,30% din cât ai plătit), după toate comisioanele: profitul operațional, fără dobânda strânsă, care vine peste. În paranteză, profitul acela (ținta), în procente.",
           "E prețul de pus în ordinul de vânzare dacă vrei exact câștigul acela. Ținta o schimbi în căsuța de deasupra tabelului.",
           (portofoliu, "Ținta ta:"), tabel="portofoliu"),
    Termen("p_y_tinta", "randament (acum)", "Randamentul la prețul țintă",
           "Cât ar câștiga pe an cine îți cumpără titlul la prețul țintă (randamentul cumpărătorului, y); în paranteză, același randament la ultimul preț.",
           "Ținta se atinge când piața acceptă un randament mai mic: cu cât cifra din față e mai jos decât cea din paranteză, cu atât ținta e mai departe.",
           (portofoliu, "Ținta ta:"), tabel="portofoliu"),
    Termen("p_ordin", "titluri × preț", "Ordinul tău de vânzare",
           "Ordinul de vânzare deschis în platforma brokerului pe titlul acesta: câte titluri și la ce preț (limita). „—” când nu ai niciunul.",
           "Pune alături ordinul real și ținta calculată: vezi dacă limita ta e sub sau peste țintă.",
           (portofoliu, "Ordinul tău de vânzare:"), tabel="portofoliu"),
    Termen("p_ordin_profit", "profit net (lei)", "Profitul net la ordinul tău",
           "Cât ți-ar rămâne dacă ordinul se execută la limita ta, pe cantitatea lui, după toate comisioanele (profitul net); în procente din cât ai plătit, în paranteză în lei.",
           "Spune dinainte cu ce rămâi dacă ordinul se execută.",
           (portofoliu, "Ordinul tău de vânzare:"), tabel="portofoliu"),
    # Prima pagină (cererea autorului din 15.11.2026, macheta validată): pe ecran, termenii profesionali, cu majuscule;
    # aici, explicația pe înțeles. Un clic pe capul coloanei deschide termenul.
    Termen("pp_simbol", "SIMBOL", "Simbolul",
           "Numele scurt sub care se găsește titlul la bursă. Numele întreg al firmei apare când ții mouse-ul pe "
           "simbol; la titlurile de stat, „R” urmat de anul și luna în care statul îți dă banii înapoi (R3202A: "
           "februarie 2032).",
           "Un clic pe simbol deschide fișa titlului: la acțiuni, fișa acțiunii; la Fidelis, raportul emisiunii.",
           tabel="acasa"),
    Termen("pp_cant", "CANT.", "Cantitatea",
           "Câte bucăți ai din titlul acesta acum, cum le arată contul brokerului.",
           "Toate sumele de pe rând sunt pe toate bucățile deodată.",
           tabel="acasa"),
    Termen("pp_pret_ach", "PREȚ ACHIZIȚIE", "Prețul real de achiziție",
           "Cât te-a costat de fapt o bucată: tot ce ai plătit, cu comisioanele cumpărării, împărțit la cantitate. La "
           "Fidelis, prețul net, fără dobânda strânsă plătită vânzătorului și fără comision, ca să se poată pune lângă "
           "LAST BID și BREAK-EVEN; cel cu dobânda și comisionul apare la mouse.",
           "E prețul cu care se compară orice preț de azi: sub el, ești pe minus înainte de costurile vânzării.",
           (prima_pagina, "PREȚ ACHIZIȚIE ="), tabel="acasa"),
    Termen("pp_total", "TOTAL ACHIZIȚIE", "Totalul achiziției",
           "Toți banii care au ieșit din cont pentru poziția aceasta, cu comisioanele.",
           "Față de el se măsoară câștigul sau pierderea (P/L) și ținta.",
           (prima_pagina, "TOTAL ACHIZIȚIE ="), tabel="acasa"),
    Termen("pp_bid", "LAST BID", "Cererea cea mai bună din piață, la ultima citire",
           "Cel mai mare preț pe care cineva îl oferă acum ca să cumpere titlul (bid). E prețul la care poți vinde pe "
           "loc. La mouse, câte bucăți cere la prețul acela. Cu „*”: nu e niciun cumpărător acum (de pildă, în afara "
           "ședinței), deci se ia ultimul preț. Cu „‹”: cumpărătorul cere mai puține bucăți decât ai.",
           "Arată ce valorează poziția într-o vânzare pe care chiar o poți face, nu la un preț de afișaj.",
           (prima_pagina, "LAST BID ="), tabel="acasa",
           atentie="Bid-ul e cel de la ora citirii contului. Se schimbă de la un minut la altul: „Actualizează API” îl "
                   "citește din nou."),
    Termen("pp_min_max", "MIN / MAX 52S", "Cel mai mic și cel mai mare preț din ultimul an",
           "Cel mai mic și cel mai mare preț la care s-a tranzacționat acțiunea în ultimele 52 de săptămâni, pe două "
           "coloane: MIN 52S și MAX 52S. Se iau din minimul și maximul fiecărei ședințe, nu din prețul de "
           "închidere. La mouse, ziua fiecăruia. La titlurile de stat, „—”.",
           "Pui prețul de acum între cele două: aproape de minim, acțiunea e ieftină față de ultimul an; aproape de "
           "maxim, scumpă. Nu spune încotro merge, ci unde e față de cât s-a mișcat.",
           (prima_pagina, "MIN / MAX 52S ="), tabel="acasa",
           atentie="Când firma a dat acțiuni gratuite sau a făcut un split în ultimul an, prețurile de dinainte se "
                   "micșorează în aceeași proporție (prețuri ajustate), ca pe bvb.ro, altfel ar părea o prăbușire. "
                   "Ședința de azi intră abia seara, după descărcarea prețurilor. La DIGI, minimul diferă de bvb.ro cu "
                   "un ban: bursa ajustează cu un factor puțin diferit de al brokerul."),
    Termen("pp_valoare", "VALOARE NETĂ", "Cât încasezi dacă vinzi acum",
           "Banii care îți intră în cont dacă vinzi toată cantitatea la bid, după comisionul vânzării și, la acțiuni "
           "și ETF-uri, după impozitul pe câștig. La Fidelis, cu dobânda strânsă până la decontare, fără impozit.",
           "E valoarea reală a poziției azi, cu toate costurile.",
           (prima_pagina, "VALOARE NETĂ ="), tabel="acasa",
           atentie="Impozitul pe câștig la acțiuni: 6% sub un an de la cumpărare, 3% după (din 2026); pe pierdere, zero."),
    Termen("pp_pl", "P/L NET", "Câștigul sau pierderea netă",
           "Cât câștigi sau cât pierzi dacă vinzi acum. P/L vine din engleză: P = profit (câștig), L = loss "
           "(pierdere); NET = după toate costurile, adică după comisioane și impozit. Se socotește așa: cât încasezi "
           "dacă vinzi acum (valoarea netă) minus cât ai plătit (totalul achiziției), în lei. Verde, câștig; roșu, "
           "pierdere. Mai jos, „Pe cifrele tale”, vezi fiecare cifră de unde vine.",
           "Spune dintr-o privire dacă o vânzare acum te lasă pe plus.",
           (prima_pagina, "P/L NET ="), tabel="acasa"),
    Termen("pp_pl_pc", "P/L NET (%)", "Câștigul sau pierderea netă, la sută",
           "Același câștig sau aceeași pierdere (P/L = profit/loss, câștig/pierdere), în procente din cât ai plătit: "
           "−1,36% înseamnă că din fiecare 100 de lei plătiți ai pierde 1,36 lei dacă vinzi acum.",
           "Compară pozițiile între ele pe aceeași măsură, oricât de mari ar fi.",
           (prima_pagina, "P/L NET (%) ="), tabel="acasa"),
    Termen("pp_azi", "AZI (%)", "Cât s-a mișcat prețul azi",
           "Cu cât a urcat sau a coborât prețul în ședința de azi, față de cum s-a închis ședința de dinainte, în "
           "procente: +1,20% înseamnă că o acțiune care ieri se închidea la 10 lei se vinde acum cu 10,12. Înainte de "
           "prima tranzacție a zilei, cifra e a ședinței trecute, gri.",
           "Vezi dintr-o privire ce se întâmplă azi în cont, fără să deschizi fiecare fișă.",
           (prima_pagina, "AZI (%) ="), tabel="acasa",
           atentie="În ziua ex-dividend, bvb.ro scade dividendul din prețul de referință; aici nu, așa că scăderea "
                   "dividendului apare în cifră."),
    Termen("pp_zile", "ZILE DEȚINUTE", "De câte zile ai poziția",
           "Zilele calendaristice de la cumpărare până azi. Cu mai multe cumpărări pe aceeași acțiune, cel mai vechi "
           "și cel mai nou lot („400–35”). Verde: toate loturile au cel puțin un an.",
           "Impozitul pe câștig depinde de ele: 3% pe ce ai ținut cel puțin 365 de zile, 6% pe ce ai ținut mai puțin "
           "(din 2026). La Fidelis nu e impozit; rămâne numai numărătoarea.",
           (prima_pagina, "ZILE DEȚINUTE ="), tabel="acasa"),
    Termen("pp_be", "BREAK-EVEN", "Prețul la care ieși pe zero",
           "Cel mai mic preț de vânzare la care primești înapoi tot ce ai plătit, după toate comisioanele "
           "(break-even). Sub el, vânzarea e pe pierdere; peste el, pe câștig.",
           "E pragul pe care îl compari cu bid-ul; și reperul unui ordin de vânzare.",
           (prima_pagina, "BREAK-EVEN ="), tabel="acasa",
           atentie="La Fidelis, numai din preț (profitul operațional): dobânda strânsă cât ai ținut titlul și "
                   "cupoanele nu intră, vin peste; ca „break-even” din „Pozițiile Fidelis” și ca în calculator."),
    Termen("pp_pe", "P/E", "De câți ani de profit e prețul firmei",
           "Prețul întregii firme la bursă (capitalizarea), împărțit la profitul ei pe ultimele 12 luni (preț/profit, "
           "P/E). Un P/E de 10 înseamnă că firma costă cât 10 ani din profitul de acum. Cifra e socotită din raportul cel "
           "mai nou al firmei, pe profitul acționarilor companiei-mamă.",
           "Arată cât de scumpă e acțiunea; istoricul lui, pe ani, e pe fișa acțiunii (acolo, socotit de noi pe "
           "compania singură, deci poate diferi de bvb.ro).",
           (prima_pagina, "P/E ="), tabel="acasa",
           pe_larg=('Ce măsoară. Când cumperi o acțiune, cumperi o bucățică din firmă și, odată cu ea, o bucățică din profitul ei. P/E (price/earnings, preț/profit; în românește i se spune și PER) pune alături ce plătești și ce primești: prețul întregii firme la bursă (capitalizarea = prețul unei acțiuni × numărul tuturor acțiunilor) împărțit la profitul net al firmei pe ultimele 12 luni. Același rezultat iese și pe o singură acțiune: prețul ei împărțit la profitul care îi revine.', 'Cum se citește. Un P/E de 10 înseamnă că, dacă profitul ar rămâne la fel, firma ar strânge în 10 ani un profit cât prețul ei de azi. Întors, 1 / P/E e randamentul din profit: la P/E 10, profitul e 10% din preț pe an; la P/E 20, 5%; la P/E 40, 2,5%. Așa îl poți pune lângă dobânda unui titlu de stat: o acțiune al cărei profit e mai mic, în procente, decât dobânda Fidelis e cumpărată de piață pentru altceva decât profitul de azi (creșterea așteptată, dividendele, siguranța afacerii).', 'Mic sau mare. Un P/E mic poate însemna o acțiune ieftină, dar și o firmă de la care piața nu mai așteaptă mult (profit în scădere, risc mare). Un P/E mare poate însemna o firmă scumpă, dar și una de la care piața așteaptă creștere. De aceea P/E-ul nu se judecă singur: se compară cu al aceleiași firme în alți ani (pe fișa acțiunii, la sfârșitul fiecărui an) și cu al firmelor din același domeniu, nu între domenii diferite — o bancă și o firmă de tehnologie au P/E-uri obișnuite foarte diferite.', 'Când înșală. Un profit foarte mic face P/E-ul uriaș (sute), fără ca acțiunea să fie neapărat scumpă: un an prost, o pierdere contabilă o singură dată. Un câștig o singură dată (vânzarea unei clădiri) face P/E-ul mic doar în anul acela. La pierdere, bvb.ro îl arată cu minus (pierdere pe ultimele 12 luni): nu se citește ca un P/E obișnuit, spune doar că firma n-a avut profit.', 'De unde vin cifrele aici. O singură cifră, cea corectă și la zi (decizia ta, 16.11.2026): capitalizarea de pe bvb.ro împărțită la profitul net pe ultimele 12 luni din raportul cel mai nou al firmei, chiar și pe trimestru: profitul anului trecut + profitul de la începutul anului − aceleași luni de anul trecut. La firmele cu filiale, cifrele grupului, partea care revine acționarilor companiei-mamă — fiindcă acțiunea pe care o cumperi e a companiei-mamă, iar ea deține filialele; partea acționarilor minoritari ai filialelor (interesele fără control) nu e a ta. Cifrele din raport le transcriem noi, cu sursa, în calculul de mai jos. De ce nu bvb.ro: la firmele cu filiale, cifra bursei se reface uneori numai amestecând cifrele grupului cu ale companiei singure, iar bursa nu ia rapoartele pe trimestru. Brokerul ia totalul grupului, cu minoritarii, deci îi iese un P/E puțin mai mic. Cifra bvb.ro apare numai când bursa are un raport mai nou decât cel transcris de noi; atunci manualul o spune.'),
           atentie="Când firma publică un raport nou, cifra se schimbă după ce îl transcriem (semnalul e pe pagină); până atunci rămâne pe raportul vechi. Un câștig o singură dată sau fără bani încasați rămâne în profit (de exemplu, o reevaluare contabilă). Un profit foarte mic dă un P/E foarte mare; la pierdere, „—”."),
    Termen("pp_pe_fwd", "P/E FWD", "De câți ani din profitul bugetat e prețul firmei",
           "Prețul întregii firme la bursă (capitalizarea, aceeași ca la P/E), împărțit la profitul pe care firma și "
           "l-a propus pe anul în curs, în bugetul aprobat de acționari (P/E FWD, forward P/E). Exercițiu, "
           "netestat.",
           "Pus lângă P/E, spune încotro se așteaptă să meargă profitul: mai mic decât P/E, profit mai mare; mai mare, "
           "profit mai mic.",
           (prima_pagina, "P/E FWD ="), tabel="acasa",
           pe_larg=('Ce măsoară. P/E-ul obișnuit împarte prețul firmei la profitul ei din ultimele 12 luni, deci la ce a fost. P/E FWD (forward P/E) îl împarte la profitul pe care firma îl așteaptă pe anul în curs: cât de scumpă e acțiunea față de ce urmează, nu față de ce a fost.', 'Cum se citește. Se pune lângă P/E-ul din stânga. Dacă P/E FWD e mai mic, firma și-a propus un profit mai mare decât cel din ultimele 12 luni; dacă e mai mare, unul mai mic. Exemplu: P/E 25 și P/E FWD 40 înseamnă că bugetul cere cam 60% din profitul ultimelor 12 luni (25 / 40 = 0,625). 1 / P/E FWD e randamentul din profitul bugetat, ca la P/E.', 'De unde vine profitul așteptat. Din bugetul de venituri și cheltuieli (BVC) aprobat de adunarea acționarilor pe anul în curs: la firmele de stat e obligatoriu și se publică. Aici, din raportul brokerului cu bugetele pe 2026 (31 de companii) și, pentru cele care lipsesc din el, din documentele firmei (nota bugetului aprobat de acționari). Fără buget transcris, „—”. Nu se folosesc estimările analiștilor: nu le citim de nicăieri.', 'Când înșală. Bugetul e al companiei singure, iar P/E-ul de alături e pe grup, când firma are filiale: nu se compară la virgulă. Bugetele firmelor de stat sunt de obicei prudente, depășite des în realizat, deci P/E FWD iese mai mare decât va fi. Spre sfârșitul anului, bugetul anului în curs spune tot mai puțin despre ce urmează, iar bugetele pe anul următor se aprobă abia în primele luni ale lui. Un profit bugetat foarte mic dă un P/E FWD foarte mare.', 'Exercițiu, netestat. Că P/E FWD ajută la a ghici prețul nu s-a încercat pe anii trecuți: bugetele vechi nu sunt încă în depozit. Până atunci, e o cifră de citit, nu un semnal de cumpărare sau vânzare.'),
           atentie="Bugetul e al companiei singure, P/E-ul de alături al grupului, când are filiale; bugetele de stat sunt prudente; exercițiu, netestat."),
    Termen("pp_pbv", "P/BV", "Prețul față de averea netă",
           "Prețul întregii firme la bursă, împărțit la averea ei netă din ultimul raport (capitalurile proprii; "
           "preț/valoare contabilă). Sub 1, firma se vinde la bursă mai ieftin decât averea ei din bilanț. Cifra e "
           "socotită din raportul cel mai nou al firmei, pe averea acționarilor companiei-mamă.",
           "Un reper de ieftinătate care merge și când profitul e mic sau negativ.",
           (prima_pagina, "P/BV ="), tabel="acasa",
           pe_larg=('Ce măsoară. Averea netă a unei firme (capitalurile proprii, „valoarea contabilă”, book value) e tot ce are firma în bilanț — clădiri, utilaje, stocuri, bani, sume de încasat — minus tot ce datorează. E partea care, pe hârtie, rămâne acționarilor. P/BV (price/book value) împarte prețul întregii firme la bursă (capitalizarea) la această avere netă: cât plătește piața pentru fiecare leu de avere netă.', 'Cum se citește. P/BV 1 înseamnă că bursa prețuiește firma exact cât scrie în bilanț. Sub 1, o poți cumpăra mai ieftin decât averea ei din bilanț: fie e o ocazie, fie piața crede că averea valorează mai puțin decât scrie (utilaje vechi, active care nu mai aduc bani). Peste 1, piața plătește în plus pentru ce produce averea: o firmă care scoate profit mare dintr-o avere mică valorează firesc mai mult decât averea ei.', 'Legătura cu P/E. P/BV = P/E × rentabilitatea capitalului (ROE = profitul / averea netă). O firmă cu P/E 20 și un profit de 16% din averea netă are P/BV 3,2. De aceea un P/BV mare nu e rău în sine, dacă vine dintr-o rentabilitate mare.', 'Când e util. Mai ales la bănci, asigurări, holdinguri și firme cu multe active, unde averea e mai ușor de evaluat; și când profitul e mic sau negativ, iar P/E-ul nu mai spune nimic.', 'Când înșală. Averea din bilanț e la costul de atunci, nu la cât valorează azi (un teren cumpărat acum 30 de ani). Firmele care trăiesc din mărci, programe sau oameni au puțină avere în bilanț și un P/BV mare firesc. Aici, o singură cifră, cea la zi (decizia ta, 16.11.2026): capitalizarea bvb.ro / averea netă din raportul cel mai nou al firmei, chiar și pe trimestru; la firmele cu filiale, averea grupului care revine acționarilor companiei-mamă (bvb.ro împarte la toată averea grupului, cu minoritarii, deci îi iese un P/BV puțin mai mic). Cifra bvb.ro apare numai când bursa are un raport mai nou decât cel transcris.')),
    Termen("pp_de", "D/E", "Cât datorează firma față de cât are",
           "Toate datoriile firmei, pe termen scurt și lung, împărțite la averea ei netă (gradul de îndatorare, "
           "datorii/capitaluri). 1,00 înseamnă că datorează cât are.",
           "O firmă foarte îndatorată e mai expusă la dobânzi mari și la ani proști.",
           (prima_pagina, "D/E ="), tabel="acasa",
           pe_larg=('Ce măsoară. D/E (debt/equity, datorii/capitaluri; gradul de îndatorare) împarte toate datoriile firmei — furnizorii neplătiți încă, creditele, obligațiunile, taxele de plătit, pe sub un an și pe peste un an — la averea ei netă. Spune câți lei datorează firma pentru fiecare leu al acționarilor.', 'Cum se citește. 0,5 înseamnă că datorează jumătate din cât are; 1, cât are; 2, de două ori cât are. Datoriile nu sunt rele în sine: cu bani împrumutați, profitul acționarilor crește mai repede în anii buni. Dar ratele și dobânzile rămân de plătit și în anii proști, iar când dobânzile cresc, datoriile scumpe mănâncă din profit.', 'Ce e normal depinde de domeniu. Firmele cu venituri stabile și reglementate (transportul de gaze, energia) duc firesc mai multe datorii; o firmă ale cărei vânzări sar de la un an la altul, mai puține. Băncile au datorii de multe ori mai mari decât averea, fiindcă depozitele clienților sunt datorii: nu se compară cu celelalte firme.', 'Ce urmărești. Cum se mișcă de la un an la altul (pe fișa acțiunii, pe fiecare an): un grad care urcă repede, fără să crească și profitul, e un semnal de urmărit.', 'De unde vin cifrele aici. bvb.ro nu publică gradul de îndatorare, deci aici îl socotim noi: „datorii” sunt toate datoriile din bilanț, nu numai creditele (unii analiști iau numai datoriile financiare, iar brokerului arată „datorii financiare / capitaluri”, pe grup: alte cifre, alt rezultat). Cifrele sunt ale companiei singure, din ultimul raport anual publicat, nu ale grupului.')),
    Termen("pp_dy", "DY (%)", "Randamentul dividendului",
           "Dividendul pe o acțiune din profitul ultimului an, înainte de impozit, împărțit la preț, în procente "
           "(dividend yield). Cifra e cea de pe bvb.ro (DIVY).",
           "Compară cât îți aduce acțiunea din dividende cu dobânda unui titlu de stat.",
           (prima_pagina, "DY (%) ="), tabel="acasa",
           pe_larg=('Ce măsoară. DY (dividend yield, randamentul dividendului) spune cât din prețul de azi ți-a dat firma în bani, ca dividend: dividendul brut pe o acțiune, înainte de impozit, împărțit la preț. Aici e DIVY-ul de pe bvb.ro, neschimbat, pe dividendul anului scris de bursă (de obicei, cel din profitul anului trecut).', 'Cum se citește. DY 6% înseamnă că la 100 de lei puși azi în acțiune firma a plătit, în ultimul an, 6 lei brut. Se pune lângă dobânda unui titlu de stat, cu o diferență mare: dividendul nu e promis. Anul următor poate fi mai mare, mai mic sau zero; dobânda Fidelis e scrisă de la emitere.', 'Cât ajunge la tine. Din brut se reține impozitul pe dividend (cota anului plății: 16% în 2026) și comisionul depozitarului (1%); pe cont intră mai puțin decât arată DY-ul.', 'Capcane. Un DY mare poate veni dintr-un preț căzut, când piața se așteaptă ca dividendul să fie tăiat, sau dintr-un dividend special, dat o singură dată. DY-ul e trecutul. Un DY zero nu înseamnă o firmă proastă: unele își reinvestesc tot profitul.', 'Data ex. Ca să primești dividendul, trebuie să ai acțiunile cumpărate cel târziu în ziua de bursă dinaintea datei ex. În ziua ex, prețul scade de obicei cu aproximativ cât dividendul: a cumpăra chiar înainte doar ca să iei dividendul nu e un câștig gratuit.'),
           atentie="Pe cont intră mai puțin: se scad impozitul pe dividend (16% în 2026) și comisionul depozitarului."),
    Termen("pp_tinta", "ȚINTĂ (%)", "Câștigul pe care îl vrei",
           "Câștigul net pe care vrei să ți-l lase o vânzare, în procente din cât ai plătit. Îl scrii tu: caseta de "
           "sus îl pune pe toate rândurile, caseta de pe rând numai pe rândul acela.",
           "Din el iese prețul de vânzare de alături.",
           (prima_pagina, "ȚINTĂ (%) ="), tabel="acasa",
           atentie="La Fidelis, câștigul din preț (operațional), fără dobânda strânsă și fără cupoane."),
    Termen("pp_castig_tinta", "CÂȘTIG ȚINTĂ", "Câți lei îți rămân la ținta ta",
           "Câștigul net, în lei, dacă vinzi toată cantitatea la prețul de vânzare de alături: ce încasezi după "
           "comisioane și impozit, minus cât ai plătit. Procentul țintei, pus în bani pe deținerea ta.",
           "Vezi dintr-o privire dacă vânzarea merită: 3% dintr-o poziție mică pot fi câțiva lei.",
           (prima_pagina, "CÂȘTIG ȚINTĂ ="), tabel="acasa",
           atentie="La Fidelis, câștigul din preț: dobânda strânsă cât ai ținut titlul și cupoanele vin peste el."),
    Termen("pp_pret_tinta", "PREȚ VÂNZARE", "Prețul la care vinzi pentru ținta ta",
           "Cel mai mic preț la care trebuie să vinzi ca să-ți rămână exact câștigul ales, după comisioane și impozit.",
           "E prețul de pus în ordinul de vânzare cu limită.",
           (prima_pagina, "PREȚ VÂNZARE ="), tabel="acasa",
           atentie="La Fidelis, ținta e din preț (operațională), fără dobânda strânsă și fără cupoane: R3610A, vândut "
                   "pe 18.11.2026 la ținta socotită cu dobânda, a lăsat 0,00 lei din preț."),
    Termen("pp_cash", "CASH", "Banii liberi din cont",
           "Banii pe care îi poți folosi acum la un ordin nou: cashul din cont, minus ce țin deoparte ordinele de "
           "cumpărare deschise.",
           "Îți spune cât mai poți cumpăra azi.",
           (prima_pagina, "Sus:"), tabel="acasa"),
    Termen("pp_blocat", "CASH BLOCAT", "Banii ținuți deoparte",
           "Banii pe care platforma îi ține deoparte: ordinele de cumpărare încă neexecutate și cumpărările încă "
           "neplătite de tot (decontarea, la două zile de bursă).",
           "Se eliberează când ordinul se execută sau se anulează.",
           (prima_pagina, "Sus:"), tabel="acasa"),
    Termen("pp_investit", "INVESTIT", "Cât ai pus în titluri",
           "Suma totalurilor de achiziție ale tuturor pozițiilor.",
           "Cât din bani lucrează acum în titluri.",
           (prima_pagina, "Sus:"), tabel="acasa"),
    Termen("pp_valoare_neta", "VALOARE NETĂ", "Cât ai, dacă vinzi tot acum",
           "Cashul din cont plus valoarea netă a fiecărei poziții, vândută acum la bid, după comisioane și impozit.",
           "E averea reală din cont, cu toate costurile scăzute.",
           (prima_pagina, "Sus:"), tabel="acasa"),
    Termen("pp_depuneri", "DEPUNERI", "Banii depuși",
           "Toți banii depuși în cont, din lista operațiilor contului. Un clic pe casetă deschide lista.",
           "Față de ei se măsoară câștigul pe tot contul.",
           (prima_pagina, "Sus:"), tabel="acasa"),
    Termen("pp_retrageri", "RETRAGERI", "Banii retrași",
           "Banii scoși din cont, adunați din lista operațiilor brokerului. Un clic pe casetă deschide lista: "
           "fiecare retragere, cu data, și orice altă operație care nu e cumpărare, vânzare sau depunere.",
           "Retragerile se scad din depuneri în P/L CONT: banii scoși nu mai sunt nici în cash, nici printre banii "
           "puși.",
           (prima_pagina, "Sus:"), tabel="acasa"),
    Termen("pp_pl_total", "P/L CONT", "Câștigul pe tot contul",
           "Câștigul sau pierderea pe tot contul (P/L = profit/loss, câștig/pierdere): cât ai dacă vinzi tot acum "
           "(cashul plus valoarea netă a fiecărei poziții) minus banii puși (depunerile, fără ce ai retras), în lei "
           "și în procente din ei. Dedesubt, din ce se compune: pozițiile deschise (totalul tabelului de jos) și operațiile "
           "încheiate (vânzările făcute, cupoanele și dividendele încasate, ai căror bani sunt acum în cash).",
           "Spune dacă, vânzând tot acum, ai mai mulți bani decât ai pus.",
           (prima_pagina, "Sus:"), tabel="acasa",
           atentie="Diferă de totalul tabelului fiindcă tabelul are numai pozițiile de acum; câștigul din ce ai vândut "
                   "deja sau ai încasat stă în cash. Cele două cifre de sub casetă, adunate, dau P/L CONT."),
    # Fișa acțiunii (prima etapă v2, 12–15.11.2026).
    Termen("f_grafic", "Prețul", "Graficul prețului",
           "Lumânările (sau barele, sau linia) arată, pe fiecare bară, deschiderea, maximul, minimul și închiderea; verde, bara care a închis peste deschidere, roșu, sub. Perioada se alege jos, de la 1 zi la 10 ani: pe 1 zi și 5 zile, barele sunt de câteva minute, din tranzacțiile zilei, cerute la API; de la o lună în sus, din istoricul zilnic, pe zile, săptămâni sau luni. Liniile întrerupte orizontale sunt prețul tău mediu (verde), prețul la care ieși pe zero (roșu) și ordinele tale deschise (albastru); cercul C, cumpărarea ta, la prețul plătit; pe axa timpului, D (data ex a unui dividend), R (un raport publicat) și C. Sus, „Indicatori” pune mediile, benzile și panourile de dedesubt, „Compară” trece graficul în procente, alături de alte titluri, iar „Generează” desenează ce găsesc regulile din capitolul „Analiza tehnică”. Rotița apropie, trasul mută, dublul clic arată iar toată perioada.",
           "Vezi unde e prețul de azi față de cumpărarea ta și față de pragul de zero, și cum a mers acțiunea în anii trecuți.",
           (fisa_actiune, "Prețul pe grafic"), tabel="fisa",
           atentie="Prețurile vechi sunt ajustate pentru acțiunile gratuite și split-uri, ca linia să nu sară în ziua lor; nu sunt ajustate pentru dividende: în ziua datei ex, prețul scade cu aproximativ dividendul."),
    Termen("f_cost", "total refăcut", "Costul cumpărării, refăcut",
           "Ce ar fi trebuit să plătești după grila de comisioane brokerului, socotit de aplicație, pus lângă ce ți s-a luat de fapt din cont. Diferența 0,00 înseamnă că ți s-a luat exact cât spune grila.",
           "Verifică fiecare cumpărare: un comision luat greșit se vede aici, la ban.",
           (fisa_actiune, "Costul refăcut"), tabel="fisa",
           atentie="Comisionul fix e de 0,3 euro, iar grila nu spune cu cursul BNR din ce zi îl transformă în lei; de aceea costul se reface pe două cursuri, al zilei și al zilei dinainte."),
    Termen("f_break_even", "break-even", "Prețul la care ieși pe zero",
           "Cel mai mic preț de vânzare la care primești înapoi tot ce ai plătit, după comisioanele cumpărării și ale vânzării (prețul de echilibru, break-even). Sub el, vânzarea e pe pierdere; peste el, pe câștig.",
           "E pragul sub care nu are sens să vinzi decât dacă vrei să tai pierderea; și reperul unui ordin de vânzare cu limită.",
           (fisa_actiune, "Break-even"), tabel="fisa"),
    Termen("f_net", "rămâne net", "Ce îți rămâne dacă vinzi acum",
           "Banii care îți rămân în plus sau în minus dacă vinzi toată poziția la ultimul preț: încasarea după comisioane, minus cât ai plătit, minus impozitul pe câștig (rezultatul net).",
           "E cifra reală a poziției azi, cu toate costurile, nu doar diferența de preț.",
           (fisa_actiune, "Vânzarea acum"), tabel="fisa",
           atentie="Impozitul depinde de cât timp ai ținut acțiunile: sub un an, cota mai mare (6% din 2026), de la un an, cea mică (3%). Pe pierdere nu se plătește impozit."),
    Termen("f_per", "P/E la sfârșitul anului", "De câți ani de profit era prețul firmei",
           "Prețul întregii firme la bursă (capitalizarea), împărțit la profitul ei pe ultimele 12 luni (raportul preț/profit). Un P/E de 10 înseamnă că firma costă cât 10 ani din profitul de acum.",
           "Compară cât de scumpă e o acțiune față de ea însăși în alți ani și față de alte firme: un P/E mic poate fi o ocazie sau un semn că piața se așteaptă la profit mai mic.",
           (fisa_actiune, "P/E la sfârșitul anului"), tabel="fisa",
           atentie="Profitul intră numai de la ziua în care a fost publicat, nu de la sfârșitul anului: P/E-ul dintr-o zi veche folosește doar ce se știa atunci. Cifrele sunt ale companiei singure, nu ale grupului: istoricul, din formularele MF. P/E-ul de azi e cel din linia de sus a fișei, al grupului, partea acționarilor companiei listate pe BVB."),
    Termen("f_grad", "gradul de îndatorare", "Cât datorează firma față de cât are",
           "Toate datoriile firmei, pe termen scurt și lung, împărțite la averea ei netă (capitalurile proprii; gradul de îndatorare). 1,00 înseamnă că datorează cât are.",
           "O firmă foarte îndatorată e mai expusă la dobânzi mari și la ani proști; un grad care crește de la an la an e un semnal de urmărit.",
           (fisa_actiune, "Gradul de îndatorare"), tabel="fisa"),
    Termen("f_data_ex", "data ex", "Ziua de la care nu mai primești dividendul",
           "Prima zi de bursă în care cine cumpără acțiunea nu mai primește dividendul anunțat (data ex-dividend). Ca să-l primești, trebuie să ai acțiunile cumpărate cel târziu în ziua de bursă dinainte.",
           "Îți spune până când trebuie cumpărat pentru dividend și de ce prețul scade de obicei în ziua aceea.",
           tabel="fisa"),
    Termen("f_randament_div", "randamentul brut", "Cât la sută a dat dividendul",
           "Dividendul pe o acțiune, înainte de impozit, împărțit la prețul din ziua de bursă dinaintea datei ex (randamentul dividendului).",
           "Compară dividendele între ani și între firme, pe aceeași măsură, și cu dobânda de la Fidelis.",
           (fisa_actiune, "Randamentul dividendului"), tabel="fisa",
           atentie="Pe cont intră mai puțin: se scad impozitul pe dividend (cota anului plății: 16% în 2026) și comisionul de 1% al depozitarului."),
    Termen("f_reper", "reperul naiv", "Ghicirea de bază",
           "Probabilitatea dată oricărui titlu, la fel pentru toate: cât de des s-a întâmplat evenimentul, în trecut, la toate titlurile cumpărabile (reperul naiv, frecvența istorică).",
           "E ștacheta: o regulă care nu ghicește mai bine decât ea nu spune nimic în plus. Comparația se face cu scorul Brier, după ce trec 6 sau 12 luni.",
           (jurnal_forecast, "Reperul naiv"), tabel="fisa"),
    Termen("f_ponderi", "ponderi egale", "Ghicirea după ieftinătate și cădere",
           "Probabilitatea dată de prima regulă a aplicației: titlurile ieftine față de profitul și averea lor, și cele care au căzut mult în ultimul an, primesc cât de des s-a întâmplat evenimentul la titlurile la fel de ieftine și de căzute din trecut. Cele două semne cântăresc la fel (ponderi egale).",
           "Arată dacă o idee simplă, „cumpără ce e ieftin și a căzut”, ar fi ghicit mai bine decât reperul. Nu e recomandare: e un exercițiu netestat.",
           (jurnal_forecast, "Ponderi egale"), tabel="fisa",
           atentie="Judecată pe istoric (pasul 4 al planului v2, 2022–2026): n-a trecut. La 6 luni a ghicit mai prost decât reperul; la 12 luni mai bine, dar în 2024–2026 titlurile ieftine și căzute au urcat mai rar decât cele scumpe și crescute. De aceea nu mai apare pe pagina companiei; jurnalul o scrie mai departe, ca să se vadă dacă a avut dreptate peste 6 și 12 luni."),
    Termen("f_scor", "scorul", "Scorul regulii",
           "Un număr între 0 și 1: jumătate din cât de ieftin e titlul față de celelalte (după profit și după averea netă) și jumătate din cât de mult a căzut în ultimul an față de celelalte.",
           "Așază titlurile cumpărabile din aceeași zi în ordine; din locul în ordine vine treimea, iar din treime, probabilitatea.",
           (jurnal_forecast, "Ponderi egale"), tabel="fisa"),
    Termen("f_treime", "treimea", "Treimea scorului",
           "Titlurile cumpărabile din aceeași zi, împărțite în trei grupe egale după scor: de jos, de mijloc, de sus.",
           "Probabilitatea regulii e frecvența evenimentului în treimea titlului, în trecut; cu grupe mari, frecvența e mai stabilă decât pe fiecare titlu.",
           (jurnal_forecast, "Treimea"), tabel="fisa"),
    # F5 și F6, pentru cine le vede prima oară (autorul, 24.11.2026: „unde sunt explicațiile astea pentru cineva care
    # vede prima oară F6?”); textul, din un document de lucru privat, „F6, explicat autorului”; exemplul îl
    # socotește pagina pe loc (`pagina.exemplu_forecast`), ca cifrele să fie cele de azi.
    Termen("f_f5", "F5", "F5: clasamentul după cât de ieftină e firma",
           "Un clasament al firmelor dintr-un grup (BET-XT, BET-NG, BET-FI), refăcut la fiecare deschidere. Pune două "
           "întrebări, cu greutăți egale, puse de noi: e ieftină firma față de celelalte din grup? și e ieftină față de "
           "ea însăși, față de cum se vindea de obicei în ultimii 10 ani? Locul 1 e firma cea mai ieftină, la un loc.",
           "Arată, o dată pe lună, la decizie, care firme din grup merită citite întâi pe fișă. Nu spune ce să "
           "cumperi: e un exercițiu, netestat, până la 24 de luni judecate în jurnal.",
           tabel="forecast",
           pe_larg=(
               "Ce întreabă. Două lucruri, fiecare cu un loc de la 0 (cea mai scumpă din grup) la 1 (cea mai ieftină). "
               "Întâi, cât de ieftină e firma față de celelalte din grup (F1): cât profit primești pentru prețul plătit "
               "(E/P = profitul / prețul, adică 1 / P/E) și câtă avere netă (B/P = 1 / P/BV); locul e media celor "
               "două; o firmă pe pierdere ia locul cel mai de jos. Apoi, cât de ieftină e față de ea însăși: P/BV-ul "
               "de azi împărțit la P/BV-ul ei obișnuit (mediana pe 10 ani); sub 1, azi e mai ieftină decât de obicei.",
               "Cum se socotește. Nota = ½ × locul la F1 + ½ × locul față de istoria ei. O firmă fără mediana pe 10 ani "
               "ia numai F1: mediana vine din fișa fundamentală, deci în BET-XT firmele fără fișă stau în F5 numai cu "
               "F1 (la fel, o firmă cu prea puțini ani la bursă). Firmele se așază după notă: locul 1, nota cea mai "
               "mare. La fondurile BET-FI, P/E și P/BV nu se aplică, deci acolo stă F5-fond, pe P/VUAN (termenul lui). "
               "Firmele greu de vândut (suma ta ar fi mai mult decât se tranzacționează într-o zi obișnuită) nu intră "
               "în clasament.",
               "De ce acestea două. Fiecare, singură, a mers pe bursa noastră în anii trecuți: din treimea cea mai "
               "ieftină după F1, 66 de firme din 100 au adus peste 20% în 12 luni, din cea mai scumpă, 34 din 100 "
               "(2022–2026, proba „ponderi egale”, 17.11.2026); treimea cea mai ieftină față de istoria ei a câștigat "
               "în 12 luni cu 10,8 puncte mai mult decât cea mai scumpă (planul analizei fundamentale, pasul 4, ideea "
               "2). Clasamentul care le pune împreună e nou: se judecă numai de acum înainte.",
               "Unde apare. Pe pagina „Forecast”, secțiunea „Pe grupuri” (BET-XT, BET și BET-NG), unde firmele "
               "stau în ordinea lui F5, și sub tabelele BET-XT, BET și BET-NG, în „Locul în grup”. Pe BET-XT, "
               "clasamentul are numai firmele din jurnal (cel puțin 2 ani de bursă, destul de lichide); celelalte "
               "stau la sfârșit, fără loc, cu motivul. Pe BET-FI, în locul lui, F5-fond.",
               "Cum îl folosești. O dată pe lună, la decizie. O firmă sus la F5 e un nume de citit pe fișă: de ce e "
               "ieftină? scade profitul? are o datorie mare? Ieftin poate fi o ocazie sau un semn că piața știe ceva. "
               "Lângă F5 stau F6, prețul obișnuit și conducerea: când mai multe spun același lucru, firma merită mai "
               "multă atenție.",
               "Cum se judecă. La sfârșitul fiecărei luni, jurnalul scrie locurile; după 6 și 12 luni, ele se compară "
               "cu ce a urmat: dacă firmele de sus au câștigat mai mult decât cele de jos (treimea de sus minus cea "
               "de jos și corelația de rang dintre loc și câștig). Până la 24 de date judecate, F5 e „exercițiu, "
               "netestat”, fără greutate în decizie.")),
    # F5-fond, locul fondurilor BET-FI (planul aprobat de autor pe 2.12.2026, `un document de lucru privat
    # plan.md`); proba pe istoric n-a trecut (secțiunea 6)
    Termen("f_f5_fond", "F5-fond", "F5-fond: locul fondurilor BET-FI după cât de ieftine sunt",
           "Același fel de clasament ca F5, pe cele cinci fonduri din BET-FI (FP, EVER, LION, LONG, TRANSI). La un "
           "fond nu contează profitul, ci averea: cât plătești la bursă pentru 1 leu din averea fondului (P/VUAN = "
           "prețul / VUAN, averea netă pe acțiune). Locul 1 e fondul cel mai ieftin, la un loc: față de celelalte "
           "patru și față de cum se vindea el de obicei.",
           "Arată care fond e acum cel mai ieftin. Proba pe istoric, fixată înainte, n-a trecut, deci nu spune ce să "
           "cumperi: e descriere, nu semnal. Locul se scrie lunar în jurnal și se judecă numai de acum înainte.",
           tabel="forecast",
           atentie="Proba pe istoric (12.2019–11.2025, câștigul net în 12 luni, cu dividendele) n-a trecut: fondul de "
                   "pe locul 1 a câștigat mai mult decât cel de pe ultimul loc numai în 51% din luni (pragul fixat "
                   "înainte, 60%), iar până în aprilie 2022, mai puțin. Componenta „față de istorie” a ieșit mai bine, "
                   "dar s-a văzut după rezultat, deci nu se ia singură (un document de lucru privat, "
                   "secțiunea 6).",
           pe_larg=(
               "Ce întreabă. Două lucruri, fiecare cu un loc de la 0 (cel mai scump) la 1 (cel mai ieftin). Întâi, P/VUAN "
               "față de celelalte fonduri: mai mic înseamnă că plătești mai puțin pentru aceeași avere (o reducere, "
               "discount, mai mare). Apoi, P/VUAN de azi împărțit la mediana lui pe 10 ani (rândul 36 din fișa "
               "fondului): sub 1, fondul e mai ieftin decât se vindea de obicei.",
               "Cum se socotește. Nota = ½ × locul în grup + ½ × locul față de istoria lui. P/VUAN e cel din coloana "
               "P/VUAN (prețul de închidere / ultimul VUAN publicat), iar mediana e cea din rândul 36: nicio cifră nouă. "
               "Fondurile greu de vândut nu intră, ca la firme. F6 nu se aplică: e învățat pe firme cu profit.",
               "De ce P/VUAN. Profitul unui fond e mai ales cât au urcat acțiunile pe care le ține (reevaluare), nu bani "
               "câștigați din activitate; de aceea P/E și P/BV nu spun la fonduri ce spun la firme.",
               "Ce a ieșit pe istoric. Corelația dintre loc și câștigul din anul următor, +0,127 (pragul, 0,10: atins); "
               "locul 1 minus ultimul, +6,91 puncte în medie, dar pe plus numai în 51% din luni (pragul, 60%) și pe "
               "minus până în aprilie 2022. Partea „față de celelalte” n-a spus nimic (FP a fost cel mai scump în 66 "
               "din 72 de luni: arată mai mult ce fond e decât cât e de ieftin acum).",
               "Unde apare. Sub tabelul BET-FI, în „Locul în grup”, cu verdictul lângă el, și pe pagina „Forecast”, "
               "secțiunea „Pe grupuri”, la BET-FI.",
               "Cum se judecă. Din ultima ședință a lui decembrie 2026, jurnalul scrie locurile la sfârșitul fiecărei "
               "luni, cu cele două părți alături; după 12 luni, ele se compară cu ce a urmat. Pe istoricul de până "
               "acum nu se mai caută altă greutate, alt prag sau altă perioadă.")),
    Termen("f_f6", "F6", "F6: modelul care învață din trecut",
           "Tot un clasament, dar cu greutățile puse de program, nu de noi. Pe fiecare firmă, patru întrebări: e "
           "ieftină față de profit? e ieftină față de averea ei? a dat dividend bun în ultimul an? a urcat prețul în "
           "ultimul an? La fiecare, firma primește un loc între celelalte, de la 0 (cea mai slabă) la 1 (cea mai "
           "bună); nota adună cele patru locuri, fiecare cu greutatea lui.",
           "Pune lângă F5 un al doilea fel de a privi aceleași firme. Când amândouă pun o firmă sus, două feluri "
           "diferite de a judeca sunt de acord; când se contrazic, merită văzut de ce. Exercițiu, netestat: fără "
           "greutate în decizie până la 24 de luni judecate.",
           tabel="forecast",
           pe_larg=(
               "Ce întreabă. Patru cifre, fiecare ca loc între firme (0, cea mai slabă; 1, cea mai bună): profitul "
               "față de preț (E/P), averea netă față de preț (B/P), dividendul brut din ultimele 12 luni față de preț "
               "și cât a urcat prețul în ultimele 12 luni.",
               "De unde vin greutățile. Programul a luat fiecare firmă din cele 33 urmărite și fiecare sfârșit de lună "
               "din 2017–2026: cele patru locuri, așa cum se știau atunci, și ce a urmat în următoarele 6 luni. Apoi a "
               "căutat greutățile care explică cel mai bine care firme au urcat mai mult (o regresie liniară, metoda "
               "celor mai mici pătrate). S-au socotit o singură dată, pe 24.11.2026, și s-au înghețat "
               "(date/piata/bvb/model-f6.json): nu se mai schimbă, ca să nu le potrivim după rezultat. Cea mai mare "
               "greutate a ieșit la urcarea din ultimul an, apoi la dividend.",
               "Cum se socotește. Nota = un număr fix + fiecare greutate × locul firmei la cifra ei. Cifrele, cu socoteala întreagă, "
               "în exemplul de mai jos. Firmele se așază după notă: locul 1, nota cea mai mare.",
               "Cât de slab e. Nota poate merge doar de la numărul fix (ultima la toate patru) la numărul fix plus "
               "toate greutățile (prima la toate patru): cam de la 0,34 la 0,66. Un clasament care ar ghici perfect "
               "ar merge de la 0 la 1. Legătura învățată din trecut e slabă, iar cifrele modelului pe anii pe care a "
               "învățat nu se arată ca dovadă: acolo s-ar potrivi oricum.",
               "Față de F5. F5 întreabă numai „e ieftină?” (față de celelalte și față de ea însăși), cu greutăți egale "
               "puse de noi. F6 adaugă dividendul și urcarea prețului, cu greutăți puse de program. De aceea se "
               "contrazic uneori: o firmă ieftină al cărei preț a scăzut în ultimul an e sus la F5 și jos la F6 (PTR, "
               "pe 24.11.2026: F5 locul 4 în BET-NG, F6 ultimul).",
               "Unde apare. Pe fișa firmei, rândul F6 din „Forecasturile pe titlu”: locul între cele 33 de firme "
               "urmărite. Pe pagina „Forecast”, secțiunea „Pe grupuri”, și sub tabelele BET-XT, BET și BET-NG, în „Locul în grup”: "
               "locul în grup, între firmele care se pot vinde. De aceea aceeași firmă are pe fișă alt loc decât în "
               "grup.",
               "Cum îl folosești. O dată pe lună, la decizie, lângă F5. Când F5 și F6 pun aceeași firmă sus, două "
               "feluri diferite de a privi sunt de acord; când se contrazic, citește fișa ca să vezi de ce (o firmă "
               "ieftină care tot scade, sau una scumpă care tot urcă).",
               "Cum se judecă. Ca F5: la sfârșitul fiecărei luni, în jurnal, din 30.11.2026; după 6 și 12 luni, locurile "
               "se compară cu ce a urmat. Până la 24 de date judecate, „exercițiu, netestat”.")),
    Termen("p_locul", "locul după randament", "Locul după randament",
           "Al câtelea e titlul în analiza de seară, unde emisiunile Fidelis stau în ordine după randament, de la cel mai mare (locul 1).",
           "Arată dacă titlul tău e printre cele care plătesc mult sau puțin acum, față de celelalte emisiuni.",
           (portofoliu, "Locul după randament:"), tabel="portofoliu"),
)}

# Coloana din tabel → termenul.
_RAPORT = {t.titlu: t.cheie for t in TERMENI.values() if t.tabel == "toate"}



def cheie_raport(coloana: str) -> str | None:
    return _RAPORT.get(coloana)


def formula(t: Termen) -> str:
    """Rândul din legenda modulului; lipsa lui e o eroare, nu un manual tăcut."""
    if not t.formula:
        return ""
    modul, inceput = t.formula
    for x in modul.LEGENDA:
        if x.startswith(inceput):
            return x
    raise KeyError(f"{modul.__name__}.LEGENDA nu are rândul „{inceput}…”")


def sectiune(linii, n: int) -> list:
    """Liniile secțiunii „n.” din raportul unei emisiuni, cu rândurile ei de sub ea."""
    rez, in_ea = [], False
    for x in linii:
        if re.match(r"\d\. ", x):
            in_ea = x.startswith(f"{n}. ")
        elif not x:
            in_ea = False
        if in_ea:
            rez.append(x)
    return rez


# Coloanele din „Portofoliu”, cu grupul („Acum: profit net (lei)”): „profit net” apare în două grupuri.
_PORTOFOLIU = {"Emisiunea: simbol": "simbol", "Emisiunea: scadența": "scadenta", "Emisiunea: titluri": "p_titluri",
               "Cumpărarea: data": "p_data", "Cumpărarea: preț net (brut)": "p_net",
               "Cumpărarea: cost pe titlu (total)": "p_cost", "Cumpărarea: randament": "p_randament",
               "Acum: ultimul preț (când)": "p_ultimul", "Acum: evoluția": "p_evolutia", "Acum: profit net (lei)": "p_profit",
               "Acum: dobânda ta (lei)": "p_dobanda", "Acum: cuponul (referința)": "p_cupon",
               "Acum: break-even": "p_prag", "Ținta ta: prețul (profitul)": "p_tinta",
               "Ținta ta: randament (acum)": "p_y_tinta",
               "Ordinul tău de vânzare: titluri × preț": "p_ordin",
               "Ordinul tău de vânzare: profit net (lei)": "p_ordin_profit",
               "locul după randament": "p_locul"}


def cheie_portofoliu(coloana: str) -> str | None:
    return _PORTOFOLIU.get(coloana)


# --- Capitolele: metoda pe larg, nu o coloană (cererea autorului, 16.11.2026) ---

@dataclass(frozen=True)
class Sectiune:
    titlu: str
    ce_e: str
    de_ce: str
    la_ce: tuple            # ce cifre și informații, cu formula și sursa
    semnale: tuple          # ce e bine și ce e semnal de alarmă (repere, nu reguli)
    pe_tgn: tuple           # exemplul pe TGN, numai cifre cu sursa la vedere
    termeni: tuple = ()     # cheile din `TERMENI` explicate deja pe larg; capitolul trimite la ele
    pe_larg: tuple = ()     # blocuri (titlu, ((începutul, textul), …)): scorurile, fiecare criteriu pe larg (autorul,
                            # 16.11.2026: „ce e fiecare din cele 9 și de ce unele le bifează și altele nu”)
    acum: tuple = ()        # capitolul macro: cifrele de azi, fiecare cu sursa și data citirii (se refac după calendar)
    pentru_tine: tuple = () # capitolul macro: ce înseamnă pentru acțiunile BVB, pentru ETF-uri și pentru Fidelis
    grup: str = ""          # capitolul macro: grupul secțiunii (autorul, 16.11.2026: „dobânzi America și euro lângă”)
    pe_bvb: tuple = ()      # capitolul tehnic: ce a arătat proba pe BVB pe familia aceasta (planul tehnic, pasul 5)


@dataclass(frozen=True)
class Capitol:
    cheie: str
    titlu: str
    intro: tuple
    sectiuni: tuple
    incheiere: tuple = ()
    sinteza: tuple = ()     # capitolul macro: sinteza de la început, înaintea scorului (`macro_scor`)


# Scorurile de calitate, pe larg (secțiunile 2 și 6 ale capitolului)
PIOTROSKI = (
    "Scorul Piotroski (F-score), pe larg",
    (("Ce e", "nouă întrebări cu răspuns da sau nu despre sănătatea firmei, puse pe situațiile financiare din ultimii doi "
      "ani (după Joseph Piotroski, 2000). Fiecare „da” valorează un punct, deci scorul e între 0 și 9. Nu spune cât "
      "valorează firma, ci dacă se întărește sau slăbește de la un an la altul."),
     ("Cum se citește", "8–9: firma se întărește pe aproape toate fronturile; 0–2: slăbește. Piotroski l-a folosit ca să "
      "despartă, printre acțiunile ieftine, pe cele care se redresează de cele care se scufundă. Pragurile vin din "
      "studiul lui pe bursa americană: exercițiu, netestat pe BVB. Criteriile sunt în trei grupe: profitul (1–4), "
      "datoria și lichiditatea (5–7), eficiența (8–9)."),
     ("1. Profitul e pozitiv", "profitul net împărțit la activele de la începutul anului (rentabilitatea activelor, "
      "ROA). Punct dacă e peste zero: firma câștigă ceva din tot ce are."),
     ("2. Activitatea aduce bani", "numerarul net din exploatare (din situația fluxurilor de trezorerie). Punct dacă e "
      "peste zero: activitatea de bază aduce bani, nu doar profit pe hârtie."),
     ("3. Profitul pe active crește", "ROA din anul acesta față de anul trecut. Punct dacă a crescut: firma scoate mai "
      "mult profit din fiecare leu de active."),
     ("4. Banii sunt mai mulți decât profitul", "punct dacă numerarul din exploatare depășește profitul net: profitul e "
      "acoperit de bani, nu stă în socoteli contabile (acumulări, accruals)."),
     ("5. Datoria pe termen lung scade", "creditele pe termen lung împărțite la activele totale, anul acesta față de "
      "anul trecut. Punct dacă raportul a scăzut: firma depinde mai puțin de împrumuturi."),
     ("6. Lichiditatea crește", "rata lichidității curente = activele circulante (bani, stocuri, creanțe) / datoriile "
      "de plătit în mai puțin de un an. Punct dacă a crescut: firma își plătește mai ușor datoriile apropiate."),
     ("7. Nicio acțiune nouă", "punct dacă numărul de acțiuni n-a crescut în ultimul an: firma n-a cerut bani noi de la "
      "acționari și n-a împărțit profitul la mai mulți."),
     ("8. Marja crește", "profitul brut (vânzările minus costul lor direct) împărțit la vânzări, anul acesta față de "
      "anul trecut. Punct dacă a crescut: firma câștigă mai mult pe fiecare leu vândut. La firmele fără „cost al "
      "vânzărilor” (transport, utilități) se folosește marja din exploatare, iar adaptarea se scrie lângă scor."),
     ("9. Activele lucrează mai mult", "vânzările împărțite la activele de la începutul anului (rotația activelor). "
      "Punct dacă a crescut: firma vinde mai mult cu aceleași active.")))

BENEISH = (
    "Scorul Beneish (M-score), pe larg",
    (("Ce e", "un scor care estimează cât de probabil e ca o firmă să-și fi umflat profitul în socoteli (după Messod "
      "Beneish, 1999). Se calculează din opt rapoarte între anul acesta și anul trecut; fiecare prinde un obicei tipic "
      "al firmelor care și-au cosmetizat cifrele, iar formula le cântărește cu ponderile găsite de Beneish pe firme "
      "americane prinse cu fraude contabile."),
     ("Cum se citește", "M = −4,84 + 0,920·DSRI + 0,528·GMI + 0,404·AQI + 0,892·SGI + 0,115·DEPI − 0,172·SGAI + "
      "4,679·TATA − 0,327·LVGI. Sub −1,78: fără semnal. Peste −1,78: semnal de cosmetizare, de căutat în notele "
      "raportului. Nu e o dovadă, e un filtru: o firmă care crește repede iese mai sus fără nicio vină. Un raport "
      "egal cu 1 înseamnă „la fel ca anul trecut”. Exercițiu, netestat pe BVB."),
     ("DSRI, creanțele față de vânzări", "(creanțe / vânzări) anul acesta, împărțit la același raport de anul trecut. "
      "Peste 1: clienții datorează mai mult pe fiecare leu vândut; uneori, semn că vânzări au fost înregistrate "
      "înainte să fie sigure."),
     ("GMI, marja", "marja brută de anul trecut împărțită la cea de anul acesta. Peste 1: marja a scăzut; o firmă cu "
      "afacerea în slăbire are mai multă tentație să-și umfle cifrele."),
     ("AQI, calitatea activelor", "partea activelor care nu sunt nici circulante, nici mijloace fixe (cheltuieli "
      "trecute în active, active greu de verificat), anul acesta față de anul trecut. Peste 1: firma trece mai multe "
      "cheltuieli în active, ca să nu le vadă profitul."),
     ("SGI, creșterea vânzărilor", "vânzările de anul acesta / cele de anul trecut. Creșterea nu e vină, dar firmele "
      "care cresc repede au presiune să țină ritmul și în cifre."),
     ("DEPI, amortizarea", "rata amortizării de anul trecut / cea de anul acesta. Peste 1: firma își amortizează "
      "activele mai încet, ceea ce mută cheltuieli în viitor și crește profitul de acum."),
     ("SGAI, cheltuielile generale", "(cheltuieli generale și de vânzare / vânzări) anul acesta față de anul trecut. "
      "Peste 1: cheltuielile generale cresc mai repede decât vânzările. Când firma nu le arată separat, se pune 1 "
      "(neutru) și se scrie lângă scor."),
     ("LVGI, îndatorarea", "(datorii / active) anul acesta față de anul trecut. Peste 1: îndatorarea crește; firmele "
      "aproape de limitele din contractele de credit au motiv să-și arate cifre mai bune."),
     ("TATA, profitul fără bani", "(profitul net − numerarul din exploatare) / activele totale. Peste zero: profitul e "
      "mai mare decât banii intrați, iar partea neacoperită de bani e cea mai ușor de umflat. Are ponderea cea mai "
      "mare din formulă.")))

ALTMAN = (
    "Scorul Altman (Z″), pe larg",
    (("Ce e", "un scor care estimează riscul de faliment în următorii doi ani (după Edward Altman, 1968). Varianta Z″ "
      "(1995) e pentru firmele care nu sunt fabrici și pentru piețele emergente și folosește patru rapoarte."),
     ("Cum se citește", "Z″ = 6,56·X1 + 3,26·X2 + 6,72·X3 + 1,05·X4. Peste 2,6: zona sigură; între 1,1 și 2,6: zona gri; "
      "sub 1,1: zona de risc. La firmele reglementate și la cele de stat iese de obicei jos fără ca firma să fie în "
      "pericol, fiindcă veniturile lor sunt garantate de tarif: se citește lângă ratingul de credit. Exercițiu, "
      "netestat pe BVB."),
     ("X1, capitalul de lucru / activele", "(activele circulante − datoriile de plătit în mai puțin de un an) / activele "
      "totale: cât „aer” are firma pentru plățile apropiate."),
     ("X2, profitul păstrat / activele", "rezultatul reportat (profitul din anii trecuți, nedistribuit) / activele "
      "totale: cât din avere și-a construit firma din propriul profit."),
     ("X3, profitul operațional / activele", "profitul din exploatare / activele totale: cât câștigă activele, înainte "
      "de dobânzi și impozit."),
     ("X4, capitalurile proprii / datoriile", "capitalurile proprii / totalul datoriilor: cât din firmă e al "
      "acționarilor, față de cât e al creditorilor.")))


FUNDAMENTALA = Capitol(
    "fundamentala", "Analiza fundamentală",
    ("Analiza fundamentală răspunde la o singură întrebare: ce valoare are firma și cât plătești pentru ea, dacă "
     "cumperi acum o acțiune (o bucată din firmă). Se uită la afacere, nu la grafic: de unde vin banii, cât profit "
     "rămâne, cât e de adevărat profitul, încotro merge firma, cât datorează și ce primești ca acționar. Graficul și "
     "mișcarea prețului sunt treaba analizei tehnice, alt capitol.",
     "Secțiunile sunt în ordinea importanței: cea de sus schimbă cel mai mult decizia. Fiecare spune ce e, de ce ne "
     "uităm, la ce cifre ne uităm (cu formula și sursa), ce e bine și ce e semnal de alarmă. Exemplele pe o firmă "
     "stau pe pagina firmei, în analiza ei; Manualul rămâne general.",
     "Ce s-a văzut pe trecut, la BVB (numai descriere): dintre rândurile scorului care se pot reface pe anii trecuți, "
     "cel mai limpede semn a fost P/BV-ul (prețul față de averea netă) sub mediana proprie a firmei: în 12 luni, "
     "treimea cea mai ieftină a câștigat cu 10,8 puncte procentuale mai mult decât cea mai scumpă (secțiunea 7, „Prețul "
     "față de ce primești”). Profitul față de preț (E/P) a mers tot în sensul regulii, mai slab; rentabilitatea "
     "capitalului (ROE), invers. Ponderile scorului nu se schimbă după asta: se judecă numai înainte, prin forecast.",
     "Pragurile de la „ce e bine” sunt repere ale meseriei, nu reguli testate pe BVB: tot ce iese de aici e "
     "„exercițiu, netestat” până trece testul pe istoric (forecastul făcut atunci, comparat cu ce s-a întâmplat).",
     "Ce avem în plus față de bvb.ro și brokerul: baza de active reglementate la firmele reglementate, calitatea "
     "profitului (cu scorurile Piotroski, Altman și Beneish), bugetul față de realizat, planul de afaceri cu "
     "promisiunile verificate, datoria față de profitul operațional, comparația cu firme reglementate la fel, regulile "
     "statului pentru dividende, tranzacțiile cu părțile afiliate și ale conducerii, opinia auditorului."),
    (
        Sectiune(
            "Ce face firma și de unde vin banii",
            "Modelul de afaceri (business model): ce vinde firma, cui, la ce preț și cine hotărăște prețul. E temelia: "
            "fiecare cifră de mai jos se citește prin el.",
            "Aceeași cifră spune lucruri diferite la firme diferite. Un profit care crește e o veste bună la o firmă "
            "care vinde pe piață, dar la o firmă cu preț stabilit de stat poate fi doar un tarif aprobat o singură "
            "dată. Fără modelul de afaceri nu știi ce poate merge prost și ce poate merge bine.",
            ("veniturile pe activități (segmentele din raportul anual): de unde vine fiecare leu",
             "cine stabilește prețul: piața, un contract pe termen lung sau un regulator (la energie, ANRE)",
             "la o firmă reglementată: baza de active reglementate (BAR, valoarea investițiilor recunoscute de "
             "regulator), rata reglementată a rentabilității (cât profit îi dă regulatorul pe un leu investit), "
             "perioada de reglementare și venitul aprobat; profitul reglementat ≈ BAR × rata reglementată",
             "clienții mari și concurența: depinde firma de câțiva clienți? are monopol?",
             "grupul: filialele, ce face fiecare, cât deține firma-mamă din ele",
             "sursele: raportul anual (descrierea activității, segmentele), pagina „Emitent” de pe bvb.ro, deciziile "
             "regulatorului"),
            ("bine: venituri previzibile (contracte lungi, tarif reglementat cu reguli clare), mai multe surse de bani",
             "alarmă: un singur client sau un singur produs, prețul hotărât politic fără reguli scrise, o activitate "
             "nouă care nu se vede în cifre"),
            ()),
        Sectiune(
            "Profitul: cât, încotro merge și cât e de adevărat",
            "Profitul net (ce rămâne după toate cheltuielile și impozitul), urmărit pe ani, la zi pe ultimele 12 luni, "
            "și verificat: cât din el e bani încasați și cât e o socoteală contabilă sau o întâmplare de un an.",
            "Din profit se plătesc dividendele și din el se socotește P/E-ul. Un profit umflat o dată face firma să "
            "pară ieftină; un profit care scade an de an face un preț mic să fie o capcană.",
            ("profitul net pe 12 luni la zi = anul trecut + perioada de anul acesta − aceeași perioadă de anul trecut "
             "(partea acționarilor companiei-mamă, din ultimul raport)",
             "evoluția pe 5–10 ani: crește, scade, sare?",
             "câștigurile o singură dată (vânzări de active, reevaluări, procese câștigate) și cele fără bani "
             "încasați: scăzute din profit, ca să rămână profitul care se repetă",
             "calitatea profitului = numerarul din exploatare / profitul net: peste 1, profitul e bani; mult sub 1, "
             "profitul stă în creanțe sau în socoteli",
             "scorurile standard de calitate, calculabile din situațiile financiare: Piotroski (9 semne de sănătate, "
             "0–9), Beneish (8 rapoarte care prind cosmetizarea profitului)",
             "opinia auditorului: fără rezerve, cu rezerve sau imposibilitatea exprimării; și „aspectele-cheie de "
             "audit”, ce a verificat el mai atent",
             "sursele: rapoartele anuale, semestriale și trimestriale ale firmei; formularele MF de pe bvb.ro "
             "(compania singură)"),
            ("bine: profit care crește constant, numerar din exploatare cel puțin cât profitul, opinie fără rezerve",
             "alarmă: profit care sare de la un an la altul, câștiguri mari fără bani, numerar mult sub profit mai "
             "mulți ani la rând, creanțe care cresc mai repede decât veniturile, opinie cu rezerve"),
            (),
            ("pp_pe",),
            (PIOTROSKI, BENEISH)),
        Sectiune(
            "Privirea înainte: ce se așteaptă în cifre",
            "Analizele de evoluție pentru viitor: profitul pe care îl așteaptă firma (bugetul aprobat de acționari) și "
            "cel pe care îl așteaptă analiștii, transformate în P/E anticipat (P/E FWD).",
            "Prețul unei acțiuni se mișcă după ce se așteaptă, nu după ce a fost. De aceea vine imediat după cifrele "
            "trecute. Nu e mai sus fiindcă o așteptare se crede numai cât s-a nimerit în anii dinainte.",
            ("P/E FWD = capitalizarea / profitul bugetat pe anul în curs (bugetul de venituri și cheltuieli, aprobat "
             "de adunarea acționarilor)",
             "bugetul față de realizat, pe anii trecuți: cât a nimerit firma; o firmă care își depășește mereu bugetul "
             "îl face prudent, una care rămâne sub el, optimist",
             "estimările analiștilor (profitul și dividendul așteptate, prețul-țintă): firma publică lista analiștilor "
             "care o urmăresc, iar rapoartele lor ajung la clienții brokerilor; prognozele agenției de rating (numerarul "
             "liber, îndatorarea) sunt în comunicatul ratingului",
             "ce schimbă așteptarea: tarifele noi, investițiile care intră în funcțiune, contractele noi"),
            ("bine: P/E FWD sub P/E-ul de azi (profitul așteptat crește), bugete nimerite în anii trecuți",
             "alarmă: P/E FWD mult peste P/E-ul de azi (profitul așteptat scade), bugete ratate an de an, estimări "
             "care se schimbă des"),
            (),
            ("pp_pe_fwd", "pp_pe")),
        Sectiune(
            "Încotro merge firma: planul de afaceri",
            "Strategia firmei: ce construiește, ce piețe noi caută, ce cumpără, ce spune conducerea despre anii care "
            "vin. Aici intră partea subiectivă, deci fiecare informație poartă felul ei: fapt (cifră publicată), "
            "angajament (contract semnat, hotărâre a acționarilor, finanțare aprobată) sau intenție (memorandum, "
            "declarație, plan neaprobat).",
            "Cifrele de azi spun ce a fost; planul spune ce poate fi. O firmă cu profit bun și fără plan se oprește; "
            "una cu plan mare se poate îndatora pentru el. Promisiunile se judecă prin trecut: cât s-a realizat din "
            "planurile de acum 3–5 ani.",
            ("planul de dezvoltare sau strategia publicată, cu investițiile pe ani și sursele de bani",
             "la firmele de stat: planul de administrare, cu indicatorii-țintă ai conducerii, și cât s-au atins",
             "proiectele noi, fiecare cu felul ei: în funcțiune, în construcție, finanțat, aprobat, doar anunțat; în "
             "planurile europene de rețea, stadiul are nume: FID (decizia finală de investiție, luată: angajament), "
             "„A non-FID” (proiect avansat, fără decizia finală) și „LA non-FID” (mai puțin avansat: intenție); "
             "termenul ține de stadiul proiectului, nu de ce transportă (gaze sau hidrogen)",
             "achizițiile și filialele noi; piețele noi",
             "ce spune conducerea la prezentarea rezultatelor (teleconferințele din calendarul bvb.ro)",
             "planul realizat față de cel anunțat, pe anii trecuți",
             "sursele: rapoartele anuale (strategia), știrile de pe bvb.ro (memorandumuri, contracte, hotărâri AGA), "
             "deciziile regulatorului"),
            ("bine: investiții aprobate și finanțate, planuri vechi realizate, proiecte care măresc baza de active "
             "recunoscută (la firmele reglementate, investiția de azi e profitul de mâine)",
             "alarmă: multe memorandumuri și puține contracte, planuri vechi nerealizate, proiecte fără finanțare, "
             "direcții noi fără legătură cu afacerea de bază"),
            ()),
        Sectiune(
            "Banii care intră și ies cu adevărat",
            "Fluxul de numerar (cash flow): banii încasați și plătiți efectiv, nu socoteala contabilă. Trei părți: din "
            "activitatea de bază (exploatare), din investiții și din finanțare (credite, dividende).",
            "Profitul e o socoteală; numerarul e fapt. Din numerar se plătesc dividendele, ratele și investițiile. O "
            "firmă poate avea profit și să nu aibă bani.",
            ("numerarul din exploatare, pe ani, față de profitul net",
             "investițiile (cheltuielile de capital, capex) față de amortizare: întreține firma ce are sau construiește",
             "numerarul liber (free cash flow) = numerarul din exploatare − investițiile: ce rămâne pentru dividende și "
             "datorii; la scor, al companiei singure, după banii puși în filiale și asociați",
             "dividendele plătite față de numerarul liber: vin din bani câștigați sau din credite?",
             "sursele: situația fluxurilor de trezorerie din rapoartele firmei"),
            ("bine: numerar liber pozitiv, care acoperă dividendele",
             "alarmă: numerar liber negativ ani la rând cu dividende plătite (dividende din datorii), numerar din "
             "exploatare care scade cu profitul pe loc"),
            ()),
        Sectiune(
            "Datoriile",
            "Cât datorează firma și dacă poate duce datoria: cât, față de ce are, față de ce câștigă, când trebuie "
            "plătită și în ce monedă.",
            "Datoria mare face firma fragilă: o dobândă care crește sau un an slab pot opri dividendele sau pot cere "
            "bani noi de la acționari. Datoria nu e rea în sine: la o firmă reglementată, investițiile făcute cu "
            "credit pot intra în baza de active și aduce profit.",
            ("gradul de îndatorare (D/E) = datoriile / capitalurile proprii",
             "datoriile nete / EBITDA = (creditele − numerarul) / profitul operațional înainte de amortizare: în câți "
             "ani s-ar plăti datoria din activitate",
             "acoperirea dobânzilor = profitul operațional / dobânzile plătite",
             "scadențele (cât vine de plătit în anul următor) și moneda datoriilor (în euro: riscul de curs)",
             "scorul Altman (riscul de faliment; varianta Z″, din 4 rapoarte, pentru firmele care nu sunt fabrici)",
             "ratingul de credit (Fitch, S&P, Moody's), la toate firmele care au unul (regula autorului, 16.11.2026): "
             "nota, perspectiva și motivele agenției, cu prognozele ei; e judecata unui analist de credit care vede "
             "cifre pe care firma nu le publică",
             "sursele: bilanțul, notele despre împrumuturi din rapoartele firmei; formularul 10 MF (bvb.ro)"),
            ("bine (repere): datoriile nete / EBITDA sub 2–3, dobânzile acoperite de peste 5 ori, scadențe "
             "eșalonate",
             "alarmă: datoria crește mai repede decât profitul, scadențe mari adunate într-un an, credite în valută "
             "fără venituri în valută"),
            (),
            ("pp_de",),
            (ALTMAN,)),
        Sectiune(
            "Prețul față de ce primești",
            "Evaluarea: cât plătești pe un leu de profit, pe un leu de avere a firmei, pe un leu de profit operațional; "
            "comparat cu trecutul firmei, cu firme asemănătoare și cu ce îți dau titlurile de stat.",
            "O firmă bună cumpărată prea scump e o investiție proastă. Aici se vede dacă prețul de azi lasă loc de "
            "câștig.",
            ("P/BV (price-to-book) = capitalizarea / capitalurile proprii, comparat cu mediana proprie a firmei pe 10 "
             "ani. Pe trecut, la BVB, cel mai limpede semn dintre rândurile scorului măsurate: titlurile cu P/BV-ul cel "
             "mai mic față de mediana lor au câștigat în 12 luni cu 10,8 puncte procentuale mai mult decât cele mai "
             "scumpe (o treime față de alta; corelația de rang 0,25; 52 de luni din 66 pe plus; 2018–2026, compania "
             "singură, din formularele MF). Numai descriere, pe o singură perioadă de piață: ponderea rândului nu se "
             "schimbă, iar semnul se judecă înainte, prin forecastul F1 (un document de lucru privat, "
             "pasul 4)",
             "P/E = capitalizarea / profitul pe 12 luni; inversul lui, E/P (randamentul profitului, earnings yield) = "
             "profitul / capitalizarea, se compară direct cu dobânda titlurilor de stat (diferența dintre ele, yield "
             "gap); pe trecut, tot în sensul regulii, mai slab decât P/BV (corelația de rang 0,10, la 12 luni)",
             "EV/EBITDA = (capitalizarea + datoriile nete) / EBITDA: ține cont și de datorie, de aceea compară mai "
             "corect firme îndatorate diferit",
             "comparațiile: cu media firmei pe 5–10 ani, cu firme din același sector (la BVB și, pentru firmele "
             "reglementate, cu transportatorii de gaze din Europa: Snam, Enagás), cu titlurile de stat",
             "prețul obișnuit (valoarea corectă, etapa G, pasul 4): prețul la care firma ar avea azi P/E-ul, apoi "
             "P/BV-ul ei obișnuit = prețul de azi × mediana pe 10 ani / raportul de azi; la P/E, numai anii cu profit; "
             "pe firmele cu cel puțin 5 ani. Peste 0% față de azi înseamnă că azi e mai ieftină decât de obicei. Pe "
             "fișă și pe „Forecast”, „Pe grupuri”. Nu e o prognoză: spune unde ar fi prețul dacă firma s-ar vinde "
             "iar ca de obicei, nu că o va face",
             "diluarea: acțiunile noi (majorări de capital) împart aceeași firmă la mai mulți",
             "sursele: capitalizarea și indicatorii bvb.ro; raportul nostru la zi; Brokerul pentru EV/EBITDA"),
            ("bine: indicatori sub media proprie și a sectorului, fără o cauză care să explice reducerea; randamentul "
             "profitului peste dobânda fără risc",
             "alarmă: indicatori la maximul istoric fără creștere de profit care să-i susțină; randamentul profitului "
             "mult sub titlurile de stat"),
            (),
            ("pp_pe", "pp_pbv")),
        Sectiune(
            "Dividendele",
            "Partea din profit pe care firma o plătește acționarilor, pe acțiune; randamentul dividendului = "
            "dividendul / prețul.",
            "Dividendul e partea sigură a câștigului dintr-o acțiune ținută: vine în bani, nu depinde de prețul de "
            "vânzare. La firmele de stat, decizia e mai mult a statului decât a firmei.",
            ("dividendul pe acțiune și randamentul lui, pe ani",
             "partea distribuită (payout) = dividendele / profitul anului",
             "dacă dividendul vine din numerar liber sau din datorii (secțiunea „Banii care intră și ies”)",
             "regula statului pentru firmele lui: O.G. 64/2001 cere cel puțin 50% din profitul rămas după rezerve "
             "(politica de dividende a firmei, care o citează); statul, ca acționar majoritar, poate vota mai mult",
             "data de înregistrare (ex-date): după ea, acțiunea nu mai are dreptul la dividend și prețul scade de obicei "
             "cu el",
             "sursele: hotărârile AGA, bvb.ro „Info dividend”"),
            ("bine: dividend constant sau în creștere, acoperit de numerarul liber",
             "alarmă: dividend plătit din credite, partea distribuită peste 100% din profit ani la rând, dividend "
             "decis politic peste puterea firmei"),
            (),
            ("pp_dy",)),
        Sectiune(
            "Rentabilitatea",
            "Cât profit face firma din banii puși de acționari (ROE) și din fiecare leu vândut (marjele).",
            "O rentabilitate mare și stabilă arată o afacere bună; una în scădere arată că firma pierde puterea de a "
            "câștiga. Arată și dacă investițiile noi aduc mai mult decât costă.",
            ("ROE = profitul net / capitalurile proprii; desfăcut (DuPont) în marjă × viteza activelor × îndatorare, ca "
             "să se vadă de unde vine",
             "marja operațională și marja netă = profitul / veniturile",
             "la firmele reglementate: rentabilitatea realizată față de rata reglementată",
             "sursele: rapoartele firmei; formularele MF"),
            ("bine: ROE stabil peste costul banilor (peste dobânda titlurilor de stat), marje stabile",
             "alarmă: ROE crescut numai din datorie, marje care scad an de an"),
            ()),
        Sectiune(
            "Cine conduce și cine decide",
            "Acționariatul (cine deține firma) și guvernanța (cum e condusă): acționarul majoritar, conducerea, "
            "tranzacțiile firmei cu cei apropiați de ea.",
            "Acționarul majoritar poate decide pentru interesul lui, nu al celorlalți: dividende mari când are nevoie "
            "de bani, prețuri mici impuse, numiri politice. Ce fac cei care cunosc firma din interior e un semnal.",
            ("structura acționariatului și schimbările ei (notificările de trecere a pragurilor de 5%, bvb.ro)",
             "tranzacțiile conducerii (insiderii): notificările lor („art. 19”) de pe bvb.ro, citite de aplicație pe "
             "cele 33 de firme; pe fișă, „Conducerea, în ultimele 12 luni” (cumpărări, vânzări, netul), iar rândul 32 "
             "al scorului se ia de aici (din 24.11.2026)",
             "tranzacțiile cu părțile afiliate (rapoartele „art. 234” de pe bvb.ro): contracte cu firme legate de "
             "acționari sau de conducere",
             "stabilitatea conducerii (directori interimari, schimbări dese), planul de administrare",
             "free float-ul (partea liberă la tranzacționare, în afara acționarului majoritar) și, din el, cât e la "
             "persoanele fizice: partea care circulă de obicei pe bursă, fiindcă fondurile și firmele țin pachete mari, "
             "pe care le mută rar; se pune lângă cât se tranzacționează într-o ședință obișnuită; la toate firmele, "
             "mai ales la cele mici (regula autorului, 16.11.2026); sursa: structura acționariatului de la "
             "Depozitarul Central, din rapoartele firmei sau de pe bvb.ro"),
            ("bine: conducere stabilă, numită pe criterii publice; conducerea cumpără acțiuni; tranzacții cu afiliații "
             "mici și la preț de piață",
             "pe BVB, „conducerea cumpără” n-a trecut proba pe trecut (C1, 24.11.2026): în lunile cu cumpărări nete, "
             "acțiunea a mers peste bursă (BET-TR) în 60 de ședințe în 41 din 100 de cazuri (39 de cazuri, 12 firme), "
             "față de 38 într-o zi oarecare a acelorași firme; diferența, cât dă norocul aproape în jumătate din "
             "trageri. Rămâne informație; C1 se judecă numai înainte, în jurnal (un document de lucru privat, "
             "„Proba C1 pe trecut”)",
             "alarmă: conducere schimbată des, interimari; tranzacții mari cu afiliații; acționarul majoritar care "
             "scoate bani din firmă peste puterea ei",
             "alarmă, la firmele mici: free float mic sau ținut aproape tot de câteva fonduri; puțin la persoanele "
             "fizice înseamnă ședințe subțiri, în care o poziție mică se vinde greu, iar vânzarea unui fond mișcă "
             "prețul"),
            ()),
        Sectiune(
            "Riscurile",
            "Tot ce poate strica judecata de mai sus, pe o singură listă, fiecare cu cât de probabil e și cât ar costa.",
            "Analiza de până aici spune ce se întâmplă dacă merge cum se așteaptă. Riscurile spun ce se întâmplă "
            "dacă nu merge, și dacă prețul de azi ține cont de asta.",
            ("reglementarea: schimbări de tarif, de rată reglementată, de reguli",
             "politicul: taxe speciale, plafonări, dividende cerute peste puterea firmei",
             "proiectele mari: întârzieri, costuri peste buget, finanțare",
             "piața și macroeconomia: dobânzile (cresc costul datoriei și scad valoarea acțiunilor), cursul euro, "
             "cererea",
             "lichiditatea acțiunii: cât de ușor vinzi fără să miști prețul",
             "procesele și litigiile din notele raportului; ce a semnalat auditorul"),
            ("bine: riscuri cunoscute, descrise de firmă, cu prețul de azi care lasă loc pentru ele",
             "alarmă: un risc mare nepomenit de firmă; mai multe riscuri care lovesc în același timp"),
            ()),
    ),
    ("Cum se folosește: analiza unei firme urmează secțiunile în ordine; o alarmă sus (modelul de afaceri, profitul) "
     "cântărește mai mult decât un indicator bun jos. Analiza fiecărei firme, cu cifrele și sursele ei, stă pe "
     "pagina firmei; abia apoi analiza tehnică și forecastul.",
     "Istoria firmei (etapa G, pasul 1; pe fișă, „Istoria firmei”): la fiecare fel de întâmplare din trecutul firmei "
     "(rezultate peste sau sub anul trecut, dividend tăiat sau mărit, o cădere mare într-o lună și altele), de câte ori "
     "s-a întâmplat și ce a urmat după 20 și 60 de ședințe, cu numărul cazurilor la vedere, lângă o zi oarecare a "
     "aceleiași firme. Numai informație: pe atât de puține cazuri, multe diferențe ies și din noroc, iar pagina spune "
     "câte.",))

# --- Capitolul macro (cererea autorului, 16.11.2026; propunerea și observațiile lui:
# un document de lucru privat). „România acum” se reface o dată pe trimestru, în săptămâna
# de după Raportul BNR asupra inflației, și la evenimente; ediția de față: 16.11.2026. ---

_ACTIUNI, _ETF, _FIDELIS = "Acțiunile de la BVB: ", "ETF-urile: ", "Fidelis: "

MACRO = Capitol(
    "macro", "Analiza macroeconomică pentru România",
    ("Analiza macroeconomică se uită la țară și la lumea din jur, nu la o firmă: prețul banilor (dobânzile), "
     "prețurile (inflația), banii statului, cât de sigură e văzută România, cursul leului, piața americană, energia, "
     "unde fug banii la frică, creșterea economiei, banii europeni, statutul pieței și Europa. Toate firmele trăiesc în "
     "aceeași țară, de aceea capitolul stă înaintea analizei fundamentale: întâi țara, apoi firma.",
     "Fiecare secțiune spune ce e, de ce ne uităm, la ce cifre (cu sursa), cum e România acum (cifra, sursa și ziua "
     "citirii), ce e bine și ce e semnal de alarmă, apoi ce înseamnă pentru tine, pe trei rânduri: acțiunile de la BVB, "
     "ETF-urile și Fidelis. La început stau sinteza și scorul macro, acum și pe trimestrele următoare. Secțiunile sunt "
     "în cinci grupuri, în ordinea importanței: prețul banilor (dobânzile din România, din zona euro și din SUA, "
     "inflația), statul, economia și leul, lumea și piețele, bursa de la București.",
     "Legăturile de aici sunt descriptive: spun ce se mișcă de obicei și în ce sens, nu „cumpără când”. Macro ca semnal "
     "de cumpărare e încă deschis în v2 și se judecă prin măsurătoarea factor cu factor; până atunci, tot ce iese de "
     "aici e „exercițiu, netestat”.",
     "Cât de des se reface: cifrele („România acum”), o dată pe trimestru, în săptămâna de după Raportul BNR asupra "
     "inflației (februarie, mai, august, noiembrie), și imediat la un eveniment (o dobândă schimbată la BNR, Fed sau "
     "BCE, un rating, măsuri fiscale, un guvern nou, un salt la petrol sau gaze, decizia OCDE, o schimbare FTSE sau "
     "MSCI); textul metodei, o dată pe an, în ianuarie, după legea bugetului. Ediția de față: 19 noiembrie 2026, după "
     "Raportul asupra inflației aprobat de BNR pe 12 noiembrie, cu cifrele BNR citite pe bnr.ro și cele de piață din "
     "seriile aduse seara; cea dinainte, 16 noiembrie 2026. Cifrele scorului de acum se citesc singure în fiecare "
     "seară; data și termenul fiecăreia, pe pagina Analize → Macro.",
     "Sursele: oficiale, unde există (BNR, INS, Ministerul Finanțelor, Eurostat, Fed, BCE, EIA prin FRED, bvb.ro); "
     "unde cifra vine din presă sau dintr-o sursă secundară, scrie lângă ea. Trading Economics "
     "(tradingeconomics.com/romania) e lista de control și a doua verificare, iar prognozele lui, o a doua părere, "
     "marcată ca atare."),
    (
        Sectiune(
            "Dobânzile din România",
            "Dobânda e prețul banilor: cât plătești ca să împrumuți și cât primești ca să dai cu împrumut. Banca "
            "Națională (BNR) fixează dobânda ei de referință (rata dobânzii de politică monetară); de la ea pornesc "
            "dobânzile dintre bănci (ROBOR), ale creditelor (IRCC) și cele la care se împrumută statul, inclusiv prin "
            "Fidelis.",
            "Dobânda mișcă deodată și acțiunile, și titlurile de stat. Când dobânzile cresc, banii fără risc aduc mai "
            "mult, deci o acțiune trebuie să fie mai ieftină ca să merite; când scad, acțiunile devin mai atractive, "
            "iar dobânzile Fidelis noi coboară.",
            ("dobânda de politică monetară, facilitatea de creditare și cea de depozit (bnr.ro, „Ratele dobânzilor "
             "BNR”); ședințele BNR, cu calendarul anunțat la începutul anului",
             "ROBOR la 3 luni (dobânda la care își împrumută băncile bani între ele pe 3 luni; după el se socotesc "
             "creditele în lei de dinainte de mai 2019) și IRCC (indicele creditelor în lei date persoanelor din mai "
             "2019 încoace: media dobânzilor dintre bănci din trimestrul de acum două trimestre), pe bnr.ro; media "
             "lunară a ROBOR, și la Eurostat",
             "randamentul titlurilor de stat pe 10 ani: dobânda cerută de piață statului pe termen lung, reperul "
             "„fără risc” din evaluarea unei acțiuni",
             "dobânda reală = dobânda − inflația: arată dacă banii ținuți la dobândă câștigă sau pierd putere de "
             "cumpărare",
             "curba dobânzilor = randamentul pe 10 ani − dobânda pe 3 luni (în puncte procentuale); de obicei pozitivă, "
             "fiindcă banii dați pe mult timp cer mai mult. Inversată (negativă): piața așteaptă dobânzi mai mici, de "
             "obicei pentru că așteaptă o economie mai slabă. În SUA (10 ani − 3 luni, titlurile de stat americane), "
             "s-a inversat înaintea tuturor celor 10 recesiuni din 1955 încoace, cu 1–2 ani înainte (Fed San Francisco, "
             "„Information in the Yield Curve about Future Recessions”, 2018); pentru bursă și pentru România, legătura "
             "nu e măsurată. La noi, pe 3 luni se ia ROBOR (dobânda dintre bănci), fiindcă statul nu are o serie lunară "
             "publică pe 3 luni (cererea autorului, 17.11.2026, mutată aici din analiza tehnică)",
             "prognozele: Raportul BNR asupra inflației; ca a doua părere, Trading Economics"),
            ("bine: dobânzi care scad pentru că scade inflația; dobânda reală pozitivă, dar mică",
             "alarmă: randamentul pe 10 ani urcă fără ca BNR să schimbe dobânda (piața cere mai mult statului, de "
             "obicei din cauza deficitului sau a politicii); dobânda reală mult negativă, timp îndelungat",
             "alarmă: curba dobânzilor inversată (în SUA sau la noi), mai ales luni la rând: semn vechi al unei "
             "recesiuni la 1–2 ani; o inversare nu spune când și nici cât scade bursa"),
            (),
            acum=("dobânda BNR: 6,50% din 8.08.2024, menținută și pe 12.11.2026; facilitatea de creditare (Lombard) "
                  "7,50%, cea de depozit 5,50% (BNR, comunicatul din 12.11.2026, citit pe bnr.ro 19.11.2026); ședințele"
                  " următoare: 19.01.2027 și 17.02.2027, a doua cu Raportul asupra inflației (prezentarea "
                  "guvernatorului, 16.11.2026)",
                  "dobânda reală: 6,50% (dobânda BNR, 19.11.2026) − 6,94% (inflația anuală, octombrie 2026 față de "
                  "octombrie 2025) ≈ −0,4 puncte: banii la dobânda BNR pierd puțin din putere (calculul nostru, pe "
                  "cifra de mai sus și pe cea din [[#s2|secțiunea 2, Inflația]])",
                  "randamentul titlurilor de stat pe 10 ani, media lunii: 6,72% în decembrie 2025, 6,71% în septembrie "
                  "2026, 6,77% în octombrie 2026, ultima lună publicată (Eurostat, randamentul pentru criteriul de "
                  "convergență, irt_lt_mcby_m, citit 19.11.2026); pe piață, de la o zi la alta, mai sus: 7,35% la "
                  "mijlocul lui septembrie 2026 (Bloomberg, 16.09.2026), 7,16% pe 13.11.2026 (Trading Economics, "
                  "secundar, citit 16.11.2026)",
                  "ROBOR la 3 luni, media lunii: 6,04% în decembrie 2025, 5,72% în septembrie 2026, 5,93% în octombrie "
                  "2026 (Eurostat, irt_st_m, după BNR; citit 16.11.2026); zilnic, 6,07% pe 12.11.2026 și 6,08% pe "
                  "18.11.2026 (bnr.ro, ROBID–ROBOR, citit 19.11.2026): banii dintre bănci s-au scumpit, deși BNR n-a "
                  "schimbat dobânda",
                  "curba dobânzilor în România, din mediile lunare de mai sus (calculul nostru): 6,77% − 5,93% = +0,84 "
                  "puncte în octombrie 2026, +0,99 în septembrie 2026, +0,68 în decembrie 2025: nu e inversată",
                  "curba dobânzilor în SUA (10 ani − 3 luni, seria T10Y3M, FRED, citit 17.11.2026): +0,78 puncte pe "
                  "16.11.2026, media lunii +0,90 în octombrie 2026; a stat inversată în 621 de zile între 18.10.2022 și"
                  " 16.10.2025, cel mai jos −1,89 (4.05.2023)",
                  "IRCC (indicele trimestrial, aplicat cu două trimestre mai târziu): 5,68% aplicat în trimestrul I "
                  "2026, 5,58% în II, 5,56% în III și 5,57% în trimestrul IV 2026 (media zilnică din trimestrul II "
                  "2026); indicele zilnic, 5,58% pe 17.11.2026 (bnr.ro, „IRCC – Indicele de referință”, citit "
                  "19.11.2026)",
                  "prognoza Trading Economics (a doua părere, modelul lor, netestat): dobânda BNR 6,50% până în "
                  "trimestrul I 2027, 6,25% în trimestrul II 2027, 5,75% în trimestrul III 2027; randamentul pe 10 ani "
                  "de la 7,05% acum la 6,62% în trimestrul III 2027 (citit 16.11.2026)"),
            pentru_tine=(_ACTIUNI + "dobânzile care scad ajută mai ales băncile prin cerere de credit și firmele "
                         "îndatorate prin dobânzi mai mici; o acțiune cu dividend de 6–7% concurează direct cu un Fidelis "
                         "de 7%, deci la dobânzi mari dividendul trebuie să fie mai mare ca să atragă",
                         _ETF + "TVBETETF ține tot coșul BET; simte dobânzile prin băncile și energeticele mari din indice",
                         _FIDELIS + "dobânzile mari de acum înseamnă cupoane mari la emisiunile noi; când BNR începe să "
                         "scadă dobânda, emisiunile vechi, cu cupon mare, cresc în preț pe bursă (cât de mult: "
                         "[[/manual?c=durata|durata modificată]]), iar cele noi vin cu cupon mai mic"),
            grup="Prețul banilor: dobânzile și inflația"),
        Sectiune(
            "Inflația",
            "Inflația e cât se scumpesc, în medie, lucrurile pe care le cumpără o familie, față de anul trecut (rata "
            "anuală a inflației, din indicele prețurilor de consum, IPC). La 7% inflație, 100 de lei cumpără peste un "
            "an cât 93 de lei azi.",
            "Arată câștigul real: un Fidelis la 7% cu inflație de 8% pierde din putere. Inflația hotărăște și dobânda "
            "BNR, iar la firmele reglementate intră în tarife.",
            ("rata anuală a inflației (INS, comunicatul lunar, în jurul zilei de 12)",
             "inflația armonizată (IAPC), pentru comparația cu restul UE (Eurostat)",
             "ce se scumpește: alimente, nealimentare, servicii; combustibilii și energia mișcă mult cifra",
             "ce așteaptă BNR: Raportul asupra inflației, cu ținta 2,5% ± 1 punct"),
            ("bine: inflația scade spre țintă; scumpirile nu se întind de la energie la toate prețurile",
             "alarmă: inflația crește câteva luni la rând; serviciile se scumpesc repede (semn că scumpirile s-au "
             "lățit); prognoza BNR mută iar mai târziu revenirea la țintă"),
            (),
            acum=("inflația anuală (prețurile dintr-o lună față de aceeași lună a anului trecut): 6,94% în octombrie "
                  "2026, după 6,61% în septembrie și 6,17% în august 2026 (BNR, comunicatul din 12.11.2026, pe cifrele "
                  "INS; citit pe bnr.ro 19.11.2026); inflația armonizată (IAPC), cea din scor: 7,0% în octombrie 2026, "
                  "după 6,5% în septembrie și 9,2% în iunie 2026 (Eurostat, prc_hicp_minr, citit 19.11.2026; BNR dă "
                  "aceeași cifră)",
                  "în octombrie 2026 față de octombrie 2025: serviciile +11,2%, nealimentarele +7,6%; cele mai mari "
                  "scumpiri: motorina, chiriile, benzina (INS, 12.11.2026, prin presă: digi24.ro, newmoney.ro; citit "
                  "16.11.2026)",
                  "BNR, Raportul asupra inflației din noiembrie 2026: inflația urcă la 7,4% în decembrie 2026 (cu 1,3 "
                  "puncte peste prognoza din august 2026), apoi scade la 3,7% în decembrie 2027 și revine în intervalul"
                  " țintei (2,5% ± 1) în trimestrul I 2028; în sus o împing combustibilii, energia și cursul "
                  "(prezentarea guvernatorului, 16.11.2026, citit pe bnr.ro 19.11.2026); pe trimestre, la sfârșitul "
                  "fiecăruia: 7,4% în IV 2026, 6,7% în I 2027, 6,1% în II, 4,9% în III, 3,7% în IV (seriile de date "
                  "ale graficelor din Raport, graficul 4.2, citit pe bnr.ro 19.11.2026); scorul de sus le folosește "
                  "pe acestea",
                  "prognoza Trading Economics (a doua părere): 6,4% în trimestrul IV 2026, 5,5% în I 2027, 4,5% în III "
                  "2027 (citit 16.11.2026); pentru sfârșitul lui 2026, cu un punct sub BNR (7,4%)"),
            pentru_tine=(_ACTIUNI + "câștigă firmele care își pot scumpi produsele (energia, firmele reglementate cu "
                         "tarif indexat); pierd cele cu prețuri plafonate și costuri care cresc",
                         _ETF + "randamentul fondului se judecă după inflație: +10% cu inflație de 7% înseamnă ~3% real",
                         _FIDELIS + "emisiunile din octombrie 2026, în lei: 6,60% pe 2 ani, 7,15% pe 4 ani, 7,75% pe 10 "
                         "ani (bvb.ro, emisiuni.json, citit 2.11.2026); față de 6,9% inflație azi, câștigul real e "
                         "aproape zero pe 2 ani și pozitiv numai dacă inflația scade, cum așteaptă BNR"),
            grup="Prețul banilor: dobânzile și inflația"),
        Sectiune(
            "Dobânda și economia zonei euro (BCE)",
            "Dobânda Băncii Centrale Europene (BCE) și economia zonei euro, unde merg cele mai multe exporturi "
            "românești. Dobânda la care băncile își lasă banii la BCE (facilitatea de depozit) e reperul pentru "
            "dobânzile în euro.",
            "Dobânda BCE trage după ea dobânzile din regiune, deci și pe cele românești, și dobânda la Fidelis în euro. "
            "O zonă euro slabă cumpără mai puțin de la firmele românești.",
            ("dobânzile BCE (ecb.europa.eu, „Key ECB interest rates”) și calendarul ședințelor",
             "creșterea și inflația din zona euro (Eurostat)"),
            ("bine: BCE oprește creșterile; zona euro crește",
             "alarmă: BCE crește din nou dobânda din cauza energiei; recesiune în Germania, cel mai mare client al "
             "României"),
            (),
            acum=("BCE: facilitatea de depozit 2,50% din 16.09.2026, neschimbată până pe 19.11.2026 (BCE, Data Portal, "
                  "citit 19.11.2026), după 2,25% din 17.06.2026 și 2,00% din 11.06.2025: două creșteri în 2026 "
                  "(ecb.europa.eu, citit 16.11.2026); menținută pe 29.10.2026 (presă); ședința următoare, 17.12.2026 "
                  "(ecb.europa.eu, calendarul, citit 18.11.2026)",
                  "prognoza Trading Economics (a doua părere, modelul lor, netestat): facilitatea de depozit 2,75% în "
                  "trimestrul IV 2026 și 3,00% din trimestrul I 2027; inflația din zona euro de la 4,0% acum la 2,9% în"
                  " trimestrul III 2027; creșterea economiei 1,3% → 0,7% în trimestrul IV 2026, apoi 1,2% în trimestrul"
                  " III 2027 (citit 16.11.2026)"),
            pentru_tine=(_ACTIUNI + "exportatorii simt cererea din zona euro; firmele cu datorii în euro, dobânda BCE",
                         _ETF + "efect prin firmele din coș; fondul e în lei",
                         _FIDELIS + "Fidelis în euro urmează dobânzile din euro: cupoanele noi în euro cresc când crește "
                         "dobânda BCE"),
            grup="Prețul banilor: dobânzile și inflația"),
        Sectiune(
            "Dobânda din SUA (Fed)",
            "Dobânda băncii centrale americane (Rezerva Federală, Fed) și randamentul titlurilor americane pe 10 ani "
            "sunt prețul banilor la nivel mondial; dolarul e moneda în care se plătesc petrolul și multe datorii.",
            "Când Fed crește dobânda, banii se întorc spre SUA (acolo câștigă mai mult fără risc), dolarul se întărește, "
            "iar piețele mici, ca BVB, pierd cumpărători; când o scade, se întâmplă invers. Fed crește dobânda când "
            "inflația americană e prea mare și o scade când economia slăbește și șomajul crește; are opt ședințe pe an, "
            "cu calendarul public.",
            ("dobânda Fed (federalreserve.gov, tabelul schimbărilor) și ședința următoare",
             "randamentul pe 10 ani al SUA și euro/dolar (FRED, baza de date a Fed din St. Louis, zilnic)",
             "prognozele: ședințele Fed (proiecțiile membrilor, de patru ori pe an); ca a doua părere, Trading "
             "Economics"),
            ("bine: Fed oprește creșterile sau scade dobânda",
             "alarmă: Fed crește dobânda din nou; randamentul american pe 10 ani urcă repede"),
            (),
            acum=("Fed: dobânda 3,75–4,00%, după o creștere de 0,25 puncte pe 17.09.2026 (federalreserve.gov, citit "
                  "16.11.2026; BIS, publicată până pe 10.11.2026, citit 19.11.2026); menținută pe 28.10.2026, cu două "
                  "voturi pentru o nouă creștere (presă, citit 16.11.2026); ședința următoare, 9.12.2026",
                  "randamentul american pe 10 ani: 4,19% pe 2.01.2026, 5,10% pe 12.11.2026 (FRED, DGS10, citit "
                  "16.11.2026)",
                  "inflația americană: 3,7% în octombrie 2026 față de octombrie 2025 (BLS, CPI-U, citit 19.11.2026; "
                  "calculul nostru pe indice)",
                  "prognoza Trading Economics (a doua părere, modelul lor, netestat): limita de sus 4,25% din "
                  "trimestrul IV 2026 (încă o creștere), apoi neschimbată până în trimestrul III 2027; inflația "
                  "americană de la 3,7% acum la 2,7% și randamentul pe 10 ani de la 5,14% la 4,88% în trimestrul III "
                  "2027 (citit 16.11.2026)"),
            pentru_tine=(_ACTIUNI + "dobânzile americane mari țin banii fondurilor străine acasă: mai puțini "
                         "cumpărători la BVB, mai ales la firmele mari, cu multe acțiuni la fonduri străine (TLV, H2O, "
                         "SNP)",
                         _ETF + "TVBETETF simte Fed-ul prin cumpărătorii străini ai firmelor din coș",
                         _FIDELIS + "dobânzile americane mari trag în sus dobânzile din toată lumea, inclusiv pe cele pe "
                         "care le cere statul român"),
            grup="Prețul banilor: dobânzile și inflația"),
        Sectiune(
            "Politica și finanțele statului",
            "Cât cheltuie statul peste cât încasează (deficitul bugetar), cât datorează (datoria publică) și cât de "
            "stabil e guvernul care hotărăște. Un deficit mare se acoperă cu împrumuturi, adică prin titluri de stat, "
            "Fidelis inclusiv, și prin taxe mai mari.",
            "Ating direct banii tăi: impozitul pe dividende și pe câștigurile din acțiuni, dividendele cerute firmelor "
            "de stat, taxele pe bănci și pe energie, dobânda la care se împrumută statul. Un guvern instabil amână "
            "măsurile și pune presiune pe rating.",
            ("deficitul bugetar, în % din PIB: cel validat de Eurostat (aprilie și octombrie) și execuția lunară "
             "(Ministerul Finanțelor)",
             "datoria publică în % din PIB (Ministerul Finanțelor, Eurostat)",
             "procedura UE de deficit excesiv: ținta cerută de Comisie și dacă e respectată",
             "măsurile fiscale noi: impozitul pe dividende, pe câștigurile din acțiuni, taxele pe sectoare",
             "guvernul: majoritatea, moțiunile, alegerile"),
            ("bine: deficitul scade după plan; guvern cu majoritate care ține bugetul; taxe anunțate din timp",
             "alarmă: deficitul pe un semestru peste plan; Comisia îngheață fonduri; un guvern cade sau nu se poate "
             "forma; taxe noi pe sectoare anunțate peste noapte"),
            (),
            acum=("deficitul pe 2025: 7,8% din PIB (149,7 mld. lei), de la 9,2% în 2024, cel mai mare din UE (Eurostat, "
                  "notificarea din octombrie 2026, comunicatul Ministerului Finanțelor din 22.10.2026; citit "
                  "16.11.2026)",
                  "2026: deficitul pe primele nouă luni, 3,81% din PIB, față de 5,31% în aceeași perioadă din 2025; "
                  "trimestrul III 2026 singur, 1,81%, sub ținta trimestrială de 2,01%; ținta anului, 6,2% din PIB, "
                  "păstrată la prima rectificare (Ministerul Finanțelor, raportul pe trimestrul III 2026, prin presă: "
                  "profit.ro; citit 19.11.2026; de citit din sursa oficială); estimările agențiilor pentru 2026: "
                  "Moody's 5,8%, Fitch 5,9%, S&P 6,25% (presă, citit 16.11.2026)",
                  "datoria publică: 54,6% din PIB la 31.12.2024, 58,9% la 31.12.2025 (Eurostat, gov_10dd_edpt1, "
                  "notificarea din 21.10.2026; citit 16.11.2026); prognoza Trading Economics (a doua părere): 61,4% "
                  "la 31.12.2026",
                  "guvernul: cabinetul Bolojan a căzut în primăvara lui 2026; după aproape șase luni de blocaj, "
                  "guvernul Niculescu a fost confirmat de Parlament pe 20.10.2026 (Reuters, prin U.S. News, citit "
                  "16.11.2026)",
                  "impozitele care te ating în 2026: dividendele 16%; câștigurile din acțiuni vândute prin broker "
                  "român, 3% (ținute cel puțin un an) și 6% (ținute mai puțin de un an)"),
            pentru_tine=(_ACTIUNI + "firmele de stat (energia, transportul de gaze și de electricitate) și băncile "
                         "simt cel mai mult politica: dividende cerute, taxe pe sector, numiri; o criză politică le scade prețul înaintea "
                         "celorlalte",
                         _ETF + "BET are o pondere mare de firme de stat și bănci, deci și fondul simte politica",
                         _FIDELIS + "un deficit mare înseamnă că statul are nevoie de bani: emisiunile Fidelis rămân dese "
                         "și cu dobânzi mari; dobânda Fidelis nu se impozitează"),
            grup="Statul"),
        Sectiune(
            "Ratingul de țară și riscul văzut de piață",
            "Ratingul e nota pe care agențiile Fitch, S&P și Moody's o dau statului, după cât de sigur își plătește "
            "datoriile. Treapta cea mai de jos a „calității bune pentru investiții” (investment grade) e BBB- la Fitch "
            "și S&P și Baa3 la Moody's; sub ea începe „nivelul speculativ” (junk). Piața dă și ea o notă, zilnic: "
            "CDS-ul (credit default swap). E o asigurare: cine ține titluri de stat românești plătește în fiecare an "
            "un preț ca să-și primească banii înapoi dacă statul nu-și plătește datoria. Prețul se spune în puncte "
            "de bază pe an (100 de puncte = 1%): un CDS de 144 înseamnă că asigurarea a 10 milioane de dolari de "
            "datorie românească pe 5 ani costă 144.000 de dolari pe an. Cu cât piața vede riscul mai mare, cu atât "
            "asigurarea e mai scumpă.",
            "Multe fonduri mari au voie să țină numai titluri „investment grade”. O coborâre sub pragul acesta le-ar "
            "obliga să vândă, iar dobânzile statului ar crește. Perspectiva (pozitivă, stabilă, negativă) spune "
            "încotro poate merge nota la revizuirea următoare.",
            ("nota și perspectiva la fiecare agenție, din comunicatele lor; calendarul revizuirilor e publicat la "
             "începutul anului",
             "CDS-ul pe 5 ani: se schimbă zilnic, înaintea ratingului (agențiile își schimbă nota rar, piața "
             "imediat); cotația zilnică e numai pe terminale plătite (Bloomberg, S&P Global); gratuit, cu dată, din "
             "presa financiară care le citează, din declarațiile BNR și, de două ori pe an, de la Damodaran (NYU "
             "Stern), reperul folosit în evaluările de firme",
             "regula din analiza fundamentală, „ratingul, unde există”: firmele de stat iau de obicei nota țării"),
            ("bine: perspectivă schimbată din negativă în stabilă; CDS în scădere",
             "alarmă: perspectivă negativă la toate trei agențiile (o singură treaptă până la „junk”); o revizuire "
             "neprogramată; CDS-ul crește mult într-o lună"),
            (),
            acum=("S&P: BBB-/A-3, perspectivă negativă, confirmat pe 2.10.2026, la o revizuire neprogramată, din cauza "
                  "crizei politice (comunicatul S&P; Erste; citit 16.11.2026)",
                  "Fitch: BBB-, perspectivă negativă, confirmat pe 31.07.2026 (AGERPRES, 1.08.2026; citit 16.11.2026)",
                  "Moody's: Baa3, perspectivă negativă, confirmat pe 10.08.2026 (presă, citit 16.11.2026)",
                  "pe scurt: la toate trei, ultima treaptă „investment grade”, cu perspectivă negativă",
                  "CDS-ul pe 5 ani, în puncte de bază: aproape 300 în primăvara lui 2025, în criza politică de "
                  "atunci (BNR, guvernatorul, 18.08.2026, prin financiarul.ro); 197 la începutul lui ianuarie 2026 "
                  "(Damodaran, NYU Stern, actualizarea din ianuarie 2026); 167 la sfârșitul lui aprilie 2026, când "
                  "s-a adâncit criza politică; ~150 pe 18.08.2026 (guvernatorul BNR); 144 pe 15.09.2026 (Bloomberg, "
                  "prin cursdeguvernare.ro, 16.09.2026). Cotația din noiembrie 2026: worldgovernmentbonds.com o arată zilnic "
                  "(sursă neoficială, aleasă de autor pe 19.11.2026; își numește sursele Investing.com și Trading "
                  "Economics), dar cifrele nu se pot citi din program: site-ul refuză cererea (eroarea 403, "
                  "19.11.2026); până la o sursă care se citește, cifra din scor rămâne 144",
                  "calendarul revizuirilor pe 2027: nepublicat încă la nicio agenție (căutat 19.11.2026); Fitch, „în "
                  "ianuarie 2027” (presă)",
                  "ce spun analiștii (Bloomberg, 16.09.2026): CDS-ul României e de departe cel mai scump dintre cele "
                  "peste 60 de state „investment grade” urmărite (următoarele, Oman și Indonezia, ~85); piața "
                  "prețuiește România ca pe o țară „junk”, cu două trepte sub nota agențiilor (Reuters, 1.10.2026). "
                  "Juan Orts (Société Générale): la randamentele de acum, cumpărarea devine atractivă; Viktor Szabo "
                  "(Aberdeen): un buget pe 2027 slab ar putea împinge România sub prag; guvernatorul BNR: prima de "
                  "risc a României, cea mai mare din regiune, peste Ungaria, Polonia și Cehia"),
            pentru_tine=(_ACTIUNI + "o coborâre a ratingului ar lovi întâi băncile (țin multe titluri de stat) și "
                         "firmele de stat; o îmbunătățire a perspectivei ar aduce cumpărători străini",
                         _ETF + "fondul pe BET ar coborî cu tot coșul; nu are cum să se ferească de riscul de țară; un "
                         "CDS care scade e de obicei primul semn că străinii revin",
                         _FIDELIS + "o coborâre ar scumpi împrumuturile statului: emisiunile noi ar veni cu dobânzi mai "
                         "mari, iar cele vechi ar scădea în preț pe bursă; plata cupoanelor nu e atinsă de notă"),
            grup="Statul"),
        Sectiune(
            "Banii europeni",
            "Banii pe care UE îi dă României: Planul național de redresare și reziliență (PNRR, granturi și "
            "împrumuturi, încheiat pe 31 august 2026) și fondurile de coeziune (2021–2027). Cât se încasează și cât se "
            "pierde pe ținte neatinse.",
            "Din ei vin investițiile publice, construcțiile, rețelele de energie și o parte din proiectele firmelor de "
            "stat. Banii pierduți trebuie acoperiți din buget sau proiectele se opresc.",
            ("plățile primite și gradul de absorbție (tabloul de bord al Comisiei Europene pentru PNRR; Ministerul "
             "Investițiilor și Proiectelor Europene)",
             "țintele neîndeplinite și banii suspendați",
             "fondurile de coeziune: plățile pe programele 2021–2027"),
            ("bine: plăți încasate la timp; proiectele de energie finanțate",
             "alarmă: bani suspendați sau pierduți; proiecte lăsate pe seama bugetului deja în deficit"),
            (),
            acum=("PNRR: la 31.08.2026, plăți de ~13 mld. euro din ~20 mld., aproximativ 64% (tabloul Comisiei, prin "
                  "economedia.ro); estimarea Guvernului după ultima cerere de plată (depusă pe 30.09–1.10.2026, după presă): peste 90% din granturi și peste "
                  "95% din împrumuturi; bani pierduți pe ținte neatinse, între care 770 mil. euro pe legea salarizării "
                  "(presă, citit 16.11.2026); cifrele finale, după evaluarea Comisiei și plățile până la 31.12.2026",
                  "cererea de plată nr. 5 (2,67 mld. euro), aprobată parțial de Comisie pe 16.11.2026: 34 din 37 de "
                  "jaloane și 35 din 38 de ținte; 6 de justificat în două luni; banii vin după avizul statelor (până la"
                  " patru săptămâni) și decizia de plată; cererea nr. 6, ultima, în evaluare (presă: economica.net, "
                  "profit.ro; citit 19.11.2026)"),
            pentru_tine=(_ACTIUNI + "construcțiile și firmele de echipamente trăiesc din proiectele publice; firmele de "
                         "energie cu proiecte finanțate (transportul și distribuția de gaze și de electricitate) își păstrează sau nu banii ieftini",
                         _ETF + "efect mic și lent asupra fondului pe BET",
                         _FIDELIS + "banii pierduți se acoperă prin împrumut: mai multe emisiuni de titluri de stat"),
            grup="Statul"),
        Sectiune(
            "Creșterea economică",
            "Cât produce economia (produsul intern brut, PIB) față de trimestrul trecut și față de anul trecut, plus "
            "consumul, salariile reale (după inflație) și producția. Din ele vin vânzările și profitul firmelor.",
            "O economie care crește vinde mai mult; una care scade (recesiune: două trimestre de scădere) taie "
            "profituri și dividende. Contează mai mult la bănci și comerț, mai puțin la firmele reglementate.",
            ("PIB-ul trimestrial (INS: estimarea-semnal la ~45 de zile, apoi datele detaliate)",
             "vânzările cu amănuntul, salariile reale, șomajul (INS, lunar)",
             "prognozele: BNR, Comisia Europeană (primăvara și toamna); ca a doua părere, Trading Economics"),
            ("bine: PIB în creștere față de anul trecut; salarii reale în creștere",
             "alarmă: două trimestre la rând de scădere; vânzări cu amănuntul în scădere; șomajul în creștere"),
            (),
            acum=("PIB în trimestrul III 2026: +2,1% față de trimestrul II 2026, +0,1% față de trimestrul III 2025 "
                  "(serie brută); pe primele nouă luni ale lui 2026, −0,3% față de 2025 (INS, estimarea-semnal din "
                  "13.11.2026, prin presă: digi24.ro, hotnews.ro; citit 16.11.2026); detaliile, pe 7.12.2026",
                  "seria ajustată sezonier, cea din scor: +0,3% în trimestrul III 2026 față de trimestrul III 2025, "
                  "după −1,9% în trimestrul II și −1,4% în I 2026 (Eurostat, namq_10_gdp, citit 19.11.2026); BNR, pe "
                  "seria brută: −1,2% în trimestrul I și −0,2% în II 2026 (comunicatul din 12.11.2026)",
                  "pe scurt: economia a recuperat ce pierduse în prima jumătate a lui 2026, dar n-a câștigat teren nou",
                  "șomajul BIM: 6,4% în trimestrul III 2026, după 6,8% în II (BNR, comunicatul din 12.11.2026, citit "
                  "19.11.2026)",
                  "prognoza Trading Economics (a doua părere): creșterea anuală 0,2% în trimestrul IV 2026, 2,1% în I "
                  "2027, 2,5% în III 2027; șomajul de la 6,3% acum la 5,7% în trimestrul III 2027 (citit 16.11.2026)"),
            pentru_tine=(_ACTIUNI + "băncile (TLV, BRD) și comerțul simt primele o economie slabă, prin credite și "
                         "vânzări; energia reglementată, ultima",
                         _ETF + "fondul pe BET are bănci de peste un sfert din coș (TLV 20,7%, BRD 6,0%), deci simte "
                         "economia prin ele",
                         _FIDELIS + "o economie slabă trage, cu timpul, dobânzile în jos: cupoanele noi scad, iar "
                         "emisiunile vechi cresc în preț"),
            grup="Economia și leul"),
        Sectiune(
            "Cursul leului și cum se mișcă banii după el",
            "Cursul spune câți lei dai pe un euro sau pe un dolar. Când leul scade (depreciere), dai mai mulți lei pe "
            "un euro. Leul e ținut de BNR fără salturi mari, dar presiunea vine din deficitul de cont curent: țara "
            "cumpără din afară mai mult decât vinde.",
            "Când scade leul, banii se mișcă: investitorul străin, care socotește în euro, câștigă mai puțin din "
            "aceeași acțiune și vinde; firmele care vând în afară câștigă, cele care importă sau au datorii în euro "
            "pierd; importurile se scumpesc, deci crește inflația și BNR poate ține dobânda sus. Petrolul și gazele se "
            "plătesc în dolari, de aceea la energie contează și leul față de dolar.",
            ("cursul BNR leu/euro și leu/dolar (bnr.ro, zilnic; MyMoneyLab îl citește deja, în date/piata/bnr)",
             "deficitul de cont curent (BNR, balanța de plăți, lunar, în jurul zilei de 15)",
             "rezervele valutare ale BNR: cât poate apăra leul"),
            ("bine: curs stabil; deficitul de cont curent scade",
             "alarmă: leul scade câteva procente într-o lună; deficitul de cont curent crește; rezervele scad"),
            (),
            acum=("leul față de euro: un euro costa 5,0905 lei pe 5.01.2026, 5,2785 lei pe 30.09.2026 și 5,3459 lei pe "
                  "18.11.2026; adică leul a pierdut 4,78% față de euro de la 5.01 la 18.11.2026 și 1,26% de la 30.09 la"
                  " 18.11.2026 (BNR, nbrfxrates2026.xml, citit 19.11.2026)",
                  "leul față de dolar: un dolar costa 4,3557 lei pe 5.01.2026, 4,6474 lei pe 30.09.2026 și 4,8725 lei "
                  "pe 18.11.2026; adică leul a pierdut 10,61% față de dolar de la 5.01 la 18.11.2026 și 4,62% de la "
                  "30.09 la 18.11.2026 (aceeași sursă). Cum se socotește: cât valorează un leu, în euro sau în dolari, "
                  "la sfârșit față de început; de la 5.01 la 18.11.2026, 5,0905 / 5,3459 − 1 = −4,78%",
                  "deficitul de cont curent în ianuarie–septembrie 2026: 22,88 mld. euro, față de 22,01 mld. în "
                  "ianuarie–septembrie 2025 (BNR, comunicatul din 16.11.2026, citit pe bnr.ro 19.11.2026); pe tot anul "
                  "2025: 8% din PIB (Trading Economics, secundar, citit 16.11.2026)",
                  "rezervele valutare ale BNR: 58,55 mld. euro la 31.10.2026, față de 60,06 mld. la 30.09.2026 (BNR, "
                  "comunicatul din 2.11.2026, citit pe bnr.ro 19.11.2026)"),
            pentru_tine=(_ACTIUNI + "un leu mai slab ajută exportatorii și firmele cu venituri în valută (SNP vinde la "
                         "prețuri legate de dolar) și lovește importatorii și firmele cu datorii în euro; străinii, care "
                         "socotesc în euro, cer prețuri mai mici",
                         _ETF + "fondul e în lei: pentru tine, care cheltuiești în lei, cursul contează prin firmele din "
                         "coș, nu direct",
                         _FIDELIS + "Fidelis în euro valorează mai mult în lei când scade leul; Fidelis în lei are "
                         "dobândă mai mare tocmai ca să plătească riscul acesta; comisionul fix brokerului, în euro, "
                         "costă mai mulți lei"),
            grup="Economia și leul"),
        Sectiune(
            "Piața americană: bursa și cât o urmează BVB",
            "Bursa americană (indicele S&P 500, cele 500 de firme mari din SUA) dă tonul piețelor din toată lumea.",
            "Când bursa americană scade mult, investitorii vând peste tot, inclusiv la BVB, chiar dacă firmele "
            "românești n-au nicio vină. Aici se vede cât de des și cât de tare se întâmplă, măsurat pe datele noastre.",
            ("S&P 500 (FRED, zilnic)",
             "cât urmează BET-ul S&P 500: măsurat pe datele noastre (BET zilnic din rapoartele lunare bvb.ro, S&P 500 "
             "din FRED, noiembrie 2016 – septembrie 2026)"),
            ("bine: S&P 500 urcă liniștit",
             "alarmă: S&P 500 scade cu 2% sau mai mult într-o zi; scăderi mari mai multe zile la rând"),
            (),
            acum=("S&P 500: 6.858,47 pe 2.01.2026, 7.651,54 pe 30.09.2026, 7.323,63 pe 18.11.2026; adică +6,8% de la "
                  "2.01 la 18.11.2026 și −4,3% de la 30.09 la 18.11.2026 (Yahoo Finance, ^GSPC, aceleași cifre ca FRED "
                  "SP500; citit 19.11.2026); după inflația americană pe aceeași perioadă (~3,3%, din 3,7% pe an, BLS, "
                  "octombrie 2026), câștigul real de la 2.01 la 18.11.2026 e ~+3,5%",
                  "cât urmează BET-ul S&P 500 (măsurat de noi pe 16.11.2026; corelația: 1 = se mișcă identic, 0 = "
                  "deloc): zi cu zi, slab: BET-ul de azi față de S&P 500 de ieri 0,10 pe tot intervalul (2.459 de "
                  "zile), 0,21 pe 2022–2026; același sens în 57% din zile (noiembrie 2016 – septembrie 2026), puțin "
                  "peste aruncarea unei monede",
                  "lună cu lună, mai tare: corelația 0,44 (118 luni), adică S&P 500 explică aproximativ o cincime din "
                  "mișcarea lunară a BET (0,44² ≈ 0,19)",
                  "la panică, tare: în martie–aprilie 2020, în aceeași zi, 0,73; după o zi în care S&P 500 a scăzut cu "
                  "2% sau mai mult (83 de zile), BET-ul a scăzut a doua zi de 53 de ori, în medie cu 0,23%",
                  "pe scurt: BVB nu copiază bursa americană de la o zi la alta, dar o urmează pe luni și aproape tot "
                  "la panică; exercițiu descriptiv, netestat ca semnal"),
            pentru_tine=(_ACTIUNI + "o scădere mare la New York se vede a doua zi la BVB mai des decât una mică; firmele "
                         "mari, cu multe acțiuni ținute de fonduri străine (TLV, H2O, SNP), o simt mai mult",
                         _ETF + "TVBETETF urmează BET-ul, deci aceeași legătură: slabă zi cu zi, vizibilă pe luni",
                         _FIDELIS + "bursa americană nu atinge titlurile de stat; la panică, banii fug din acțiuni, iar "
                         "Fidelis, cu dobândă fixă, ținut până la scadență, rămâne neatins"),
            grup="Lumea și piețele"),
        Sectiune(
            "Energia, petrolul, gazele și războaiele",
            "Prețul petrolului (reperul european Brent, în dolari pe baril) și al gazelor în Europa (bursa olandeză "
            "TTF, în euro pe megawatt-oră), plus regulile statului pentru energie: tarifele și deciziile ANRE, "
            "plafonările, taxele pe energie. Războaiele le mișcă cel mai tare: azi, cel din Iran (strâmtoarea Hormuz, pe "
            "unde trece o parte mare din petrolul și gazul lichefiat ale lumii) și cel din Ucraina.",
            "O mare parte din BET sunt firme de energie: SNP, SNG, H2O, EL, TGN, SNN, TEL au împreună aproape 59% din "
            "indice (ponderile bvb.ro din 6.11.2026). Energia mișcă și inflația: în octombrie, motorina a fost prima "
            "la scumpiri.",
            ("Brent: EIA (agenția americană pentru energie), prin FRED, zilnic",
             "gazele TTF: ICE Endex, pagina contractului (bursa însăși, gratuit, fără prețul de închidere); "
             "înainte, presa, marcată ca atare",
             "stocurile de gaze din UE față de media sezonului",
             "deciziile ANRE (tarife, plafonări) și taxele pe energie din legile bugetului"),
            ("bine: prețuri stabile; reguli de preț scrise și anunțate din timp",
             "alarmă: un salt de preț din război (petrol peste 100 $); plafonări sau taxe noi pe producători; stocuri "
             "de gaze mult sub medie înainte de iarnă"),
            (),
            acum=("Brent: 61,98 $ pe 2.01.2026, 115,91 $ pe 30.09.2026, 92,94 $ pe 17.11.2026 (EIA, RBRTE, aceeași "
                  "serie ca FRED DCOILBRENTEU; citit 19.11.2026); adică +50% de la 2.01 la 17.11.2026 și −19,8% de la "
                  "30.09 la 17.11.2026; vârful războiului: peste 118 $ la sfârșitul lui martie 2026 (presă)",
                  "strâmtoarea Hormuz: în săptămâna până la 11.11.2026, aproximativ 48% din trecerile de dinainte de "
                  "război (Kpler, prin hormuz.now; citit 16.11.2026); SUA blochează porturile iraniene (presă, citit "
                  "16.11.2026)",
                  "gazele în Europa (TTF, bursa olandeză de gaze, contractul pe luna următoare): 29,00 €/MWh pe "
                  "2.01.2026 (AleaSoft, Serbia-Energy), 69,40 pe 29.09.2026 (GMK Center), 90,95 pe 13.11.2026 "
                  "(Investing.com, Trading Economics), 83,20 pe 19.11.2026, la 07:12 GMT, contractul pe decembrie 2026 "
                  "(ICE Endex, pagina bursei, citit 19.11.2026); adică de 2,9 ori mai scumpe de la 2.01 la 19.11.2026 "
                  "și +20% de la 29.09 la 19.11.2026; vârful, peste 100 € pe 28.10.2026 (ICE, prin presă; citit "
                  "16.11.2026)",
                  "stocurile de gaze ale UE: 74% din capacitate pe 4.11.2026, față de media de 90% pentru aceeași zi "
                  "(presă, citit 16.11.2026)"),
            pentru_tine=(_ACTIUNI + "petrolul și gazele scumpe ajută producătorii (SNP, SNG) în limita plafonărilor și a "
                         "taxelor; lovesc consumatorii mari de energie; transportatorii de gaze și de electricitate, prin volume, nu prin preț",
                         _ETF + "cu aproape 59% energie în BET, TVBETETF e în bună parte un fond pe energia românească; "
                         "un ETF pe sectorul energiei o simte și mai tare",
                         _FIDELIS + "energia scumpă ține inflația sus, deci și dobânzile; pentru Fidelis înseamnă cupoane "
                         "mari, dar câștig real mic"),
            grup="Lumea și piețele"),
        Sectiune(
            "Refugiile și apetitul de risc",
            "La frică, banii fug din locurile riscante spre cele socotite sigure (refugii): aurul, dolarul, francul "
            "elvețian, titlurile de stat americane și germane. Cât de frică le e investitorilor se vede în VIX, "
            "„indicele fricii”: un număr calculat zilnic de bursa din Chicago din prețul asigurărilor pe care "
            "investitorii le cumpără împotriva scăderii bursei americane (opțiunile pe S&P 500). Când se tem, "
            "asigurările se scumpesc și VIX urcă. Cifra spune cât de mult se așteaptă piața să se miște S&P 500, în "
            "sus sau în jos, în următoarele 30 de zile, socotit pe un an: VIX 20 înseamnă mișcări de ~20% pe an, "
            "adică ~6% într-o lună. Repere: sub 15, liniște; 15–20, obișnuit; 20–30, neliniște; peste 30, panică "
            "(în martie 2020 a ajuns la 82).",
            "Când banii fug la refugii, pleacă întâi din piețele mici și riscante, între care BVB, chiar dacă firmele "
            "românești n-au nicio vină. Când frica trece, se întorc.",
            ("VIX și euro/dolar (FRED, zilnic)",
             "prețul aurului: BNR îl publică zilnic, în lei pe gram, în fișierul cursurilor (XAU), pe care "
             "MyMoneyLab îl citește deja; în dolari pe uncie, împărțit la cursul dolarului și înmulțit cu 31,1035 "
             "(gramele unei uncii)",
             "randamentele titlurilor americane și germane: scad când banii fug spre ele"),
            ("bine: VIX sub 20; aurul și dolarul liniștite",
             "alarmă: VIX peste 30; aurul și dolarul urcă deodată cu scăderea burselor"),
            (),
            acum=("VIX: 14,51 pe 2.01.2026 (liniște), 16,34 pe 30.09.2026, 24,56 pe 18.11.2026 (neliniște, aproape de "
                  "pragul de 25); Cboe, VIX_History, aceeași serie ca FRED VIXCLS; citit 19.11.2026",
                  "euro/dolar: 1,1687 pe 5.01.2026, 1,1358 pe 30.09.2026, 1,0972 pe 18.11.2026 (din cursurile BNR, euro"
                  " împărțit la dolar; calculul nostru, citit 19.11.2026): dolarul s-a întărit, ca la o fugă spre "
                  "siguranță și după dobânzile americane mai mari",
                  "aurul: 621,34 lei/gram pe 5.01.2026, 625,53 pe 30.09.2026, 590,34 pe 18.11.2026 (BNR, XAU, "
                  "nbrfxrates2026.xml, citit 19.11.2026); în dolari pe uncie, în aceleași zile: ~4.437 $, ~4.186 $, "
                  "~3.768 $; adică −15,1% în dolari de la 5.01 la 18.11.2026 și −10,0% de la 30.09 la 18.11.2026; în "
                  "lei, −5,0% de la 5.01 la 18.11.2026, mai puțin, fiindcă leul a pierdut între timp față de dolar. "
                  "Aurul n-a fost refugiu în toamna lui 2026: banii au fugit spre dolar"),
            pentru_tine=(_ACTIUNI + "la panică, BVB scade cu restul lumii, iar lichiditatea mică face scăderea mai "
                         "abruptă; cine trebuie să vândă atunci vinde prost",
                         _ETF + "un ETF pe aur (dacă există pe BVB sau la broker) e singurul refugiu cumpărabil din "
                         "contul de acțiuni; TVBETETF nu e refugiu",
                         _FIDELIS + "pentru străini nu e refugiu; pentru tine, în lei, e locul cu riscul cel mai mic "
                         "din cont: titlu de stat, dobândă fixă, ținut până la scadență"),
            grup="Lumea și piețele"),
        Sectiune(
            "Statutul pieței și al țării",
            "Cum e clasificată bursa de la București de furnizorii de indici: FTSE Russell și MSCI (piață de "
            "frontieră, emergentă sau dezvoltată). Lângă ele: fondurile de pensii private (Pilon II), care cumpără "
            "constant acțiuni românești, listările noi și aderarea la OCDE (Organizația pentru Cooperare și Dezvoltare "
            "Economică, clubul țărilor cu reguli verificate: guvernanța firmelor de stat, transparența, concurența).",
            "Fondurile mari cumpără după indici: o trecere la „emergentă” la MSCI ar aduce bani care urmăresc indicele "
            "automat. OCDE ar aduce mai multă încredere a fondurilor străine și reguli mai bune la firmele de stat "
            "(dividende, consilii de administrație) și e un pas spre statutul de piață emergentă.",
            ("anunțurile FTSE Russell (revizuirile din martie și septembrie) și MSCI (revizuirea anuală, în iunie), "
             "republicate pe bvb.ro",
             "stadiul OCDE: avizele comitetelor și decizia Consiliului OCDE, în unanimitate (Guvern, MAE)",
             "listările mari și banii Pilon II"),
            ("bine: România pe lista de observație MSCI pentru trecerea la emergentă; invitația OCDE; listări mari",
             "alarmă: o firmă mare scoasă din indicii FTSE (cum s-a întâmplat cu SNP în martie 2026); "
             "lichiditatea în scădere"),
            (),
            acum=("FTSE Russell: piață emergentă secundară din septembrie 2020; la revizuirea din septembrie 2026, 13 "
                  "firme românești în indicii FTSE de piețe emergente (bvb.ro și presa, citit 16.11.2026)",
                  "MSCI: „piață de frontieră avansată” din 2025, categorie nouă, un pas înaintea emergentei (presa, "
                  "citit 16.11.2026)",
                  "OCDE: 24 din cele 25 de avize ale comitetelor (MAE, prin presă, citit 16.11.2026); pe 5.11.2026, "
                  "Guvernul spune că procesul tehnic e practic încheiat; rămâne decizia Consiliului OCDE, în "
                  "unanimitate (presă, citit 16.11.2026); nimic nou găsit până pe 19.11.2026 (căutat)",
                  "efectul OCDE asupra bursei nu e măsurat nicăieri; singurul reper e o analogie: la anunțul extinderii "
                  "UE, acțiunile din țările candidate au urcat puternic; e un eveniment "
                  "unic, se notează, nu se măsoară"),
            pentru_tine=(_ACTIUNI + "firmele mari și lichide (TLV, SNP, H2O, SNG, BRD) primesc primele banii fondurilor "
                         "de indici; firmele de stat câștigă cel mai mult din regulile OCDE",
                         _ETF + "TVBETETF ține exact firmele pe care le-ar cumpăra fondurile de indici",
                         _FIDELIS + "OCDE și un rating stabil ar scădea, în timp, dobânda cerută statului: cupoane mai "
                         "mici la emisiunile noi"),
            grup="Bursa de la București"),
    ),
    ("Cum se folosește: la o decizie de cumpărare sau vânzare, întâi te uiți la sinteza și la scorul de sus, apoi "
     "dacă vreuna din secțiunile primelor două grupuri are o alarmă (dobânzile, inflația, politica, ratingul); o "
     "alarmă acolo cântărește mai mult decât o veste bună jos. Apoi treci la firmă, în capitolul "
     "[[/manual?capitol=fundamentala|„Analiza fundamentală”]].",),
    sinteza=("Pe scurt, la 19.11.2026. Prețul banilor e sus și nu coboară încă: BNR a ținut dobânda la 6,50% pe "
             "12.11.2026 (neschimbată din 8.08.2024), sub inflația anuală de 6,94% (octombrie 2026 față de "
             "octombrie 2025), care a urcat de la 6,17% în august 2026; BNR o vede urcând la 7,4% în decembrie "
             "2026 și coborând la 3,7% în decembrie 2027. Banii dintre bănci s-au scumpit (ROBOR la 3 luni: 5,72% "
             "media lui septembrie 2026, 6,08% pe 18.11.2026), iar Fed (17.09.2026) și BCE (16.09.2026) au crescut"
             " dobânzile. Statul își micșorează deficitul (7,8% din PIB în 2025, după 9,2% în 2024; 3,81% pe "
             "primele nouă luni din 2026, față de 5,31% cu un an înainte; ținta pe 2026, 6,2%), cu guvern "
             "confirmat pe 20.10.2026, dar ratingul stă la ultima treaptă bună, cu perspectivă negativă la toate "
             "trei agențiile, iar CDS-ul, deși a scăzut de la 167 (sfârșitul lui aprilie 2026) la 144 de puncte de"
             " bază (15.09.2026, ultima cifră știută), e cel mai mare dintre statele cu notă bună. Economia: +0,3%"
             " în trimestrul III 2026 față de trimestrul III 2025 (ajustat sezonier; +0,1% pe seria brută). Leul a"
             " pierdut 1,26% față de euro și 4,62% față de dolar de la 30.09 la 18.11.2026.",
             "Afară, de la 30.09 la 18.11.2026: petrolul Brent a coborât de la 115,91 $ (30.09) la 92,94 $ "
             "(17.11), −19,8%, dar gazele în Europa au urcat de la 69,40 (29.09) la 83,20 €/MWh (19.11), +20%; "
             "bursa americană (S&P 500) a pierdut 4,3% de la 30.09 la 18.11, adică ~5,2% după inflația americană "
             "pe un trimestru; frica a crescut (VIX de la 16,34 pe 30.09 la 24,56 pe 18.11.2026, aproape de pragul"
             " de 25). Pentru bursă, aderarea la OCDE e aproape încheiată (24 din 25 de avize, 5.11.2026), iar "
             "Comisia a aprobat parțial, pe 16.11.2026, cererea PNRR nr. 5 (2,67 mld. euro). Curba dobânzilor (10 "
             "ani − 3 luni; inversată, a precedut toate recesiunile americane din 1955 încoace) nu e inversată "
             "nici la noi (+0,84 puncte în octombrie 2026), nici în SUA (+0,78 pe 16.11.2026, după ce a stat "
             "inversată până în octombrie 2025); pe larg, [[#s1|secțiunea 1]].",
             "Încotro, pe trimestrele de la IV 2026 la III 2027: inflația urcă întâi la 7,4% în decembrie 2026, "
             "apoi scade la 6,7% în martie, 6,1% în iunie și 4,9% în septembrie 2027 (prognoza BNR, Raportul asupra "
             "inflației din noiembrie 2026; Trading Economics o vede mai jos: 6,4% în decembrie, 4,5% în "
             "septembrie). După prognozele Trading Economics (a doua părere, modelul lor, netestat, citite pe "
             "16.11.2026), BNR începe să scadă dobânda în trimestrul II 2027 (6,25%, apoi 5,75% în III); BCE și Fed "
             "o mai cresc o dată în iarnă (BCE la 2,75% în IV 2026 și 3,00% în I 2027; Fed la 4,25% în IV 2026). "
             "Economia crește cu 2,1% în trimestrul I și 2,5% în III 2027, față de anul dinainte. Scorul de mai jos "
             "pleacă de la echilibru (−1 puncte, din maximum ±22, acum, la 19.11.2026), coboară la −2 în trimestrul IV 2026, "
             "din inflația care urcă, și ajunge la +6 în trimestrul III 2027, mai ales din inflația care scade și "
             "din dobânda BNR care coboară.",
             "Ce ar strica tabloul: o coborâre a ratingului sub „investment grade” (ar lovi tot: acțiuni, leu, "
             "dobânzi), un CDS care urcă din nou, gaze sau petrol scumpite iar de război, BCE și Fed care urcă mai"
             " mult decât se așteaptă, un deficit care nu scade, inflația care urcă mai mult decât prognoza BNR. "
             "Descriere, nu recomandare."))
# --- Capitolul „Analiza tehnică” (cererea autorului, 16.11.2026; propunerea, ediția a doua, validată pe 17.11.2026:
# un document de lucru privat). După datoria 31 (planul tehnic, pasul 5, 19.11.2026): TGN
# scos (cifrele lui, pe fișa lui, scrise de program, și în docs/TGN-analiza-tehnica-editia-16.11.2026.md); numele
# standard lângă fiecare indicator; ce a arătat proba pe BVB (`pe_bvb`), din proba scorului tehnic, rulată o singură
# dată pe 17.11.2026 (un document de lucru privat, „Pasul 4, ideea 2”).

_TR = ("prețul cu dividendele adunate (randamentul total): în ziua ex-dividend, creșterea zilei se socotește ca (prețul "
       "+ dividendul) / prețul de ieri, ca o firmă care împarte mult să nu pară în cădere în fiecare vară")

TEHNICA = Capitol(
    "tehnica", "Analiza tehnică",
    ("Analiza tehnică se uită numai la prețul unei acțiuni și la cât s-a tranzacționat, nu la firmă. "
     "[[/manual?capitol=fundamentala|Analiza fundamentală]] spune ce cumperi (firma e bună, prețul e bun); cea tehnică "
     "încearcă să spună când și la ce preț: urcă sau coboară titlul, cu ce putere, cât de tare poate să cadă, la ce "
     "prețuri s-a oprit înainte.",
     "Cum e împărțită: în zece întrebări despre preț. Încotro merge pe termen lung? Cât a urcat în ultimele luni, față "
     "de restul bursei? Cât de tare se clatină? Încotro merge toată bursa? Ce zile îl mută dintr-un motiv știut? La ce "
     "prețuri s-a oprit înainte? Câți bani se tranzacționează? Ce forme desenează pe grafic? A urcat sau a coborât prea "
     "repede? Și, la urmă, ce nu folosim. La fiecare întrebare răspund câțiva indicatori: un indicator e o cifră "
     "socotită după o formulă din prețurile trecute (de exemplu, media prețului pe ultimele 200 de zile de bursă). În "
     "cărțile de analiză tehnică, grupurile acestea se numesc „familii” de indicatori.",
     "Ce spun studiile. O trecere în revistă a 95 de studii despre regulile tehnice (Park și Irwin, 2007) a găsit că "
     "56 arată câștiguri, 20 nu, 19 amestecat, iar cele mai multe au greșeli de metodă: au ales regula după ce au văzut "
     "datele sau n-au socotit costurile. Au rezistat cel mai bine două idei: titlurile care au urcat în ultimele 3–12 "
     "luni tind să mai urce câteva luni (impulsul; Jegadeesh și Titman, 1993), iar prețul care stă peste media lui pe "
     "termen lung a avut, în medie, căderi mai mici (trendul; Brock, Lakonishok și LeBaron, 1992). De aceea întrebările "
     "sunt în ordinea probelor: întâi cele cu cele mai multe.",
     "Ce s-a văzut pe BVB (numai descriere). Am verificat pe trecut dacă semnele acestea ajută pe bursa noastră. Pe 21 "
     "de acțiuni de la BVB, în fiecare zi din 2017 până în 2026, am notat ce spunea fiecare din 20 de semne (de "
     "exemplu, „prețul e peste media lui pe 200 de zile”) și am socotit cât ar fi câștigat cineva care cumpăra în ziua "
     "aceea și ținea trei luni, față de o zi oarecare. Semnele s-au ales pe 2017–2021 și s-au judecat pe 2022–2026, ani "
     "pe care alegerea nu i-a văzut. Adunate într-un scor, semnele n-au ajutat: zilele în care scorul spunea „bine” au "
     "mers chiar mai prost decât o zi oarecare. Luate pe rând, a ieșit invers decât spun studiile: după ce un titlu a "
     "coborât prea repede (RSI sub 30, banii care ies, capitularea) a urmat mai des o revenire, iar după ce a urcat "
     "(trendul, impulsul, prețul aproape de maximul anului, bursa în urcare) a urmat mai des o urcare mai mică decât de "
     "obicei. La fiecare întrebare, „Ce a arătat proba pe BVB” spune cât a ajutat semnul ei: diferența de câștig pe trei "
     "luni dintre zilele în care semnul spunea „bine” și cele în care spunea „rău”, în puncte procentuale (de la 5% la "
     "8% sunt 3 puncte), întâi pe 2017–2021, apoi pe 2022–2026. Plus înseamnă că semnul a ajutat, minus că a încurcat "
     "(a mers invers); sub 1,5 puncte nu se deosebește de întâmplare. Nicio regulă nu se schimbă după asta: ar fi o "
     "alegere făcută după ce am văzut rezultatul; se judecă numai pe ce urmează, prin forecasturile T1–T4.",
     "Orizontul: de la câteva săptămâni la un an, pe prețul de închidere al fiecărei zile de bursă (o „ședință”; un an "
     "are cam 250). Mișcările din timpul zilei nu intră: forecasturile pe câteva ore au fost respinse (15.11.2026).",
     "Cum se citește un grafic cu lumânări: fiecare lumânare e o zi de bursă; corpul merge de la prețul de deschidere la "
     "cel de închidere, verde când închiderea e mai sus, roșu când e mai jos; firul de sus atinge cel mai mare preț al "
     "zilei, cel de jos cel mai mic. Sub ele, bara cu cât s-a tranzacționat, cu aceeași culoare.",
     "Fiecare indicator e explicat întâi în cuvinte; numele lui standard, din cărțile și platformele de analiză tehnică, "
     "și formula stau la urmă, în paranteză. Exemplele pe o firmă stau pe pagina firmei, în analiza ei, scrisă de "
     "program din prețurile fiecărei zile; Manualul rămâne general. Pragurile de la „ce e bine, ce e semnal de alarmă” "
     "sunt repere ale meseriei, nu reguli încercate pe BVB: tot ce iese de aici e „exercițiu, netestat” până trece "
     "proba pe trecut."),
    (
        Sectiune(
            "Trendul: încotro merge prețul pe termen lung",
            "Direcția prețului pe câteva luni (trendul) și cât de hotărâtă e. Un titlu e „în urcare” când prețul stă "
            "peste media lui pe ultimele 200 de zile de bursă și media crește; „în coborâre”, invers; altfel, „fără "
            "direcție”.",
            "E regula cu cele mai multe probe în studii și schimbă direct decizia: a cumpăra împotriva trendului lung "
            "cere un motiv fundamental tare, iar a ține un titlu care a intrat în coborâre cere o verificare.",
            ("media pe 200 de zile: media prețurilor de închidere din ultimele 200 de zile de bursă (cam 10 luni); "
             "netezește zgomotul de la o zi la alta și arată direcția lungă; „media crește” = e mai sus decât acum o "
             "lună (20 de zile de bursă). La fel, media pe 50 de zile (cam două luni și jumătate). Media exponențială "
             "dă mai multă greutate zilelor recente. Se socotește pe " + _TR + " (200-day simple moving average, SMA; "
             "exponential moving average, EMA; trend following)",
             "încrucișarea mediilor: ziua în care media scurtă (50) trece peste cea lungă (200), „crucea de aur”, semn "
             "de urcare, sau sub ea, „crucea morții”, semn de coborâre (golden cross, death cross)",
             "trendul pe săptămâni, o a doua privire, de mai departe: aceeași regulă pe prețul de la sfârșitul fiecărei "
             "săptămâni, cu media pe 40 de săptămâni (cam aceleași 10 luni); numai informație, alături (weekly trend, "
             "multiple time frame analysis)",
             "vârfurile și fundurile: într-o urcare sănătoasă, fiecare vârf și fiecare fund sunt mai sus decât cele "
             "dinainte; liniile de trend unesc fundurile (în urcare) sau vârfurile (în coborâre) (teoria lui Dow: higher "
             "highs, higher lows; trendlines)",
             "MACD: diferența dintre o medie scurtă a prețului (12 zile) și una mai lungă (26 de zile); când diferența "
             "crește, urcarea prinde viteză. Se compară cu propria ei medie pe 9 zile (linia de semnal): MACD peste ea "
             "înseamnă că impulsul crește (Moving Average Convergence Divergence, Appel; MACD = EMA pe 12 − EMA pe 26, "
             "linia de semnal = EMA pe 9 a MACD)",
             "DMI și ADX: cât de hotărât e trendul, oricare ar fi direcția. +DI măsoară cât urcă cele mai mari prețuri "
             "ale zilelor, −DI cât coboară cele mai mici; ADX, de la 0 la 100, spune cât de tare trage una dintre ele: "
             "sub 20, prețul se plimbă fără direcție; peste 25, are o direcție hotărâtă (Directional Movement Index, "
             "Average Directional Index, Wilder, 1978; +DI și −DI împărțite la ATR și netezite pe 14 zile; ADX = media "
             "pe 14 a lui |+DI − −DI| / (+DI + −DI) × 100)",
             "Parabolic SAR: un prag care urmărește prețul, câte un punct pe zi, sub preț când urcă și peste el când "
             "coboară; se apropie de preț tot mai repede, iar când prețul îl atinge, trendul se socotește întors (Wilder, "
             "1978; „stop and reverse”, oprește și întoarce; pasul crește de la 0,02 la 0,20 din distanță, cu 0,02 la "
             "fiecare maxim nou)",
             "norul Ichimoku: o privire de ansamblu asupra trendului, din cele mai mari și cele mai mici prețuri pe 9, "
             "26 și 52 de zile, desenată ca un nor pe grafic; folosit mult în Asia; numai pe grafic (Ichimoku Kinko Hyo)",
             "sursa: istoricul ședințelor BVB (date/piata/bvb/actiuni/«SIMBOL».csv) și dividendele (dividende.json)"),
            ("urcare: prețul (cu dividendele) peste media pe 200 de zile, iar media mai sus decât acum 20 de zile de "
             "bursă (cam o lună)",
             "coborâre: prețul sub media pe 200 de zile, iar media mai jos decât acum 20 de zile de bursă",
             "fără direcție: ADX sub 20, oricum ar sta prețul (atunci Parabolic SAR și încrucișările se întorc des și dau "
             "semnale false); tot așa când prețul și panta mediei nu se potrivesc, sau cu mai puțin de 220 de zile de "
             "istoric",
             "regula se uită numai la ultima zi, fără confirmare; media pe 50, +DI și −DI se văd pe grafic, dar nu intră "
             "în ea: pe regula aceasta s-a făcut proba pe trecut de mai jos"),
            (),
            pe_bvb=("„titlul e în urcare”: a încurcat pe ambele perioade, −1,6 și −1,6 puncte: după zilele în urcare a "
                    "urmat mai puțin decât după celelalte",
                    "„media pe 50 peste cea pe 200”: nimic (−0,2 și 0,0); „MACD peste linia de semnal” (+0,3 și +0,1) și "
                    "„Parabolic SAR sub preț” (+0,1 și +0,5): în direcția bună, dar prea puțin ca să se deosebească de "
                    "întâmplare")),
        Sectiune(
            "Impulsul: cât a urcat în ultimele luni, față de restul bursei",
            "Impulsul: cât a urcat sau a coborât titlul în ultimele luni. Puterea relativă: același lucru, comparat cu "
            "toată bursa (BET) și cu firmele din același domeniu.",
            "A doua idee cu probe în studii: titlurile care au urcat în ultimele 3–12 luni tind să mai urce câteva "
            "luni, iar cele care au coborât, să mai coboare. Puterea relativă arată și dacă un titlu bun pe cifre e "
            "ocolit de piață.",
            ("impulsul 12−1: cât a urcat titlul de acum 12 luni până acum o lună; ultima lună se lasă afară, fiindcă pe "
             "o lună prețurile tind să se întoarcă. La fel pe 3 și pe 6 luni; pe " + _TR + " (12-1 momentum, Jegadeesh "
             "și Titman, 1993; = prețul de acum o lună / prețul de acum 12 luni − 1)",
             "viteza schimbării: cât s-a schimbat prețul față de acum un număr de zile (Rate of Change, ROC = prețul de "
             "azi / prețul de acum n ședințe − 1)",
             "puterea relativă: cât a urcat titlul minus cât a urcat BET în aceeași perioadă; la fel față de firmele "
             "din domeniu, lista din fișierul firmei, aceeași ca la analiza fundamentală (relative strength; nu e "
             "RSI-ul de la oscilatori, deși numele seamănă)",
             "sursa: istoricul ședințelor BVB; BET din rapoartele lunare bvb.ro (bet-indici.json)"),
            ("bine: impulsul 12−1 pe plus și peste al BET",
             "alarmă: impulsul pe minus pe 12 luni, sau un titlu care rămâne mult în urma bursei și a domeniului",
             "impulsul se poate întoarce brusc după urcări mari (pe 3 luni pe minus, pe 12 pe plus): semn de oboseală"),
            (),
            pe_bvb=("„a urcat în ultimul an” (impulsul 12−1 pe plus): a încurcat, invers decât spun studiile, −1,1 și "
                    "−3,1 puncte",
                    "„a urcat în 12 luni mai mult decât BET cu dividende (BET-TR)”: +1,7, apoi −1,5, s-a întors de la o "
                    "perioadă la alta; „a urcat în ultimele 3 luni”: −0,9, apoi +0,3, nimic")),
        Sectiune(
            "Riscul: cât de tare se clatină prețul și cât poate să cadă",
            "Cât de tare se mișcă prețul de la o zi la alta (volatilitatea), cât a căzut cel mai mult de la un vârf "
            "(căderea maximă) și cât se mișcă odată cu bursa (beta).",
            "Nu spune încotro merge prețul, dar spune cât de mare poate fi poziția fără să te sperie o cădere obișnuită "
            "și unde e un prag de ieșire realist: un prag mai strâns decât mișcarea obișnuită a titlului te scoate fără "
            "motiv.",
            ("volatilitatea: cât de mult se mișcă prețul de obicei, spusă ca procent pe an; 20% înseamnă că, într-un an "
             "obișnuit, prețul se abate cam cu o cincime în sus sau în jos (historical volatility, annualized = abaterea "
             "standard a randamentelor zilnice, logaritmice, × √252)",
             "ATR: cât se mișcă titlul de obicei într-o zi, în lei, cu salturile de peste noapte cu tot (Average True "
             "Range, Wilder, 1978 = media netezită pe 14 ședințe a celui mai mare dintre: maximul − minimul zilei, "
             "|maximul − închiderea de ieri|, |minimul − închiderea de ieri|)",
             "benzile: un culoar în jurul mediei pe 20 de zile, lat cât se mișcă de obicei prețul; un culoar care se "
             "strânge anunță de obicei o mișcare mare, fără să spună încotro (Bollinger Bands = media pe 20 ± 2 abateri "
             "standard; Keltner Channels = media exponențială pe 20 ± 2 × ATR pe 10; „squeeze”)",
             "căderea maximă: cea mai mare scădere de la un vârf până la fundul de după, pe " + _TR + " (maximum "
             "drawdown)",
             "beta: cât se mișcă titlul, de obicei, când bursa se mișcă cu 1%; peste 1, mai tare decât bursa; sub 1, "
             "mai liniștit (beta = covarianța randamentelor zilnice ale titlului cu ale BET / varianța BET)",
             "pragul de ieșire: prețul sub care vinzi ca să oprești pierderea; pus sub cel mai jos preț recent, la 2–3 "
             "mișcări obișnuite de o zi distanță, ca să nu te scoată o zi obișnuită (ATR stop, trailing stop; sau "
             "Parabolic SAR, care urcă singur)"),
            ("bine: volatilitate stabilă, căderile trecute recuperate",
             "alarmă: volatilitatea care crește brusc (de obicei, în coborâri), o cădere de la vârf mai mare decât a "
             "bursei în aceeași perioadă"),
            (),
            pe_bvb=("„titlul e printre cele mai liniștite” (volatilitatea în treimea cea mai mică): −0,2, apoi +1,6, "
                    "s-a întors; riscul spune cât de tare se mișcă prețul, nu încotro",)),
        Sectiune(
            "Piața din jur: încotro merge toată bursa",
            "Direcția întregii burse (BET, indicele celor mai mari firme de la București) și cât de largă e mișcarea: "
            "câte titluri urcă odată cu ea.",
            "Când toată bursa coboară, cele mai multe titluri coboară cu ea, oricât de bune ar fi. O bursă care urcă pe "
            "puține titluri mari e mai fragilă decât una care urcă pe toate. Economia o judecă "
            "[[/manual?capitol=macro|analiza macro]]; aici se judecă numai prețul.",
            ("direcția bursei: aceeași regulă ca la titlu (BET față de media lui pe 200 de zile și dacă media crește), "
             "fără ADX, fiindcă la BET nu avem cel mai mare și cel mai mic preț al zilei. BET vine din buletinul lunar "
             "bvb.ro, deci cu până la o lună și jumătate în urmă; între buletine, direcția se citește și pe ETF-ul pe "
             "BET (TVBETETF, un fond care cumpără tot BET-ul, cu dividendele), zilnic, cu numele lui la vedere",
             "lățimea bursei: câte din titlurile descărcate zilnic (acțiuni și ETF-uri BVB cu cel puțin 200 de zile de "
             "istoric) stau peste propria medie pe 200 de zile (market breadth, percent of stocks above their 200-day "
             "moving average)",
             "câte titluri au urcat și câte au coborât în ultima zi de bursă (advance–decline)",
             "sursa: BET din rapoartele lunare bvb.ro (bet-indici.json); istoricul ședințelor fiecărui titlu"),
            ("bine: BET peste media lui pe 200 de zile, care crește, și mai mult de jumătate din titluri peste media lor",
             "alarmă: BET urcă, dar tot mai puține titluri sunt peste media lor (urcarea se sprijină pe câteva titluri "
             "mari)"),
            (),
            pe_bvb=("„toată bursa e în urcare”: a încurcat, −6,6 și −4,1 puncte; dar e aceeași stare pentru toate "
                    "titlurile într-o zi, deci miile de zile vin din câteva perioade de piață",
                    "„cel puțin 60 din 100 de titluri peste media lor”: −1,3, apoi +0,2, nimic")),
        Sectiune(
            "Evenimentele: zilele care mută prețul dintr-un motiv știut",
            "Zilele în care prețul se mișcă dintr-un motiv știut: ziua de la care dividendul nu se mai primește (data "
            "ex-dividend), rezultatele financiare, zilele care încep cu un salt față de închiderea de ieri.",
            "Căderea din ziua ex-dividend e mecanică (firma a dat bani din ea), nu un semnal: lăsată în cifre, face o "
            "firmă care împarte mult să pară în coborâre. Reacția la rezultate e semnal în studii: tinde să continue "
            "câteva săptămâni în aceeași direcție (Bernard și Thomas, 1989).",
            ("data ex-dividend și dividendul pe acțiune (dividende.json, bvb.ro); în ziua aceea prețul scade cam cu "
             "dividendul, mecanic (ex-dividend date; căderea ≈ dividendul / prețul de ieri)",
             "reacția la rezultate: cât a urcat sau a coborât prețul în ziua de după raport și în următoarele 20 de "
             "zile, față de BET (post-earnings-announcement drift, PEAD)",
             "saltul la deschidere: ziua începe cu cel puțin 3% peste sau sub închiderea de ieri (opening gap, gap up / "
             "gap down = deschiderea / închiderea de ieri − 1)",
             "sezonul: lunile în care firmele de stat plătesc dividende (iunie–iulie); descris, nu se socotește "
             "(seasonality)",
             "sursa: istoricul ședințelor BVB, dividendele, calendarul financiar bvb.ro"),
            ("bine: rezultate primite cu urcare, cu mulți bani tranzacționați",
             "alarmă: cădere cu mulți bani tranzacționați după rezultate; un salt în jos la deschidere pe care prețul nu-l "
             "recuperează în câteva zile"),
            (),
            pe_bvb=("„prețul a urcat cu cel puțin 3% după rezultate”: +2,3, apoi −5,6, s-a întors (pe 2022–2026, după "
                    "o reacție bună a urmat mai puțin)",
                    "„un salt în sus la deschidere în ultimele 20 de zile”: +0,8, apoi +5,5; pe 2017–2021 și zilele cu "
                    "salt în jos au mers peste o zi oarecare, deci nu se poate spune nimic sigur")),
        Sectiune(
            "Nivelurile: prețurile la care titlul s-a oprit înainte",
            "Prețurile la care titlul s-a oprit înainte: din cădere (suportul, ca o podea) sau din urcare (rezistența, ca "
            "un tavan); cel mai mic și cel mai mare preț din ultimul an; nivelurile Fibonacci.",
            "Folosite mai ales la prețul ordinului, nu la alegerea titlului: un ordin de cumpărare lângă un suport, unul "
            "de vânzare sub o rezistență. Mulți le urmăresc, de aceea uneori se adeveresc singure.",
            ("suportul și rezistența, găsite de program: prețurile la care titlul s-a întors de cel puțin două ori (la "
             "±1%): un fund (cel mai mic preț din 5 zile în stânga și 5 în dreapta) pentru suport, un vârf pentru "
             "rezistență (support and resistance); și prețurile la care s-a tranzacționat cel mai mult (profilul "
             "volumului: valoarea tranzacțiilor pe trepte de preț; volume profile)",
             "cel mai mic și cel mai mare preț din ultimele 52 de săptămâni și cât e prețul de azi sub maxim; în "
             "studii, titlurile aproape de maximul anului au mers mai bine (George și Hwang, 2004; 52-week high; "
             "distanța = prețul / maximul − 1); vezi și termenii de pe „Portofoliu”",
             "nivelurile Fibonacci: după o urcare de la A la B, prețurile la care se spune că o scădere se oprește: "
             "înapoi cu 23,6%, 38,2%, 50%, 61,8% sau 78,6% din drum (Fibonacci retracement); probe slabe: un studiu City "
             "University (2006) a găsit întoarceri la aceste niveluri mai rar decât la întâmplare, un test pe 102 "
             "titluri le-a găsit eșuate în ~63 din 100 de cazuri",
             "numerele rotunde (80, 90, 100 de lei), unde mulți pun ordine; descrise, nu se socotesc (round numbers); "
             "punctul pivot, un preț de referință pentru ziua următoare (pivot point = (maximul + minimul + închiderea "
             "zilei) / 3)",
             "sursa: istoricul ședințelor BVB, prețul de pe ecran (fără dividende adunate)"),
            ("bine: un suport ținut de mai multe ori, cu mulți bani tranzacționați la atingere",
             "alarmă: un suport rupt cu mulți bani tranzacționați devine de obicei rezistență (podeaua devine tavan)"),
            (),
            ("pp_min_max",),
            pe_bvb=("„prețul e la cel mult 5% sub maximul anului”: a încurcat, invers decât George și Hwang, −10,3 și "
                    "−4,9 puncte (puține zile departe de maxim, deci cifra se mișcă mult)",
                    "„prețul e chiar deasupra unui suport” (+0,1 și +0,6) și „lângă un nivel Fibonacci, după o urcare” "
                    "(+0,5 și +1,2): în direcția bună, dar prea puțin ca să se deosebească de întâmplare")),
        Sectiune(
            "Volumul: câți bani se tranzacționează",
            "Cât s-a tranzacționat, față de obicei, și dacă banii intră în titlu sau ies din el. Aici intră și "
            "„punctul de întoarcere” (capitularea): după o cădere lungă, o zi cu tranzacții de câteva ori peste "
            "obicei, în care vând și ultimii speriați.",
            "O urcare pe care o cumpără mulți e mai credibilă decât una din câteva ordine. Lichiditatea ca risc (cât "
            "de ușor ieși) stă în analiza fundamentală; aici volumul e martorul mișcării.",
            ("volumul față de obicei: cât s-a tranzacționat azi, în lei, față de o zi obișnuită din ultimele 50 "
             "(relative volume, RVOL = valoarea de azi / mediana pe 50 de ședințe)",
             "OBV, banii pe direcție: adună valoarea zilelor de urcare și o scade pe a zilelor de coborâre; dacă urcă "
             "în timp ce prețul stă, se adună cumpărători (On-Balance Volume, Granville)",
             "acumularea / distribuirea: la fel, dar fiecare zi cântărește după unde a închis prețul între cel mai mic "
             "și cel mai mare preț al zilei: aproape de sus, cumpărare; aproape de jos, vânzare (Accumulation/"
             "Distribution Line, Chaikin)",
             "MFI, presiunea banilor: un număr de la 0 la 100 care compară banii din zilele de urcare cu cei din zilele "
             "de coborâre, pe ultimele 14 zile; sub 20, vânzare puternică; peste 80, cumpărare puternică (Money Flow "
             "Index = RSI-ul de la oscilatori, socotit pe prețul tipic × valoare)",
             "capitularea, regula noastră: prețul (cu dividende) cu cel puțin 20% sub maximul anului, o zi de cel puțin "
             "−3% și tranzacții de cel puțin 3 ori cât într-o zi obișnuită din ultimele 50; fundul se recunoaște sigur "
             "numai după, iar pentru prag nu există un studiu riguros (3–5 ori e o regulă din practică) (capitulation, "
             "selling climax; Edwards și Magee)",
             "sursa: istoricul ședințelor BVB (valoarea, în lei, fiindcă numărul de acțiuni se schimbă la împărțiri)"),
            ("bine: urcări cu mulți bani tranzacționați, coborâri cu puțini, OBV care urcă",
             "alarmă: urcări cu puțini bani, coborâri cu mulți, OBV care coboară în timp ce prețul urcă"),
            (),
            pe_bvb=("„presiunea banilor sub 20” (MFI): a ajutat pe ambele perioade, +1,6 și +1,3 puncte",
                    "„o capitulare în ultimele 20 de zile”: a ajutat, +5,1, apoi +1,0 (puține zile)",
                    "„OBV în urcare”: −1,5, apoi 0,0, nimic")),
        Sectiune(
            "Figurile: formele pe care le desenează prețul pe grafic",
            "Forme pe care le face prețul pe grafic și care, după meserie, anunță o întoarcere sau o continuare: "
            "cap-umeri, dublu vârf și dublu fund (întoarcere), triunghiuri, dreptunghiuri, steaguri și pene "
            "(continuare); și lumânările japoneze cu nume (ciocanul, învăluirea, steaua), forme de una până la trei zile.",
            "Sunt cele mai cunoscute unelte ale analizei tehnice și mulți le urmăresc. Le găsim cu programul, după o "
            "regulă scrisă, ca să se poată număra pe trecut și să nu depindă de ochiul cuiva.",
            ("cum le găsește programul: netezește prețul, caută vârfurile și fundurile, apoi forma lor; de exemplu, "
             "cap-umeri = trei vârfuri, cel din mijloc (capul) cel mai înalt, cele de margine (umerii) cam la aceeași "
             "înălțime (±1,5%), cu fundurile dintre ele apropiate (linia gâtului) (după Lo, Mamaysky și Wang, 2000; "
             "chart patterns: head and shoulders, double top / bottom, triangles, rectangles, flags, pennants, wedges)",
             "ținta după meserie: înălțimea figurii, adăugată de la locul unde prețul iese din ea (measured move)",
             "lumânările cu nume, regula noastră (butonul „Lumânări cu nume” al graficului): „după coborâre” = închiderea "
             "de ieri sub media ei pe 10 zile; ciocanul = după coborâre, firul de jos cel puțin de 2 ori corpul, firul "
             "de sus cel mult 10% din drumul zilei (omul spânzurat, aceeași formă după urcare); învăluirea = după "
             "coborâre, ieri roșie, azi verde, cu corpul care îl cuprinde pe al lui ieri (de vânzare, în oglindă); steaua "
             "dimineții = trei zile: una roșie mare, una cu corp mic sub ea, una verde care închide peste mijlocul celei "
             "dintâi (steaua serii, în oglindă). Pe BVB deschiderea e des chiar închiderea de ieri, deci regula cere „la "
             "sau sub”, nu gol între zile (candlestick patterns: hammer, hanging man, bullish / bearish engulfing, "
             "morning / evening star)",
             "probele: Lo, Mamaysky și Wang (2000) găsesc că unele figuri aduc informație (dublul vârf și cap-umeri, mai "
             "ales, înaintea coborârilor); Osler (1998) găsește cap-umeri neprofitabil în tranzacționare; la lumânările "
             "cu nume, amestecate: Caginalp și Laurent (1998) găsesc putere de prognoză la figurile de trei zile pe "
             "acțiunile S&P 500, Marshall, Young și Rose (2006) nu găsesc valoare pe acțiunile Dow Jones",
             "sursa: istoricul ședințelor BVB, prețul de pe ecran"),
            ("o figură contează numai după ce prețul a ieșit din ea (a trecut de linia ei), de preferat cu mulți bani "
             "tranzacționați",
             "figurile neterminate nu sunt semnal"),
            (),
            pe_bvb=("figurile și lumânările n-au intrat în probă: pe BVB, neprobate. Se pot căuta (programul le găsește pe "
                    "fiecare titlu), dar proba pe trecutul bursei s-a închis: un semn adăugat acum pe aceleași zile ar fi "
                    "ales după ce s-a văzut rezultatul, deci se judecă numai înainte, în jurnal, cu planul scris întâi. "
                    "Câștigul ar fi oricum mic: sunt zeci de lumânări cu nume, iar câteva ar părea că merg numai din "
                    "întâmplare",
                    "pe pagina firmei: ce a urmat după ele pe istoria titlului, ca număr de cazuri, lângă o zi oarecare")),
        Sectiune(
            "Oscilatorii: a urcat sau a coborât prea repede?",
            "Indicatori care răspund la o întrebare: a urcat sau a coborât prețul prea repede în ultimele câteva "
            "săptămâni? Se mișcă între două margini (de obicei, de la 0 la 100), de aceea li se spune oscilatori. "
            "Aproape de marginea de sus, titlul se spune „supracumpărat”: a urcat repede, mulți au cumpărat deja. "
            "Aproape de cea de jos, „supravândut”: a coborât repede, mulți au vândut deja. De acolo, prețul se "
            "întoarce des, măcar puțin.",
            "În studii, probe slabe; folosiți ca să nu cumperi după câteva zile de urcare bruscă și ca să vezi când o "
            "mișcare își pierde puterea. Pe BVB însă, RSI-ul e singurul semn care a ajutat limpede pe ambele perioade "
            "(mai jos, „Ce a arătat proba pe BVB”).",
            ("RSI, indicele puterii relative: un număr de la 0 la 100 care compară cât a urcat prețul în zilele de "
             "urcare cu cât a coborât în zilele de coborâre, pe ultimele 14 zile. 100 = numai urcări; 0 = numai "
             "coborâri; 50 = la egalitate. Peste 70, a urcat prea repede (supracumpărat); sub 30, a coborât prea repede "
             "(supravândut). Exemplu: dacă în 14 zile urcările au adunat 6 lei și coborârile 2 lei, RSI = 100 − 100 / "
             "(1 + 6 / 2) = 75, supracumpărat. Formula: RSI = 100 − 100 / (1 + media urcărilor / media coborârilor), "
             "netezite pe 14 ședințe (Wilder, 1978) (Relative Strength Index; overbought, oversold)",
             "divergența: prețul face un vârf mai sus decât cel dinainte, dar RSI unul mai jos: urcarea pierde din "
             "putere; invers la funduri: prețul mai jos, RSI mai sus, coborârea slăbește; pe ultimele două vârfuri sau "
             "funduri din 60 de zile (RSI divergence, bearish / bullish)",
             "stocasticul: unde e prețul de azi între cel mai mic și cel mai mare preț din ultimele 14 zile, de la 0 "
             "(la minim) la 100 (la maxim); peste 80 și sub 20, la margini (Stochastic Oscillator, Lane; %K = "
             "(închiderea − minimul pe 14) / (maximul pe 14 − minimul pe 14) × 100; %D = media pe 3 a lui %K)",
             "Williams %R: același lucru, socotit de sus, de la −100 la 0; CCI: cât de departe e prețul de media lui pe "
             "20 de zile, față de cât se depărtează de obicei; peste +100 sau sub −100, departe (Williams %R = %K − 100; "
             "Commodity Channel Index, Lambert, 1980 = (prețul tipic − media lui pe 20) / (0,015 × abaterea medie))",
             "sursa: istoricul ședințelor BVB"),
            ("semnal: o divergență, nu doar o margine atinsă: când titlul urcă hotărât, RSI poate sta săptămâni peste 70",
             "oscilatorii se contrazic des; se citesc împreună cu trendul"),
            (),
            pe_bvb=("„RSI sub 30” (a coborât prea repede): cel mai limpede semn al probei, a ajutat pe ambele perioade, "
                    "+4,4 și +3,6 puncte; în zilele cu RSI sub 30, câștigul pe trei luni a fost cu 2,7 puncte peste o "
                    "zi oarecare (796 de zile, pe 20 de titluri), iar peste 70, cu 0,9 sub",
                    "„stocasticul sub 20”: a ajutat, mai slab, +0,4 și +1,0",
                    "un singur semn nu face o regulă: nu se putea ști dinainte că tocmai el va ieși; se judecă numai pe "
                    "ce urmează")),
        Sectiune(
            "Ce se pomenește, dar nu se folosește",
            "Valurile Elliott (ideea că bursa urcă în cinci valuri și coboară în trei), ciclurile de timp și unghiurile "
            "Gann.",
            "Le întâlnești în analizele altora. Nu le folosim fiindcă fiecare analist le numără altfel: nu au o regulă "
            "care să dea același rezultat la oricine, deci nu se pot încerca pe trecut.",
            ("nicio cifră: se explică numai, ca să le recunoști (Elliott Wave Theory; time cycles; Gann angles)",),
            ("o analiză care se sprijină numai pe ele nu se poate verifica",),
            ()),
    ),
    ("Cum se folosește: întâi direcția și impulsul (primele două întrebări), apoi riscul, ca să știi cât cumperi și "
     "unde ieși, apoi nivelurile, ca să alegi prețul ordinului. Oscilatorii și figurile vin la urmă. Analiza pe o "
     "firmă stă pe pagina ei, scrisă de program din prețurile fiecărei zile. Scorul tehnic și regula de intrare și "
     "ieșire n-au trecut proba pe trecut: semnele rămân fără puncte, ca descriere.",))

# Diversificarea contului (propunerea validată de autor, 17.11.2026: un document de lucru privat;
# codul, `diversificare.py`; proba, `diversificare_proba.py` (scos, eticheta git `inainte-de-curatenie`))
DIVERSIFICARE = Capitol(
    "diversificare", "Diversificarea contului",
    ("Diversificarea înseamnă să nu ții tot riscul într-un singur loc: dacă un titlu cade, celelalte să nu cadă toate "
     "odată. E o însușire a contului, nu a unei firme: aceeași acțiune e o alegere bună sau proastă pentru risc după "
     "ce mai ai în cont. De aceea nu intră în niciun scor al firmei; are pagina ei, "
     "[[/ponderi|„Ponderi”]] (din 18.11.2026; înainte, pe prima pagină), și un rând pe pagina companiei, la „Poziția ta”, în rândul "
     "„Dacă mai cumperi”.",
     "Toate cifrele se refac la fiecare deschidere a paginii, din pozițiile citite din contul brokerului. Nu sunt "
     "recomandări de cumpărare: spun cât de împărțit e riscul, nu dacă un titlu e bun."),
    (
        Sectiune(
            "Cum e împărțit contul și cât cântărește fiecare titlu",
            "Partea banilor, a titlurilor Fidelis și a acțiunilor din valoarea contului; apoi partea fiecărui titlu din "
            "acțiuni, cu ce ai și prin ETF-ul pe BET.",
            "Un titlu care cântărește mult hotărăște singur soarta contului. Un ETF pe BET pare „un titlu”, dar e o "
            "bucățică din fiecare firmă din BET: dacă ții și TGN, și ETF-ul, ai de fapt mai mult TGN decât pare.",
            ("valoarea unei poziții = cantitatea × prețul de piață din platformă (marketPrice); banii = cash-ul din "
             "API brokerului",
             "partea titlului = (ținut direct + valoarea ETF-ului pe BET × ponderea titlului în BET) / partea de "
             "acțiuni (privirea prin fond); numai ETF-ul TVBETETF se desparte, cu ponderile BET de pe bvb.ro "
             "(date/piata/bvb/bet.json)"),
            ("limita: un titlu, cu ce are prin ETF, cel mult 20% din partea de acțiuni; peste ea, semnul ⚠ lângă cifră",
             "limita e alegerea agentului, aprobată de autor: spune cât ai pus într-un loc, nu ce va face prețul"),
            ()),
        Sectiune(
            "Câte titluri cântăresc de fapt",
            "Numărul efectiv de titluri: câte titluri egale ar avea același grad de împărțire.",
            "Zece titluri în care unul ține 90% din bani nu sunt zece, ci aproape unul. Numărul efectiv spune asta "
            "dintr-o cifră.",
            ("numărul efectiv = 1 / Σ (partea titlului)²; 7 titluri egale dau 7, unul singur dă 1",
             "se arată și cu ETF-ul socotit ca un singur titlu, ca să se vadă cât adaugă despărțirea lui"),
            ("cu cât e mai aproape de numărul titlurilor ținute, cu atât banii sunt mai egal împărțiți",),
            ()),
        Sectiune(
            "Titlurile care urcă și coboară împreună",
            "Grupurile de acțiuni care, în ultimii doi ani, s-au mișcat în aceleași săptămâni; partea din acțiunile "
            "tale care stă în fiecare grup.",
            "Două firme diferite care urcă și coboară împreună nu împart riscul: cad în aceeași săptămână. Eticheta de "
            "industrie nu ajunge; se vede din prețuri.",
            ("corelația = cât de des urcă și coboară două titluri în aceeași săptămână (Pearson, de la −1 la 1), pe "
             "randamentele săptămânale ale ultimilor doi ani, din istoricul ajustat din API",
             "grupurile: se unesc pe rând titlurile cu cea mai mare corelație medie între ele, cât timp ea e cel puțin "
             "0,50 (legare medie); numai acțiunile, grupurile cu cel puțin două (corelatie_actiuni.py)",
             "partea grupului = Σ părțile membrilor, cu ETF-ul despărțit"),
            ("limita: un grup cel mult 40% din partea de acțiuni; peste ea, semnul ⚠",
             "grupurile depind de metodă și se schimbă de la o lună la alta; în crize, aproape toate titlurile scad "
             "împreună"),
            ()),
        Sectiune(
            "Pierderea într-o săptămână rea",
            "Cât ar pierde contul de azi într-o săptămână rea, cam una din 20, ca cele din ultimii doi ani.",
            "Spune în lei cât te poate costa o săptămână rea, ca să știi dinainte dacă o poți răbda. Socotită pe "
            "contul întreg, arată și cât te ajută împărțirea: titlurile nu cad toate în aceeași săptămână.",
            ("pozițiile de azi trecute prin fiecare din ultimele 104 săptămâni încheiate: pierderea săptămânii = "
             "−Σ suma titlului × randamentul lui în săptămâna aceea (simulare istorică)",
             "pierderea într-o săptămână rea = a șasea cea mai mare pierdere din 104 (percentila 5%; valoarea la risc, VaR 95%, pe o săptămână); alături, cea mai mare",
             "banii și Fidelis, cu pierdere zero; prețul săptămânii = închiderea ajustată din ultima zi cu tranzacții",
             "cât scade riscul din împărțire = 1 − pierderea contului / suma pierderilor "
             "fiecărui titlu singur, fiecare în săptămâna lui rea"),
            ("proba pe trecut, trecută: pe 16.400 de conturi închipuite, 2019–2025, pierderea estimată într-o săptămână rea a fost "
             "depășită în anul următor în 6,0% din săptămâni (51.241 din 852.800; 6,3% pe 2019–2022, 5,5% de la 2023), "
             "aproape de cele 5% așteptate",
             "nu cuprinde crizele de dinainte de ultimii doi ani; ajustarea e fără dividende, deci săptămâna "
             "ex-dividend apare ca pierdere"),
            ()),
        Sectiune(
            "Nota unei cumpărări",
            "Ce face o cumpărare nouă cu riscul contului, față de aceeași sumă pusă în ETF-ul pe BET.",
            "Cu bani din cont, orice cumpărare de acțiuni mărește riscul (banii nu pierd niciodată). Întrebarea "
            "utilă e dacă îl mărește mai puțin sau mai mult decât piața întreagă, cea mai simplă diversificare pe care "
            "o poți cumpăra.",
            ("suma: cea din regula de intrare (pierderea până la prag ≤ 1% din valoarea netă a contului), sau cea scrisă "
             "în casetă",
             "Δ_A = pierderea într-o săptămână rea cu suma în titlu − cea de acum; Δ_B = la fel, cu suma în ETF-ul pe BET",
             "„adaugă varietate”: Δ_A ≤ Δ_B − 10% × |Δ_B| și nicio limită depășită; „concentrează”: Δ_A ≥ Δ_B + "
             "10% × |Δ_B| sau titlul ori grupul lui trec de limită; altfel „ca piața”"),
            ("proba pe trecut, netrecută: după „adaugă varietate”, cumpărarea a avut în anul următor o pierdere "
             "într-o săptămână rea mai mică decât ETF-ul în 3.015 din 5.717 cazuri (52,7%); după „concentrează”, mai mare în 5.017 "
             "din 9.669 (51,9%); pragul era 60%. Nota nu spune dinainte care cumpărare va fi mai riscantă",
             "nu se caută alte praguri pe același istoric; nota rămâne, cu mențiunea, fiindcă limitele ei spun cât "
             "ai pus într-un loc"),
            ()),
        Sectiune(
            "Cât din standard atingi",
            "Cât pierd acțiunile tale într-o săptămână rea, față de aceeași sumă pusă toată în ETF-ul pe BET, "
            "standardul.",
            "Cifrele de mai sus (părțile, numărul efectiv, grupurile) nu spun singure dacă împărțirea e bună sau rea: "
            "le lipsește un reper. Reperul e cea mai simplă diversificare pe care o poți cumpăra dintr-un singur "
            "ordin, ETF-ul pe BET. Un cont poate părea împărțit pe hârtie și totuși să piardă mai mult decât piața; "
            "cifra în lei arată asta.",
            ("standardul = aceeași sumă de acțiuni (cu ETF-urile tale cu tot), toată în TVBETETF; pierderea lui "
             "într-o săptămână rea se socotește ca a ta, pe aceleași 104 săptămâni",
             "cât din standard atingi = pierderea standardului / pierderea acțiunilor tale, într-o săptămână rea, × 100",
             "banii și Fidelis nu intră: standardul e un ETF de acțiuni, iar un cont cu mulți bani ar ieși „peste "
             "piață” numai pentru că are bani"),
            ("100%: pierzi cât piața; peste 110%: „pierzi mai puțin decât piața într-o săptămână rea”; sub 90%: "
             "„pierzi mai mult”; între ele, „ca piața” (banda de 10% e cea a notei unei cumpărări)",
             "descrie ultimii doi ani, nu spune ce va fi: nu e probată ca prezicere și nu se probează pe același "
             "istoric (nota cumpărării, care compară tot cu ETF-ul, n-a trecut proba)",
             "nu e o notă a contului: un cont sub 100% nu e greșit dacă știi că pierzi mai mult decât piața în schimbul "
             "titlurilor alese de tine",
             "nu cuprinde crizele de dinainte de ultimii doi ani; ETF-ul nu copiază perfect indicele"),
            ()),
    ),
    ("Proba și cifrele ei: un document de lucru privat, „Rezultatele”; standardul: "
     "un document de lucru privat",))

CAPITOLE = {c.cheie: c for c in (MACRO, FUNDAMENTALA, TEHNICA, DIVERSIFICARE)}
