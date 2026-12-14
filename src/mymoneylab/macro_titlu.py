"""Scorul macro pe un titlu (cererea autorului, 16.11.2026: „să preluăm în analiza TGN și partea de macro
individualizată pe TGN: punctajele cu explicația pe scurt și, dacă un punct se schimbă față de general, punctajul
macro pe TGN va fi diferit de punctajul macro general”).

Pornește de la aceleași rânduri ca scorul general (`macro_scor.FACTORI`) și spune, pe fiecare, cum ajunge cifra la
firmă: LA_FEL (punctul general rămâne, cu motivul pe firmă) sau ZERO (canalul nu atinge firma: punctul e 0 pe toate
coloanele). Un rând schimbat schimbă scorul titlului față de cel general. Fiecare motiv trimite la secțiunea analizei
fundamentale a firmei (`docs/«SIMBOL»-analiza-fundamentala.md`) sau la măsurătoarea scrisă în motiv.

Exercițiu, netestat, ca scorul general: alegerile sunt ale agentului, pe analiza firmei și pe o măsurătoare pe
istoric, nu încercate ca semnal. Ediția: aceeași cu a scorului general."""
from __future__ import annotations

from dataclasses import dataclass

from mymoneylab import macro_scor as m

LA_FEL, ZERO = "la fel", "nu o atinge"


@dataclass(frozen=True)
class PeTitlu:
    ce: str         # `Factor.ce` al rândului general
    cum: str        # LA_FEL sau ZERO
    motiv: str      # de ce, pe scurt, cu sursa


MASURAT = ("Măsurat de noi pe 16.11.2026, pe 2016–2026: randamentele zilnice și lunare, cu dividendele adunate, din "
           "prețurile BVB (istoricul din API-ul brokerului), BET-ul din rapoartele lunare bvb.ro, S&P 500, Brent și VIX de "
           "la FRED; corelația: 1 = se mișcă identic, 0 = deloc. Aceeași măsurătoare pe BET dă cifrele din capitolul "
           "macro (zi cu zi 0,10, pe luni 0,44), iar la panică 0,75 față de 0,73 și 87 de zile cu S&P 500 −2% față "
           "de 83, cauza negăsită; de aceea TGN se compară cu BET-ul măsurat la fel. Exercițiu descriptiv, netestat "
           "ca semnal.")

TITLURI = {
    "TGN": (
        PeTitlu("dobânda BNR", LA_FEL,
                "TGN se cumpără mai ales pentru dividend, deci se compară cu depozitele și titlurile de stat: o dobândă "
                "mai mare o face mai puțin atractivă. Rata reglementată (6,94%) e fixă până în 2030, deci dobânzile mai "
                "mari nu-i aduc venit în plus până atunci (analiza, 1); ~70% din credite sunt în lei (analiza, 6)"),
        PeTitlu("inflația anuală", LA_FEL,
                "din 1.10.2025, ANRE actualizează rețeaua firmei cu o inflație fixă de 3,01% pe an (analiza, 1): "
                "costurile urcă cu inflația adevărată, actualizarea rețelei nu. Până în 2025 era invers: inflația mare "
                "urca și venitul reglementat (9,27% în 2025, analiza, 3). De aceea, pe trecut, TGN a urcat odată cu "
                "inflația (pe luni, 2016–2026, invers decât regula; măsurat 19.11.2026, tabelul de sub): e regula "
                "veche, nu cea de acum"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "25,6% din credite sunt în euro (31.12.2025), spre ~45,6% dacă se trage tot creditul nou de 300 mil. "
                "euro (analiza, 6): dobânzile din zona euro îi schimbă costul acestor credite, mai ales al celor noi"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (analiza, 6); o simte ca toată bursa, prin banii fondurilor străine, care "
                "pleacă din piețele mici când dobânzile americane urcă"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 58,51% și numește conducerea (analiza, 10); un buget strâmtorat cere dividende mari de la "
                "firmele lui (90,71% din profitul repartizabil pe 2024, analiza, 11): bine pentru dividend, rău pentru "
                "banii de investiții. Deficitul în scădere și guvernul stabil scad acest risc"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "Fitch o notează „BBB”, cu o treaptă peste țară (analiza, 6); o firmă de stat rămâne rar mult peste "
                "nota țării, deci perspectiva negativă a țării o atinge direct, prin creditele mai scumpe"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "firma se împrumută mult (3,4 mld. lei datorii nete la 31.12.2025, plus creditul nou, analiza, 6), iar "
                "creditele firmelor românești se scumpesc odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o parte din investiții s-au plătit din fonduri nerambursabile (analiza, 5); proiectele de hidrogen "
                "din planul pe 10 ani sunt încă intenții, fără finanțare decisă (analiza, 4)"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "venitul îl aprobă ANRE pe fiecare an, dar cantitățile transportate țin de industrie și de consum; "
                "firma pune scăderea cererii de gaze între riscuri (analiza, 11)"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "venituri în lei, credite în euro fără acoperire împotriva riscului valutar (analiza, 6): un leu mai "
                "slab îi scumpește ratele; pe TGN, cursul atârnă mai greu decât pe toată piața"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "pe luni, TGN urmează S&P 500 de două ori mai slab decât BET-ul (corelația 0,23, față de 0,44, 119 "
                "luni), dar după o zi cu S&P 500 −2% sau mai rău scade a doua zi mai mult: −0,49% în medie, față de "
                "−0,27% la BET (88 de zile); la panică nu e ferită (măsurat de noi; cum, sub tabel)"),
        PeTitlu("petrolul Brent", ZERO,
                "TGN nu vinde și nu cumpără petrol, iar tariful îl aprobă ANRE (analiza, 1); pe luni, legătura cu "
                "Brent e slabă: corelația 0,16, față de 0,31 la BET și 0,39 la SNP (măsurat de noi; cum, sub tabel). Ce face petrolul "
                "prin prețuri e prins în rândul inflației"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "prețul gazelor nu intră în venitul reglementat, iar echilibrarea rețelei intră și iese cu aceeași "
                "sumă, fără profit (analiza, 1); cantitățile transportate sunt în rândul creșterii economice. "
                "Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "după zilele cu VIX peste 25, TGN se mișcă aproape ca BET-ul: −0,09% pe zi în medie, față de −0,12% "
                "(362 de zile), cu salturi ceva mai mari; în zilele cu BET −2% sau mai rău, TGN a scăzut în medie "
                "2,89%, față de 3,26% (61 de zile). Dividendul mare nu o face refugiu (măsurat de noi; cum, sub tabel)"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat (consiliu independent, politică de dividend scrisă) i se aplică "
                "direct; promovarea pieței aduce banii fondurilor străine la firmele mari din BET, iar TGN e una "
                "dintre ele"),
    ),
    # SNN, 20.11.2026 (planul fișelor pe firme, pasul 5): din rapoartele citite pentru fișierul firmei
    # (`date/piata/fundamentale/SNN.json`); măsurătorile pe istoric, ca la TGN, nefăcute încă: „nemăsurat”.
    "SNN": (
        PeTitlu("dobânda BNR", LA_FEL,
                "SNN se cumpără și pentru dividend (randamentul 6,63% pe bvb.ro, 20.11.2026), deci se compară cu "
                "depozitele și titlurile de stat: o dobândă mai mare o face mai puțin atractivă. Are numerar net "
                "(datoriile nete −361,3 mil. la 30.09.2026, fișierul firmei, rândul 16), deci dobânzile mari îi aduc și "
                "venituri financiare (375,4 mil. în 2025)"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile (personalul, 842,8 mil. în 2025, cea mai mare cheltuială) urcă odată cu inflația, iar "
                "energia se vinde pe piața concurențială (raportul anual 2025, p. 386), la prețul pieței, nu indexat"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "toate creditele sunt în euro (BEI și sindicatul condus de J.P. Morgan; fișierul firmei, rândul 24), "
                "iar creditul BEI de 800 mil. euro pentru Unitatea 1, aprobat în iulie 2026, urmează: dobânzile din "
                "zona euro îi schimbă costul"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 82,50% (raportul anual 2025, p. 386) și cere dividende mari (1.179,6 mil. pe 2025, cu "
                "numerarul liber al companiei negativ după împrumuturile date filialelor și asociatului RoPower; fișierul "
                "firmei, rândul 30); Contribuția la Fondul de Tranziție "
                "Energetică (504,5 mil. în 2025) arată cât de direct o atinge bugetul"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "Fitch o notează „BBB−”, cu perspectivă negativă, care urmează ratingul țării (raportul anual 2025, "
                "p. 108–109)"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "se împrumută pentru retehnologizarea Unității 1 și pentru Unitățile 3 și 4 (raportul pe trimestrul "
                "III 2026, p. 7 și 13), iar creditele firmelor românești se scumpesc odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "proiectele mari (Unitățile 3 și 4, reactoarele mici) se sprijină pe finanțări publice și europene; "
                "cât anume, necitit"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "cererea de energie urmează economia; SNN își vinde toată producția, deci o simte prin preț mai mult "
                "decât prin cantitate"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "venituri în lei, credite în euro, acoperirea cursului nemenționată (fișierul firmei, rândul 24): un "
                "leu mai slab îi scumpește ratele"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe SNN"),
        PeTitlu("petrolul Brent", ZERO,
                "SNN nu vinde și nu cumpără petrol: produce energie în centrala nucleară, din uraniu. Ce face petrolul "
                "prin prețuri e prins în rândul inflației. Nemăsurat pe SNN"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "pe SNN, gazele scumpe urcă prețul energiei pe care o vinde (pe piață, prețul îl dă adesea energia din "
                "gaze), deci o ajută, invers decât pe toată piața; scorul are numai „la fel” și „nu o atinge”, deci "
                "punctul e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe SNN"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat i se aplică direct; e una dintre firmele mari din BET, la care "
                "vin banii fondurilor străine după promovarea pieței"),
    ),
    # SNG, 20.11.2026 (planul fișelor pe firme, pasul 5): din rapoartele citite pentru fișierul firmei
    # (`date/piata/fundamentale/SNG.json`); măsurătorile pe istoric, ca la TGN, nefăcute încă: „nemăsurat”.
    "SNG": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o dobândă mai mare face acțiunile mai puțin atractive față de depozite și titlurile de stat, ca pe "
                "toată bursa; SNG ține 4,1 mld. lei în numerar și depozite (30.09.2026, fișierul firmei, rândul 16), "
                "deci dobânzile mari îi aduc și venituri (231,2 mil. din dobânzi pe 9 luni 2026)"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile (personalul, 932,1 mil. pe 9 luni 2026) urcă odată cu inflația, iar 71% din gazele livrate "
                "s-au vândut la prețul plafonat prin ordonanță (110 lei/MWh din aprilie 2026, de la 120), care nu "
                "urmează inflația (raportul pe trimestrul III 2026, p. 3 și 28)"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "toată datoria e în euro (fișierul firmei, rândul 24): obligațiunile au cupon fix (4,75% și 4,625%), "
                "dar creditele noi pentru Neptun Deep și refinanțările urmează dobânzile din zona euro"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 70,01% (raportul anual 2025, p. 14) și o atinge direct prin buget: impozitul pe veniturile "
                "suplimentare (724,6 mil. pe 9 luni 2026), redevențele și prețul plafonat al gazelor (raportul pe "
                "trimestrul III 2026, p. 28)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "Fitch o notează „BBB−”, cu perspectivă negativă, menținut pe 21.10.2026 (raportul pe trimestrul III "
                "2026, p. 8), la nivelul țării"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "se împrumută pe piața externă (obligațiuni de 2 × 500 mil. euro, la Luxemburg) pentru Neptun Deep, "
                "iar dobânda cerută firmelor românești urcă odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "are o finanțare europeană de 37,96 mil. euro (CINEA), încasată în parte (raportul pe trimestrul III "
                "2026, p. 26); mică față de investiții"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "consumul de gaze urmează industria și economia; SNG a acoperit 51,75% din consumul țării pe 9 luni "
                "2026 (raportul pe trimestrul III 2026, p. 2)"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "venituri în lei, datoria toată în euro, fără instrumente de acoperire (fișierul firmei, rândul 24): "
                "un leu mai slab îi scumpește ratele"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe SNG"),
        PeTitlu("petrolul Brent", ZERO,
                "SNG vinde gaze, nu petrol (condensatul e puțin); ce face petrolul prin prețuri e prins în rândul "
                "inflației, iar prețul gazelor, în rândul TTF. Nemăsurat pe SNG"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "pe SNG, gazele scumpe urcă prețul la care vinde partea neplafonată (29% din livrări pe 9 luni 2026), "
                "deci o ajută, invers decât pe toată piața; scorul are numai „la fel” și „nu o atinge”, deci punctul "
                "e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe SNG"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat i se aplică direct; e una dintre firmele mari din BET, la care "
                "vin banii fondurilor străine după promovarea pieței"),
    ),
    # TEL, 20.11.2026 (planul fișelor pe firme, pasul 5): din rapoartele citite pentru fișierul firmei
    # (`date/piata/fundamentale/TEL.json`); măsurătorile pe istoric, ca la TGN, nefăcute încă: „nemăsurat”.
    "TEL": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o dobândă mai mare face acțiunile mai puțin atractive față de depozite și titlurile de stat, ca pe "
                "toată bursa; TEL ține 1,75 mld. lei în numerar (30.09.2026, fișierul firmei, rândul 16), deci "
                "dobânzile mari îi aduc și venituri (23,4 mil. dobânzi încasate pe 9 luni 2026)"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile (personalul, 397,7 mil. pe 9 luni 2026) urcă odată cu inflația, iar tarifele le aprobă "
                "ANRE o dată pe an (+10,35% din ianuarie 2026; fișierul firmei, rândul 11), deci prețurile ajung în "
                "tarif cu întârziere"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele în euro sunt neînsemnate azi (2,0 mil. lei; fișierul firmei, rândul 24), dar planul de "
                "dezvoltare a rețelei pe 2026–2035 poate cere credite noi (raportul pe trimestrul III 2026, p. 24), "
                "iar dobânzile din zona euro le-ar da costul"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 58,69% (raportul pe trimestrul III 2026, p. 87) și decide dividendul (3,81 lei pe "
                "acțiune pe 2024, 0,48 pe 2025); bugetul o atinge și prin taxe și prin tarifele aprobate de ANRE"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "Moody’s o notează „Baa3”, cu perspectivă negativă, reconfirmat pe 16.03.2026, legat de ratingul "
                "țării (raportul pe trimestrul III 2026, p. 24)"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "creditele noi pentru rețea s-ar lua la dobânda cerută firmelor românești, care urcă odată cu riscul "
                "țării; azi aproape n-are credite"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o mare parte din investiții se face cu bani europeni: 239,6 mil. încasați din finanțări "
                "nerambursabile pe 9 luni 2026 și contracte noi de peste 351 mil. din Fondul pentru Modernizare "
                "(raportul pe trimestrul III 2026, p. 2 și 163)"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "venitul din transport urmează energia consumată, deci economia: în trimestrul III 2026, energia "
                "livrată consumatorilor a scăzut cu 3,34% (raportul pe trimestrul III 2026, p. 94)"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "venituri în lei, datoria în euro neînsemnată (fișierul firmei, rândul 24); o simte ca toată bursa, "
                "prin banii fondurilor străine; nemăsurat pe TEL"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe TEL"),
        PeTitlu("petrolul Brent", ZERO,
                "TEL transportă energie electrică: nu vinde și nu cumpără petrol. Ce face petrolul prin prețuri e "
                "prins în rândul inflației. Nemăsurat pe TEL"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "gazele scumpe urcă prețul energiei, iar TEL cumpără energia pierdută în rețea (consumul propriu "
                "tehnologic, 507,2 mil. pe 9 luni 2026; raportul pe trimestrul III 2026, p. 193), pe care o "
                "recuperează prin tarif cu întârziere: o atinge ca pe toată piața. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe TEL"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat i se aplică direct; e în BET, la care vin banii fondurilor "
                "străine după promovarea pieței"),
    ),
    # RRC, 21.11.2026 (fișa RRC): din rapoartele citite pentru fișierul firmei (`date/piata/fundamentale/RRC.json`).
    # Un rafinor câștigă din marjă (produsele minus țițeiul), nu din prețul țițeiului, iar marja și dolarul n-au rând
    # în scorul general: se scriu în motive. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "RRC": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o dobândă mai mare face acțiunile mai puțin atractive față de depozite și titlurile de stat, ca pe "
                "toată bursa; RRC nu plătește dividend (pierderi reportate), deci se cumpără pe creșterea "
                "profitului, nu pe randament"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile în lei (personalul, serviciile) urcă odată cu inflația; carburanții se vând la prețul "
                "pieței, legat de cotațiile internaționale în dolari (raportul pe semestrul I 2026, p. 12), deci "
                "prețurile urmează țițeiul, nu inflația din România"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele companiei sunt în principal în dolari (raportul pe semestrul I 2026, p. 164); o simte ca "
                "toată bursa; nemăsurat pe RRC"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "importurile de țiței și împrumuturile companiei sunt în principal în dolari (raportul pe semestrul I "
                "2026, p. 164), cu 2.990,2 mil. lei datorii nete în grup (fișierul firmei, rândul 16): dobânzile "
                "americane îi schimbă costul creditelor. Dolarul însuși n-are rând în scor: compania singură a "
                "pierdut 226,7 mil. lei din curs pe semestrul I 2026, după un câștig de 442,1 mil. pe semestrul I "
                "2025 (p. 87)"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 44,70% (Ministerul Energiei; raportul anual 2025, p. 92), dar KMG International, cu "
                "48,11%, conduce firma; bugetul o atinge mai ales prin taxele pe carburanți"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge ca pe toată bursa, prin "
                "creditele firmelor românești"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datorii mari (2.990,2 mil. lei nete, de 2,09 ori EBITDA; fișierul firmei, rândurile 16 și 18): "
                "creditele se scumpesc odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită în rapoartele citite; o simte ca toată bursa; nemăsurat pe RRC"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "carburanții se vând mai ales în țară și urmează economia: transportul, construcțiile, agricultura"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "pe RRC contează leul față de dolar, nu față de euro: veniturile, țițeiul și creditele sunt legate "
                "de dolar (raportul pe semestrul I 2026, p. 12 și 164); față de euro, o simte ca toată bursa, prin "
                "banii fondurilor străine; nemăsurat pe RRC"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe RRC"),
        PeTitlu("petrolul Brent", ZERO,
                "un rafinor câștigă din marjă (prețul produselor minus prețul țițeiului), nu din prețul țițeiului: "
                "bugetul pe 2026 cere o marjă de 43,87 USD pe tonă (BVC 2026, p. 4). Țițeiul scump urcă și "
                "prețul motorinei și al benzinei, deci efectul pe profit nu are un semn sigur; scorul are numai "
                "„la fel” și „nu o atinge”, deci punctul e 0. Marja de rafinare n-are serie la noi; nemăsurat pe RRC"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "rafinăria cumpără gaze naturale pentru energie (raportul anual 2025, p. 383–384) și încearcă să le "
                "înlocuiască cu gazul ei de rafinărie (p. 8): gazele scumpe îi urcă costurile, ca pe toată "
                "industria. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe RRC"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "ca toată bursa; acțiunile libere sunt puține (persoanele fizice 0,59%, celelalte persoane juridice "
                "6,60%; raportul anual 2025, p. 92), iar RRC nu e în BET-XT, deci fondurile care urmează indicii o "
                "cumpără puțin"),
    ),
    # H2O, 21.11.2026 (fișa H2O): din rapoartele citite pentru fișierul firmei (`date/piata/fundamentale/H2O.json`).
    # Apa din râuri (hidrologia) hotărăște producția mai mult decât orice rând macro, dar n-are rând în scorul general:
    # se scrie în documentul firmei. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "H2O": (
        PeTitlu("dobânda BNR", LA_FEL,
                "H2O se cumpără și pentru dividend (randamentul 5,1% pe bvb.ro, 21.11.2026), deci se compară cu "
                "depozitele și titlurile de stat: o dobândă mai mare o face mai puțin atractivă. Are numerar net "
                "(datoriile nete −3.504,6 mil. la 30.09.2026, fișierul firmei, rândul 16), deci dobânzile mari îi aduc și "
                "venituri financiare (325,8 mil. în 2025; raportul anual 2025, p. 308)"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile (personalul, 1.019,6 mil. în 2025, raportul anual 2025, p. 308) urcă odată cu inflația, iar "
                "energia se vinde la prețul pieței, nu indexat (plafonarea s-a încheiat la 30.06.2025; raportul pe "
                "trimestrul III 2026, p. 69)"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "singurul credit e în euro, la EURIBOR (BRD, 147,3 mil. lei la 30.09.2026; fișierul firmei, rândul "
                "24), dar e mic față de firmă: o atinge ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 80,06% (raportul pe trimestrul III 2026, p. 17) și cere dividende mari, cu dividende "
                "speciale din rezultatul reportat (4.305,3 mil. pe 2025; pe 3 ani, dividendele au întrecut numerarul "
                "liber al companiei cu 64,0 mil.; fișierul firmei, rândurile 26 și 30); taxa pentru producătorii de "
                "energie (122,7 mil. în 2025, aproape zero pe 9 luni 2026; p. 62) arată cât de direct o atinge bugetul"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge prin prețul cerut "
                "acțiunilor românești, ca pe toată bursa"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "aproape nu se împrumută (creditele, 147,3 mil. lei, față de 3.718,5 numerar și depozite, la "
                "30.09.2026); o atinge ca toată bursa, prin prețul cerut acțiunilor românești"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "proiectele noi (fotovoltaice, eoliene, baterii; raportul pe trimestrul III 2026, p. 26) pot primi "
                "bani europeni; cât anume, necitit"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "cererea de energie urmează economia; H2O vinde și la consumatori (furnizarea, în creștere în "
                "trimestrul III 2026; p. 6), deci o simte și prin cantitate, nu numai prin preț"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "venituri în lei, singurul credit în euro, fără acoperire (fișierul firmei, rândul 24), dar mic; "
                "nemăsurat pe H2O"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe H2O"),
        PeTitlu("petrolul Brent", ZERO,
                "H2O nu vinde și nu cumpără petrol: produce energie din apă și vânt. Ce face petrolul prin prețuri e "
                "prins în rândul inflației. Nemăsurat pe H2O"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "pe H2O, gazele scumpe urcă prețul energiei pe care o vinde (pe piață, prețul îl dă adesea energia din "
                "gaze), deci o ajută, invers decât pe toată piața; scorul are numai „la fel” și „nu o atinge”, deci "
                "punctul e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe H2O"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat i se aplică direct; e una dintre firmele mari din BET, la care "
                "vin banii fondurilor străine după promovarea pieței"),
    ),
    # EL, 21.11.2026 (fișa EL): din rapoartele citite pentru fișierul firmei (`date/piata/fundamentale/EL.json`).
    # Un holding cu două fețe: distribuția, reglementată ca TEL (83,1% din EBITDA pe 9 luni 2026), și furnizarea, pe
    # piață (68,9% din venituri, 18,8% din EBITDA; raportul pe trimestrul III 2026, p. 2). Creditele, 61,7% în euro, fără
    # acoperire. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "EL": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o dobândă mai mare face acțiunile mai puțin atractive față de depozite și titlurile de stat, ca pe "
                "toată bursa; EL ține 4.221,1 mil. în numerar, titluri de stat și depozite (30.09.2026, fișierul "
                "firmei, rândul 16) și a încasat 161,7 mil. dobânzi pe 9 luni 2026, dar plătește mai mult: 287,2 mil. "
                "dobânzi la credite și obligațiuni (raportul pe trimestrul III 2026, p. 115). Rentabilitatea "
                "distribuției o fixează ANRE (6,94% pe perioada a cincea de reglementare; p. 64), nu dobânda BNR"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile urcă odată cu inflația (personalul, 851,3 mil. pe 9 luni 2026, +3,8%; raportul pe "
                "trimestrul III 2026, p. 90), iar tarifele de distribuție le aprobă ANRE o dată pe an: pe 2026, "
                "ajustarea medie e 0%, față de inflația 6,8% (fișierul firmei, rândul 11); valoarea rețelei pe care "
                "se calculează câștigul se indexează cu inflația prognozată (p. 19), deci inflația ajunge în tarif "
                "cu întârziere"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "61,7% din credite și obligațiuni sunt în euro (creditele BEI și obligațiunile verzi de 500 mil. euro; "
                "fișierul firmei, rândul 24), iar programul nou de obligațiuni, de până la 1 mld. euro (29.10.2026; "
                "raportul pe trimestrul III 2026, p. 10), se va plăti la dobânzile din zona euro: o atinge mai direct "
                "decât pe toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 49,785% (Ministerul Energiei; fișierul firmei, rândul 30) și decide dividendul; mai mult, "
                "statul îi datorează 2.503,8 mil. subvenții din schema de plafonare a prețurilor (30.09.2026; în "
                "octombrie a plătit 503,5; raportul pe trimestrul III 2026, p. 2 și 10): un buget strâmt întârzie "
                "banii aceștia, care au ținut numerarul jos în 2022–2024 (fișierul firmei, rândul 26)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "Fitch o notează „BBB-”, cu perspectivă stabilă, reconfirmat pe 15.09.2026 (fișierul firmei, rândul "
                "23); ratingul țării o atinge prin creditele și obligațiunile noi"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datorii mari (3.135,0 mil. nete, de 1,34 ori EBITDA; fișierul firmei, rândul 16) și obligațiuni noi "
                "de până la 1 mld. euro în pregătire (raportul pe trimestrul III 2026, p. 10): se vor vinde la "
                "dobânda cerută firmelor românești, care urcă odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o parte din rețea se construiește cu bani nerambursabili din Fondul pentru Modernizare: 263,5 mil. "
                "de primit la 30.09.2026 (raportul pe trimestrul III 2026, p. 60), iar ANRE dă un câștig mai mare "
                "cu 0,5 puncte pe investițiile făcute cu fonduri europene (p. 64)"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "cât se distribuie și cât se vinde urmează economia: pe 9 luni 2026, energia distribuită a scăzut "
                "cu 1,1%, iar cea furnizată clienților cu 9,5% (raportul pe trimestrul III 2026, p. 11)"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "o atinge mai mult decât pe toată bursa: creditele, 61,7% în euro, fără acoperire (fișierul firmei, "
                "rândul 24), au adus 132,4 mil. pierderi din curs pe 9 luni 2026, față de 47,6 pe 9 luni 2025 "
                "(raportul pe trimestrul III 2026, p. 115), iar veniturile sunt în lei; nemăsurat pe EL"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe EL"),
        PeTitlu("petrolul Brent", ZERO,
                "EL distribuie și vinde energie electrică și puțin gaz: nu vinde și nu cumpără petrol. Ce face "
                "petrolul prin prețuri e prins în rândul inflației. Nemăsurat pe EL"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "gazele scumpe urcă prețul energiei, iar EL o cumpără: furnizarea, ca s-o revândă (4.900,6 mil. "
                "energie electrică și 103,5 mil. gaze pe 9 luni 2026; raportul pe trimestrul III 2026, p. 115), și "
                "distribuția, pentru pierderile din rețea, recuperate prin tarif (p. 19). Producția "
                "proprie, care ar câștiga, e încă mică (20,7 mil. venituri; p. 2): o atinge ca pe toată piața. "
                "Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe EL"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat i se aplică direct; e în BET, la care vin banii fondurilor "
                "străine după promovarea pieței"),
    ),
    # Fișa SNP (22.11.2026): OMV Petrom produce și vinde petrol și gaze, invers decât TEL și EL, care le cumpără.
    "SNP": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o dobândă mai mare face acțiunile mai puțin atractive față de depozite și titlurile de stat, ca pe "
                "toată bursa; SNP n-are credite (11,2 mil.) și ține 4.291,1 mil. numerar (30.09.2026, fișierul firmei, "
                "rândul 16), deci dobânzile mari îi aduc venituri (337,3 mil. din dobânzi pe 9 luni 2026; raportul pe "
                "trimestrul III 2026, p. 20)"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile în lei (personalul, serviciile) urcă odată cu inflația; țițeiul, carburanții și gazele se "
                "vând la prețul pieței, legat de cotațiile internaționale, nu de inflația din România, iar statul a "
                "plafonat marjele la carburanți tocmai când prețurile urcau (fișierul firmei, rândul 11)"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "n-are credite în euro (fișierul firmei, rândul 24); o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; țițeiul se vinde în dolari, dar dobânda Fed nu-l mută direct; o simte ca "
                "toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge mai direct decât pe toată bursa: un buget strâmt aduce taxe pe energie, iar pe SNP au venit "
                "toate (taxa pe cifra de afaceri de 0,5%, circa 250 mil. pe 2026; taxa pe construcții, 75 mil.; taxa "
                "de solidaritate pe carburanți și plafonarea marjelor, din 2026; raportul pe trimestrul III 2026, "
                "p. 10 și 12); statul are 20,698% (fișierul firmei, rândul 30)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge ca pe toată bursa"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "n-are datorii de refinanțat (numerar net, fișierul firmei, rândul 16), deci nu-i scumpește creditele; "
                "o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "a primit prefinanțare din fonduri europene pentru patru parcuri fotovoltaice construite cu "
                "Complexul Energetic Oltenia (raportul anual 2025, nota 29 la situațiile individuale, p. 471); mică "
                "față de investiții (6.300,7 mil. pe 2025; fișierul firmei, rândul 26)"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "carburanții și gazele se vând mai ales în țară și urmează economia: transportul, industria; firma "
                "se așteaptă la o cerere stabilă pe 2026 la carburanți și gaze (raportul pe trimestrul III 2026, "
                "p. 12)"),
        PeTitlu("leul față de euro (cursul BNR)", ZERO,
                "pe SNP, un leu mai slab ajută: țițeiul și carburanții se vând la prețuri în dolari, gazele la "
                "prețuri legate de piața europeană, iar o mare parte din costuri e în lei (costul de producție în "
                "dolari s-a îmbunătățit și pentru că dolarul a urcat față de leu; raportul pe trimestrul III 2026, "
                "p. 15); n-are credite în valută (fișierul firmei, rândul 24). Invers decât pe toată bursa; scorul "
                "are numai „la fel” și „nu o atinge”, deci punctul e 0. Nemăsurat pe SNP"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe SNP"),
        PeTitlu("petrolul Brent", ZERO,
                "SNP produce și vinde țiței și carburanți: petrolul scump îi urcă profitul, invers decât pe toată "
                "piața (pe 9 luni 2026, Brent 93,92 dolari pe baril, față de 70,93, iar profitul din exploatare, "
                "5.283,5 mil., față de 3.342,5; raportul pe trimestrul III 2026, p. 14 și 20). Statul ia o parte din "
                "câștig prin taxa de solidaritate și plafonarea marjelor (fișierul firmei, rândul 11); scorul are "
                "numai „la fel” și „nu o atinge”, deci punctul e 0. Nemăsurat pe SNP"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "SNP produce și vinde gaze (77% din gazele vândute în țară în trimestrul III 2026 au venit din "
                "producția proprie): gazele scumpe îi urcă prețul de vânzare (pe piața din România, pentru ziua "
                "următoare, 303 lei/MWh în trimestrul III 2026, față de 171; raportul pe trimestrul III 2026, p. 19), "
                "deci o ajută, invers decât pe toată piața; "
                "prețul reglementat pentru casnici, până la sfârșitul trimestrului I 2027, privește o parte mică "
                "(0,2 TWh). Scorul are numai „la fel” și „nu o atinge”, deci punctul e 0. Nemăsurat: seria TTF nu e "
                "la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe SNP"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "e una dintre firmele mari din BET, la care vin banii fondurilor străine după promovarea pieței; "
                "regulile OCDE pentru firmele de stat nu i se aplică direct (statul are 20,698%, OMV "
                "51,157%)"),
    ),
    # Fișa PE (22.11.2026): un holding privat din Cipru (EMMA ALPHA HOLDING, 70,98%), care raportează în euro;
    # furnizarea, distribuția (gaze în România, energie electrică în Republica Moldova) și producția eoliană și solară
    # (România, Ungaria, Moldova). Creditele, 82% în euro și dolari, fără acoperire; Evryo, circa 700 mil. euro, pe
    # credit. Sursele: raportul pe semestrul I 2026 („S1 2026”) și raportul anual 2025 („RA 2025”), în
    # `date/cache/documente-pe/src/`. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "PE": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o dobândă mai mare face acțiunile mai puțin atractive față de depozite și titlurile de stat, ca pe "
                "toată bursa; în lei, PE are numai descoperirile de cont (52 mil. euro, la 8,16%; RA 2025, p. 79–80), "
                "iar creditele mari sunt în euro (rândul BCE). Câștigul distribuției gazelor îl fixează ANRE (6,94% "
                "plus inflația; S1 2026, p. 15), nu dobânda BNR"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile urcă odată cu inflația (personalul, 46 mil. euro pe 2025, față de 39; RA 2025, p. 106); "
                "la distribuția gazelor, câștigul permis urcă și el cu inflația (6,94% plus inflația; S1 2026, p. 15), "
                "dar e o parte mică (baza de active, circa 93 mil. euro); furnizarea vinde la prețul pieței"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o atinge mai direct decât pe toată bursa: 245 mil. euro din credite sunt în euro, la EURIBOR plus "
                "1,80–3,85% (S1 2026, p. 63; RA 2025, p. 80), fără acoperire; o creștere cu un punct a dobânzilor "
                "costă 3 mil. euro pe an (RA 2025, p. 80). Evryo se plătește cu un credit-punte de până la 825 mil. "
                "euro, de înlocuit cu un credit sau obligațiuni pe termen lung (S1 2026, p. 11): la dobânzile din "
                "zona euro"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "32 mil. euro din credite sunt în dolari, la SOFR plus o marjă (RA 2025, p. 80; S1 2026, p. 63), "
                "puțin față de cele în euro; altfel, ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (EMMA ALPHA HOLDING are 70,98%; fișierul firmei, rândul 30), dar îi datorează "
                "97 mil. euro din schema de plafonare a prețurilor (30.06.2026; S1 2026, p. 17) și o compensează "
                "pentru prețul protejat la casnici până la 31.03.2027 (p. 43): un buget strâmt întârzie banii. Firma "
                "scrie singură riscul: taxe noi pe energie și contribuții de solidaritate (p. 29)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge prin finanțarea pe "
                "termen lung a cumpărării Evryo, încă de făcut (S1 2026, p. 11)"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "va avea de refinanțat creditul-punte pentru Evryo (până la 825 mil. euro; S1 2026, p. 11) și preia "
                "datoria DEO (circa 2,02 mld. lei net, 31.12.2025; p. 10): se vor plăti la dobânda cerută firmelor "
                "românești, care urcă odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită în rapoartele citite (căutat „nerambursabil”, „PNRR”, „Fondul "
                "pentru Modernizare”); centralele noi se fac pe credite bancare (S1 2026, p. 9); o simte ca toată "
                "bursa; nemăsurat pe PE"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "cât se distribuie și cât se vinde urmează economia: pe semestrul I 2026, energia furnizată a scăzut "
                "cu 8% la aceeași bază (concurența), gazele distribuite cu 4% (S1 2026, p. 14–15); firma scrie că "
                "veniturile mai mici ale oamenilor încetinesc cererea și plățile (p. 29). Circa 22 din 79 mil. euro "
                "EBITDA vin din Republica Moldova (p. 23), pe care PIB-ul României n-o atinge"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "o atinge mai mult decât pe toată bursa: creditele, 82% în euro și dolari, fără acoperire, iar banii "
                "vin mai ales în lei și lei moldovenești; un leu cu 5% mai slab: −91 mil. euro la capitaluri (fișierul "
                "firmei, rândul 24; RA 2025, p. 80–81). Firma raportează în euro, deci un leu mai slab îi micșorează "
                "și cifrele; nemăsurat pe PE"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe PE"),
        PeTitlu("petrolul Brent", ZERO,
                "PE vinde energie electrică și gaze și produce din vânt și soare: nu vinde și nu cumpără petrol. Ce "
                "face petrolul prin prețuri e prins în rândul inflației. Nemăsurat pe PE"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "gazele scumpe urcă prețul energiei, iar PE cumpără mult mai mult decât produce: 381 mil. euro gaze "
                "și 757 mil. energie electrică cumpărate pe 2025 (RA 2025, p. 105); a produs 334 GWh pe semestrul I "
                "2026, față de 3,2 TWh vânduți (S1 2026, p. 14). Producția câștigă (33 din 79 mil. euro EBITDA; "
                "p. 23), dar firma scrie că prețurile care sar îi strică marja la furnizare (p. 28–29). În Moldova, "
                "costul trece în tarif cu întârziere (p. 24). Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe PE"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "e în BET (compoziția bvb.ro, citită pe 17.11.2026), la care vin banii fondurilor străine după "
                "promovarea pieței; regulile OCDE pentru firmele de stat nu i se aplică (firmă privată)"),
    ),
    # Fișa GREEN (22.11.2026): Green Tech International, firmă privată (trei acționari au 85,21%); vinde apă geotermală
    # și căldură la beneficiari locali (Călimănești, Nădlac), cu prețuri indexate; serele și termoficarea București,
    # în proiect. Împrumuturile, în lei, la dobânda BNR; valuta, „nesemnificativă”. Sursele: raportul pe semestrul I
    # 2026 („S1 2026”), raportul anual 2025 („RA 2025”) și transcrierea conferinței pe S1 2026 (site-ul firmei), în
    # `date/cache/documente-green/`. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "GREEN": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge mai direct decât pe toată bursa: aproape toate împrumuturile au dobânda legată de cea a "
                "băncilor din România (12.569 din 12.573 mii lei, variabilă; RA 2025, nota 20, p. 93); dobânzile, 350 "
                "mii pe 2025, față de 1.483 mii profitul din exploatare (p. 60 și 92). Și o firmă prețuită pe "
                "proiecte (P/E 631; fișierul firmei, rândul 13) pierde mai mult când banii devin scumpi"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile urcă odată cu inflația (personalul, 4,0 mil. pe 2025, față de 3,6; RA 2025, p. 31–32); "
                "dar cele mai multe contracte au prețurile indexate cu inflația și cu prețurile pieței (11,3% din "
                "creșterea veniturilor pe semestrul I 2026; transcrierea conferinței, p. 3), iar la Nădlac prețul "
                "căldurii îl stabilesc autoritățile, pe costuri (RA 2025, p. 80): o atinge mai puțin decât pe alte "
                "firme, prin dobânzile care urcă odată cu inflația"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "n-are credite bancare în euro (RA 2025, nota 20, p. 93); leasingul sondei 1009 e în euro (1,44 mil. "
                "euro, pe 60 de luni, din 2024; p. 80), mic; termoficarea București (circa 200 mil. euro; S1 2026, "
                "p. 6), încă fără finanțare, s-ar plăti la dobânzile de atunci. Altfel, ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (RA 2025, nota 20, p. 93); o simte ca toată bursa, prin banii fondurilor "
                "străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (trei firme private au 85,21%; fișierul firmei, rândul 30), dar resursa "
                "geotermală e concesionată de stat (fișierul firmei, rândul 11), la Nădlac căldura e serviciu public, "
                "pe concesiune de la consiliul local (RA 2025, p. 80), iar termoficarea București așteaptă bani din "
                "Fondul pentru Modernizare (S1 2026, p. 6): un buget strâmt întârzie aprobările și banii publici"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge prin creditele de care "
                "vor avea nevoie serele și termoficarea București (circa 200 mil. euro; S1 2026, p. 6)"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoriile de azi sunt mici (16,3 mil. nete, 31.12.2025; fișierul firmei, rândul 16), dar proiectele "
                "cer bani mulți de împrumutat (termoficarea București, circa 200 mil. euro; S1 2026, p. 6), la "
                "dobânda cerută firmelor românești, care urcă odată cu riscul țării"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge mai direct decât pe toată bursa: pentru termoficarea București (circa 200 mil. euro) "
                "firma a cerut sprijin din Fondul pentru Modernizare (S1 2026, p. 6); fără el, proiectul cel mai "
                "mare rămâne pe hârtie"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "vinde căldură și apă geotermală la hoteluri, pensiuni, case, blocuri și instituții din "
                "Călimănești și Nădlac (S1 2026, p. 10–11), iar vânzările din nordul Bucureștiului depind de cât "
                "se vând apartamentele (p. 11): urmează economia, ca toată bursa; nemăsurat pe GREEN"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "firma scrie că valuta o atinge puțin (RA 2025, nota 20, p. 93): pierderile din curs, 200 mii pe 2025, "
                "față de 56 pe 2024 (p. 31), din leasingul în euro (p. 80); proiectele mari se socotesc în euro "
                "(S1 2026, p. 6), deci un leu mai slab le scumpește. Altfel, ca toată bursa; nemăsurat pe GREEN"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe GREEN"),
        PeTitlu("petrolul Brent", ZERO,
                "GREEN vinde apă geotermală și căldură: nu vinde și nu cumpără petrol. Ce face petrolul prin prețuri "
                "e prins în rândul inflației. Nemăsurat pe GREEN"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "căldura geotermală e alternativa la gaze: firma o vinde mai ieftin decât căldura din gaze "
                "(transcrierea conferinței pe S1 2026, p. 2), iar contractele urmează și prețurile pieței (p. 3); "
                "termoficarea București se face tocmai ca orașul să depindă mai puțin de gaze (S1 2026, p. 6). Energie "
                "cumpără puțin (utilitățile, 332 mii pe 2025; RA 2025, p. 31). Deci gazele scumpe o ajută, invers decât pe "
                "toată piața; scorul are numai „la fel” și „nu o atinge”, deci punctul e 0. Nemăsurat: seria TTF "
                "nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe GREEN"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "ca toată bursa; acțiunile libere sunt puține (trei acționari au 85,21%, persoanele fizice 0,68%; "
                "S1 2026, p. 15), iar GREEN nu e în BET, numai în BET-NG (compoziția bvb.ro, citită pe 17.11.2026), "
                "deci fondurile care urmează indicii o cumpără puțin; regulile OCDE pentru firmele de stat nu i se "
                "aplică (firmă privată)"),
    ),
    # Fișa COTE (22.11.2026): Conpet SA, firmă de stat (58,72%, prin Ministerul Energiei); transportă țițeiul prin
    # conductele statului, luate în concesiune, la tarife pe tonă aprobate de ANRMPSG: câștigă din cantitățile
    # transportate, nu din prețul țițeiului. Fără credite (numai leasing), cu numerar mult. Sursele: raportul pe
    # trimestrul III 2026 („T3 2026”) și raportul anual 2025 („RA 2025”), în `date/cache/documente-cote/src/`.
    # Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "COTE": (
        PeTitlu("dobânda BNR", LA_FEL,
                "COTE se cumpără mai ales pentru dividend (randamentul 6,6% la plata din iunie 2026; T3 2026, p. 80), "
                "deci se compară cu depozitele și titlurile de stat: o dobândă mai mare o face mai puțin atractivă. "
                "N-are credite, numai leasing (3,6 mil.; p. 20), iar banii ținuți în bancă îi aduc dobânzi: 5,8 mil. "
                "pe 9 luni 2026 (p. 27), circa 15% din profitul înainte de impozit (33,1 + 6,0 mil.; p. 4 și 22)"),
        PeTitlu("inflația anuală", LA_FEL,
                "tarifele le aprobă ANRMPSG, cu întârziere față de costuri: pe conducta din țară, +6,5% din 7.05.2026, "
                "față de inflația 6,8% (T3 2026, p. 24; fișierul firmei, rândul 11); cea mai mare cheltuială e "
                "personalul (221,7 mil. pe 2025, +5,5%; RA 2025, p. 72): inflația îi urcă întâi costurile"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "n-are credite și n-a emis obligațiuni (T3 2026, p. 80); cumpără puțin în euro (contracte de 886 mii "
                "euro pe 9 luni 2026; p. 42): o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (T3 2026, p. 80); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 58,72%, prin Ministerul Energiei (T3 2026, p. 9), și numește conducerea; din dividendul pe "
                "2025, 27,3 mil. din 46,4 merg la bugetul de stat (RA 2025, p. 81): un buget strâmt cere dividende "
                "mari, bine pentru dividend, rău pentru banii lăsați în firmă"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23) și nici datorii de refinanțat; ratingul țării o "
                "atinge ca pe toată bursa, prin prețul cerut acțiunilor românești"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "n-are credite (T3 2026, p. 80), deci riscul țării nu-i scumpește datoriile; o atinge ca pe toată "
                "bursa, prin prețul cerut acțiunilor românești"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "investițiile se plătesc mai ales din cota de modernizare, strânsă prin tarif (T3 2026, p. 41); două "
                "parcuri fotovoltaice mici (Moreni, Poiana Lacului) așteaptă bani din Fondul pentru Modernizare, în "
                "evaluare (RA 2025, p. 158): o atinge puțin, ca pe toată bursa"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "cantitățile transportate țin de cât țiței scot producătorii din țară și de cât prelucrează "
                "rafinăriile: Petrotel Lukoil, oprită din 1.12.2025 (sancțiunile SUA; RA 2025, p. 18), a scăzut "
                "țițeiul din import transportat (T3 2026, p. 23); urmează economia prin consumul de carburanți, mai "
                "slab decât toată bursa; nemăsurat pe COTE"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "veniturile și tarifele sunt în lei; în valută are doar câteva cumpărări (euro, dolari, lire; RA 2025, "
                "p. 518): o atinge ca pe toată bursa; nemăsurat pe COTE"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe COTE"),
        PeTitlu("petrolul Brent", ZERO,
                "COTE nu vinde și nu cumpără țiței: încasează un tarif pe tonă transportată (T3 2026, p. 23–24), "
                "oricare ar fi prețul. Cantitățile țin de producția din țară și de rafinării (rândul PIB-ului). Ce "
                "face petrolul prin prețuri e prins în rândul inflației. Nemăsurat pe COTE"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "energia și apa costă puțin: 19,1 mil. pe 2025, 3% din veniturile din exploatare (617,7 mil.; RA 2025, "
                "p. 461); electricitatea pentru pompare o cumpără de la Hidroelectrica (T3 2026, p. 28), iar "
                "costurile intră în tarif la revizuire. Nu vinde gaze. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe COTE"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat (consiliu independent, politică de dividend scrisă) i se aplică "
                "direct; e în MSCI Frontier IMI, MSCI Romania IMI și, din 21.09.2026, în FTSE Global Micro Cap "
                "(T3 2026, p. 9): promovarea pieței aduce bani străini și la firmele mici"),
    ),
    "OIL": (
        PeTitlu("dobânda BNR", LA_FEL,
                "OIL are 210,0 mil. credite pe termen lung, toate în lei, cu dobânda ROBOR la 3 luni plus marjă (T3 "
                "2026, p. 35–38): dobânda BNR îi urcă direct rata. Dobânzile plătite, 11,8 mil. pe 9 luni 2026 (p. 20), "
                "sunt 42% din profitul înainte de impozit (28,0 mil.; p. 25). Și dividendul (randamentul 5,90% la "
                "30.09.2026; p. 62) se compară cu depozitele: o atinge mai tare decât pe toată bursa"),
        PeTitlu("inflația anuală", LA_FEL,
                "tarifele reglementate (circa 90% din venituri) le aprobă ANRM și sunt aceleași din 01.01.2024 (Ordinul "
                "343/2023; T3 2026, p. 62; fișierul firmei, rândul 11), față de inflația 6,8%; cea mai mare cheltuială "
                "e personalul: 128,1 mil. pe 9 luni 2026, 44% din veniturile din servicii (p. 6): inflația îi urcă "
                "întâi costurile"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "n-are credite în euro (toate în lei; T3 2026, p. 35–38); diferențele de curs sunt mici (0,1 mil. pe 9 "
                "luni 2026; p. 20): o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (T3 2026, p. 35–38); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul are 87,76%, prin Ministerul Energiei (T3 2026, p. 32), și numește conducerea (p. 18); din "
                "dividendul pe 2025 (0,006839 lei pe acțiune, p. 62; 20,5 mil.), circa 18,0 mil. merg la stat: un "
                "buget strâmt cere dividende mari, deși firma investește pe credit (fișierul firmei, rândul 26)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării îi atinge creditele prin ROBOR "
                "(T3 2026, p. 35–38) și prețul cerut acțiunilor românești"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "riscul țării urcă ROBOR-ul, iar creditele firmei (210,0 mil.) au dobânda pe ROBOR (T3 2026, p. 35–38); "
                "o atinge și ca pe toată bursa, prin prețul cerut acțiunilor românești"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "investițiile se plătesc din credite bancare (T3 2026, p. 35–38); fondurile europene (Fondul pentru "
                "Modernizare) sunt doar „analizate” pentru proiecte de eficiență energetică (RA 2025, p. 389): o "
                "atinge puțin, ca pe toată bursa"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "cantitățile țin de cât importă și exportă rafinăriile și comercianții de carburanți: pe 9 luni 2026, "
                "5,41 mil. tone față de 6,46 (−16%), țițeiul −55%, motorina +29% (T3 2026, p. 61); Lukoil, 50,6% din "
                "cifra de afaceri pe 9 luni 2025, a coborât la 2,6%, înlocuit de OMV Petrom, MOL, Socar și Vitaro "
                "(p. 26), iar veniturile au scăzut doar 3% (p. 6). Urmează economia prin consumul de carburanți; "
                "nemăsurat pe OIL"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "tarifele și contractele sunt în lei (fișierul firmei, rândul 24), chiar și cu clienții din străinătate "
                "(T3 2026, p. 26); diferențele de curs sunt mici (p. 20): o atinge ca pe toată bursa; nemăsurat pe OIL"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe OIL"),
        PeTitlu("petrolul Brent", ZERO,
                "OIL nu vinde și nu cumpără țiței sau carburanți: încasează tarife pentru primire, depozitare și "
                "expediere, aprobate de ANRM (T3 2026, p. 25 și 62), oricare ar fi prețul produsului. Cantitățile "
                "(în tone; p. 61) țin de rafinării și comercianți "
                "(rândul PIB-ului); ce face petrolul prin prețuri e prins în rândul inflației. Nemăsurat pe OIL"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "utilitățile costă puțin: 8,3 mil. pe 9 luni 2026, din care gazele 2,0 mil., 2,8% din veniturile din "
                "servicii (292,1 mil.; T3 2026, p. 6 și 20). Nu vinde gaze. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe OIL"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat (OUG 109/2011: consiliu ales prin selecție) i se aplică direct "
                "(T3 2026, p. 18); e numai în indicii BVB BET-NG și BETPlus (p. 61), cu 12,24% la liber (p. 32): "
                "promovarea pieței aduce bani străini și la firmele mici"),
    ),
    "PTR": (
        PeTitlu("dobânda BNR", LA_FEL,
                "PTR se cumpără mai ales pentru dividend (fișierul firmei, rândul 25), deci se compară cu depozitele și "
                "titlurile de stat: o dobândă mai mare o face mai puțin atractivă. N-are credite, numai leasing "
                "(fișierul firmei, rândul 24), iar banii din cash poolingul grupului (45,2 mil.; S1 2026, p. 2) aduc "
                "dobânzi legate de ROBOR (RA 2025, p. 12): 1,67 mil. în semestrul I 2026, 14% din profitul înainte de "
                "impozit (11,85 mil.; S1 2026, p. 9 și 28). Dobânzile mari o ajută puțin prin asta"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile sunt în lei și urcă odată cu inflația: personalul (10,8 mil. în semestrul I 2026, 29% din "
                "cifra de afaceri; S1 2026, p. 9), cimentul, aditivii și carburanții (RA 2025, p. 7); prețurile se "
                "negociază cu clienții, pe licitații (RA 2025, p. 8 și 12), deci ajung din urmă costurile cu "
                "întârziere"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "n-are credite în euro; leasingul pentru două agregate de cimentare e în euro (2,41 mil. euro finanțați; "
                "S1 2026, p. 4), mic: o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (RA 2025, p. 13); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul român nu e acționar (KMG International 73,01%, KJK Balkan 10,68%; RA 2025, p. 15), dar bugetul "
                "o atinge prin clienți: pe 2025, „măsurile fiscale” au tăiat investițiile pe piață, iar clienții au amânat "
                "comenzile (RA 2025, p. 4); taxele pe energie cad pe OMV Petrom, peste 70% din vânzări (p. 8). Un "
                "deficit mai mic înseamnă mai puțină presiune pentru taxe noi"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23) și nici credite; ratingul țării o atinge ca pe toată "
                "bursa, prin prețul cerut acțiunilor românești"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "n-are credite de refinanțat (RA 2025, p. 13), deci riscul țării nu-i scumpește datoriile; o atinge ca "
                "pe toată bursa, prin prețul cerut acțiunilor românești"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "își plătește investițiile din banii proprii (S1 2026, p. 4); caută lucrări de cimentare la sonde "
                "geotermale, în Europa și în țară (p. 4), unde pot veni bani europeni: o atinge puțin, ca pe toată "
                "bursa"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "lucrul ei ține de cât investesc producătorii de țiței și gaze din țară (toate vânzările, în România; "
                "S1 2026, p. 26), nu de consum: clienții țin investițiile jos (p. 2 și 4). Economia o atinge mai slab "
                "decât pe toată bursa, prin bugetul și taxele clienților; nemăsurat pe PTR"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "veniturile sunt în lei și în euro, iar diferențele de curs n-au efecte mari (RA 2025, p. 12): o atinge "
                "ca pe toată bursa; nemăsurat pe PTR"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe PTR"),
        PeTitlu("petrolul Brent", ZERO,
                "PTR lucrează la sondele de țiței ale clienților (OMV Petrom, peste 70% din vânzări; RA 2025, p. 8): "
                "petrolul scump le urcă câștigul și, în timp, lucrările la sonde, invers decât pe toată piața. Pe "
                "termen scurt n-a fost așa: în 2026, cu Brent sus, clienții au ținut investițiile jos (S1 2026, p. 2 "
                "și 4). Carburanții îi urcă costurile (RA 2025, p. 7), dar prețurile se ajustează (p. 12). Scorul are "
                "numai „la fel” și „nu o atinge”, deci punctul e 0. Nemăsurat pe PTR"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "energia și apa costă puțin: 0,30 mil. în semestrul I 2026, 0,8% din cifra de afaceri (S1 2026, p. 9); "
                "nu vinde gaze, dar lucrează și la sondele de gaze (Romgaz e client; p. 33): gazele scumpe îi ajută "
                "clienții, invers decât pe toată piața; punctul e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe PTR"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (statul român nu e acționar; RA 2025, p. 15); e "
                "numai în indicii BVB BET-NG și BETPlus, cu 22,17% la liber (fișierul firmei, rândul 31): promovarea "
                "pieței aduce bani străini și la firmele mici"),
    ),
    "M": (
        PeTitlu("dobânda BNR", LA_FEL,
                "creditele sunt aproape toate în euro, cu dobânda legată de EURIBOR (96,8%, 31.12.2025; fișierul "
                "firmei, rândul 24), deci dobânda BNR nu le scumpește direct; o atinge prin cât cheltuiesc oamenii pe "
                "sănătate (51% din venituri, de la persoane fizice; RA 2025, p. 38) și prin prețul cerut acțiunilor "
                "fără dividend, ca pe toată bursa"),
        PeTitlu("inflația anuală", LA_FEL,
                "salariile medicilor și ale personalului sunt cea mai mare cheltuială (761,8 mil. pe 2025, 24% din "
                "vânzări; RA 2025, p. 162) și urcă odată cu inflația; prețurile se pot mări la serviciile plătite "
                "direct, dar nu la cele decontate de CNAS (34% din vânzări; p. 38), unde tarifele le fixează casa"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o atinge mai direct decât pe toată bursa: 96,8% din credite sunt în euro, pe EURIBOR (creditul "
                "sindicalizat, 1.453 mil. lei; fișierul firmei, rândul 24); dobânzile plătite, 86,2 mil. pe 12 luni, "
                "aproape jumătate din profitul din exploatare (rândul 19)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (RA 2025, p. 47–48); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge mai direct decât pe toată bursa: 34% din vânzări vin prin CNAS (RA 2025, p. 38), iar "
                "creanțele la CNAS se încasează mai greu când bugetul e strâmt (p. 46); taxele noi pe salarii și "
                "pe consum scad și banii oamenilor pentru serviciile plătite direct"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge prin creditul "
                "sindicalizat, refinanțat la dobânda cerută firmelor românești"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria e mare (3,86 ani de EBITDA; fișierul firmei, rândul 18) și se reînnoiește (facilitatea B, "
                "scadentă în 2027; RA 2025, p. 47): riscul țării îi urcă marja la credite"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge puțin: subvențiile pentru investiții, 3,2 mil. pe 2025 (RA 2025, p. 163); ca toată bursa"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "trăiește din banii oamenilor (51% din venituri) și ai firmelor care le plătesc angajaților "
                "abonamente (15%; RA 2025, p. 38): urmează economia, ca toată bursa; nemăsurat pe M"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "o atinge mai direct decât pe toată bursa: datoria în euro (96,8%; fișierul firmei, rândul 24) se "
                "scumpește când leul slăbește; pe 9 luni 2026, diferențele de curs au costat 61,7 mil. (T3 2026, "
                "p. 11), de trei ori pierderea perioadei. Abonamentele în euro o acoperă numai în parte (RA 2025, "
                "p. 58)"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe M"),
        PeTitlu("petrolul Brent", ZERO,
                "MedLife nu vinde și nu cumpără petrol; transportul pacienilor și al probelor costă puțin (utilitățile "
                "cu tot cu energia, 41,8 mil. pe 2025, 1,3% din vânzări; RA 2025, p. 42). Punctul e 0. Nemăsurat pe M"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "energia și gazele intră în utilități, 41,8 mil. pe 2025, 1,3% din vânzări (RA 2025, p. 42): prea puțin "
                "ca gazele scumpe să-i schimbe profitul; punctul e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe M"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (nu e firmă de stat); e în BET, cu 2,62% "
                "(compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la toată "
                "bursa"),
    ),
    # TRP (fișa din 25.11.2026, docs/TRP-analiza-fundamentala.md): niciun canal nu ocolește firma; fiecare rând, cu
    # motivul, „la fel” cu scorul general. Cifrele: raportul anual 2025 (RA 2025) și raportul pe 9 luni 2026 (T3 2026).
    "TRP": (
        PeTitlu("dobânda BNR", LA_FEL,
                "42% din creditele bancare sunt în lei (192,9 din 455,5 mil., 30.09.2026; fișierul firmei, rândul 24), "
                "mai ales linii de capital de lucru pe 12 luni (T3 2026, nota 21), reînnoite la dobânzile din lei "
                "(cum e calculată dobânda lor, necitit); o atinge și prin construcții, care cer credit"),
        PeTitlu("inflația anuală", LA_FEL,
                "materiile prime (683,6 mil. pe 2025, 63% din vânzări), salariile (161,7 mil.) și utilitățile urcă "
                "cu prețurile (RA 2025, p. 187); prețurile țevilor și ferestrelor se pot mări, dar în licitațiile de "
                "infrastructură, cu o întârziere"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "58% din creditele bancare sunt în euro (262,6 mil. lei, 30.09.2026; fișierul firmei, rândul 24), "
                "pe EURIBOR; dobânzile plătite, 20,8 mil. pe 12 luni, peste profitul din exploatare (rândul 19)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (T3 2026, nota 21, p. 26–29); o simte ca toată bursa, prin banii fondurilor "
                "străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge mai direct decât pe toată bursa: țevile pentru apă, canalizare și gaze se vând mult prin "
                "licitațiile constructorilor pe bani publici (situațiile preliminare pe 2025, p. 32); tăierile de "
                "investiții publice îi scad comenzile"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul țării o atinge prin dobânda cerută "
                "firmelor românești la credite"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria e mare (5,17 ani de EBITDA; fișierul firmei, rândul 18), iar 66% din credite sunt pe sub un "
                "an (300,8 din 455,5 mil.; T3 2026, p. 5) și se reînnoiesc: riscul țării îi urcă marja"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge mai direct decât pe toată bursa: rețelele de apă și canalizare din fonduri europene cer "
                "țevile ei, iar fabricile au primit ajutor de stat pentru investiții (7,6 mil. încasate în 2025; RA "
                "2025, p. 193)"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "trăiește din construcții (case, rețele, ferestre) și din industrie (granule, ambalaje): urmează "
                "economia, ca toată bursa; nemăsurat pe TRP"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "datoria în euro (58%; fișierul firmei, rândul 24) se scumpește când leul slăbește: pe 9 luni 2026, "
                "diferențele de curs au costat 7,8 mil. (T3 2026, p. 3); filialele din Ungaria, Croația, Austria și "
                "Spania vând în euro și forinți, o acoperire în parte, nemăsurată"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe TRP"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge: PVC-ul și polietilena, materia primă (63% din vânzări pe 2025; RA 2025, p. 187), se fac "
                "din petrol și gaze, deci se scumpesc cu el; cât trece în prețul țevilor, nemăsurat pe TRP"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge: utilitățile, 54,1 mil. pe 2025, 5,0% din vânzări (RA 2025, p. 187), iar extrudarea cere "
                "multă energie; și materia primă urmează gazele. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe TRP"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (nu e firmă de stat); e în BET, cu 0,40% "
                "(compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la toată "
                "bursa"),
    ),
    # fișa TLV, 25.11.2026 (pasul 3 al planului autorului, punctul 2): o bancă, deci canalele o ating mai direct
    "TLV": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge direct: dobânzile nete sunt 69% din venitul operațional net (8.065,5 din 11.660,5 mil. pe "
                "2025, grupul; RA 2025, p. 691); cât urmează dobânzile creditelor și ale depozitelor dobânda BNR, "
                "nemăsurat pe TLV"),
        PeTitlu("inflația anuală", LA_FEL,
                "salariile (2.702,6 mil. pe 2025) și celelalte cheltuieli urcă cu prețurile (RA 2025, p. 691); "
                "inflația ține sus și dobânzile, deci venitul din dobânzi"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o parte din credite și depozite sunt în euro, iar instrumentele AT1 (2.530,7 mil.) au cupon în euro "
                "(RA 2025, p. 31); cât din bilanț e în euro, nemăsurat aici"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge mai direct decât pe toată bursa: taxa pe cifra de afaceri a băncilor a urcat (532,9 mil. pe "
                "9 luni 2026, față de 315,5; T3 2026, p. 7), iar aproape 30% din active sunt titluri de datorie "
                "(66,6 miliarde din 224,4, 31.12.2025; RA 2025, p. 693)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "ratingul Fitch al băncii, BBB-, e la nivelul țării, cu perspectiva țării, negativă (RA 2025, p. 101; "
                "fișierul băncii, rândul 23): ratingul țării o atinge direct"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "titlurile de datorie din bilanț (66,6 miliarde, 31.12.2025) își pierd din valoare când riscul țării "
                "urcă; rezerva lor de valoare justă era −816,9 mil. la 30.09.2026 (T3 2026, p. 11)"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge prin creditele pentru proiectele cu bani europeni: banca își propune să fie partenerul "
                "programelor naționale și europene (RA 2025, p. 85); cât din credite, nemăsurat"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge mai direct decât pe toată bursa: creditarea urmează economia, iar o încetinire mărește "
                "creditele proaste (provizioanele, +55% pe 9 luni 2026; T3 2026, p. 7)"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "câștigă din schimbul valutar al clienților (tranzacționarea, 1.227,4 mil. pe 2025, 11% din venit; "
                "RA 2025, p. 691); poziția deschisă în valută e limitată prin lege; efectul net, nemăsurat"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe TLV"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin inflație și prin firmele clienți care depind de energie; nemăsurat pe TLV"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin inflație și prin firmele clienți care depind de energie; nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; e cea mai tranzacționată acțiune de la BVB în 2025 (RA 2025, p. 55), deci prin ea ies "
                "întâi banii străini la panică; nemăsurat pe TLV"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (nu e firmă de stat); e cea mai mare pondere din "
                "BET, 20,68% (compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini "
                "întâi la ea"),
    ),
    # fișa BRD, 25.11.2026 (pasul 3 al planului autorului, punctul 2): a doua bancă, aceleași canale ca la TLV
    "BRD": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge direct: dobânzile nete sunt 71% din venitul bancar net (3.104,7 din 4.349,6 mil. pe 2025, "
                "grupul; RA 2025, p. 16); banca așteaptă pe 2026 dobânzi în scădere și marje strânse de concurență "
                "(BVC 2026, p. 6); cât urmează dobânzile ei dobânda BNR, nemăsurat pe BRD"),
        PeTitlu("inflația anuală", LA_FEL,
                "salariile (1.034,6 mil. pe 2025) și celelalte cheltuieli urcă cu prețurile (RA 2025, p. 16); banca "
                "pune inflația printre cauzele creșterii costurilor pe 2026 (BVC 2026, p. 6)"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o parte din credite și depozite sunt în euro, iar împrumuturile subordonate (250 mil. euro) și cel de "
                "la BEI al BRD Sogelease (100 mil. euro) sunt în euro (T3 2026, p. 3 și 90); cât din bilanț e în euro, "
                "nemăsurat aici"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge mai direct decât pe toată bursa: taxa pe cifra de afaceri a băncilor s-a dublat (4% din iulie "
                "2025; 209 mil. pe 9 luni 2026, față de 133; T3 2026, p. 4), iar titlurile de datorie sunt aproape o "
                "cincime din active (18,3 miliarde din 98,0, 31.12.2025; RA 2025, p. 15)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "ratingurile băncii urmează țara: Fitch BBB+ cu perspectiva negativă „aliniată cu cea a ratingului "
                "suveran”, Moody’s a trecut perspectiva pe negativă după a țării (RA 2025, p. 150; fișierul băncii, "
                "rândul 23)"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "titlurile de datorie din bilanț își pierd din valoare când riscul țării urcă; rezerva din alte elemente "
                "ale rezultatului global (mai ales valoarea justă a titlurilor), în capitaluri, era −1.015,3 mil. la "
                "30.09.2026 (T3 2026, p. 8)"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge prin creditele pentru proiectele cu bani europeni și prin finanțarea verde (2,8 miliarde euro "
                "din 2021; T3 2026, p. 2); bugetul pe 2026 se sprijină pe investițiile cu fonduri UE (BVC 2026, p. 2); "
                "cât din credite, nemăsurat"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge mai direct decât pe toată bursa: creditarea urmează economia, iar o încetinire mărește "
                "creditele proaste (costul riscului, +30% pe 9 luni 2026, „într-un context macroeconomic dificil”; "
                "T3 2026, p. 5)"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "câștigă din schimbul valutar al clienților (395,5 mil. pe 2025, 9% din venit; RA 2025, p. 16); "
                "poziția deschisă în valută e limitată prin lege; efectul net, nemăsurat"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe BRD"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin inflație și prin firmele clienți care depind de energie; nemăsurat pe BRD"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin inflație și prin firmele clienți care depind de energie; nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe BRD"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (nu e firmă de stat); a cincea pondere din BET, "
                "6,01% (compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini și la ea"),
    ),
    # fișa FP, 25.11.2026 (pasul 3 al planului autorului, punctul 3): primul fond; canalele trec prin cele trei firme de
    # stat nelistate care fac 84,9% din VAN (CN Aeroporturi București 58,3%, porturile Constanța 15,4%, Salrom 11,1%;
    # RA 2025, p. 30) și prin evaluarea lor (fără preț de bursă)
    "FP": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge pe două căi: acțiunile nelistate (91% din VAN la 31.10.2026: 2.328,8 din 2.548,9 mil.; "
                "raportul VAN, p. 1) se evaluează cu fluxuri de numerar actualizate, iar o dobândă mai mare scade "
                "valoarea lor; banii din depozite (250,8 mil. la 30.09.2026) aduc dobânzi (11,0 mil. pe 9 luni 2026; "
                "T3 2026, p. 55 și 63); cât de mult, nemăsurat pe FP"),
        PeTitlu("inflația anuală", LA_FEL,
                "prin firmele din portofoliu: tarifele aeroporturilor și ale porturilor și salariile lor urcă cu "
                "prețurile; efectul net asupra VUAN-ului, nemăsurat pe FP"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "fondul n-are împrumuturi (T3 2026, p. 57) și ține banii în lei, la bănci din România (RA 2025, p. 139); "
                "fără o legătură directă găsită; o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge mai direct decât pe toată bursa: statul controlează cele trei firme mari din portofoliu și "
                "hotărăște dividendele lor (venitul fondului) și consiliile lor (FP contestă în instanță numirile din "
                "consiliul CN Aeroporturi București; RA 2025, p. 30); Ministerul Finanțelor are 11,57% din FP (bvb.ro, "
                "„Emitent”, 31.08.2026)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "fondul n-are rating propriu (fișierul fondului, rândul 23); riscul țării intră în rata cu care se "
                "evaluează acțiunile nelistate; cât, nemăsurat pe FP"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "prin evaluarea acțiunilor nelistate, ca la rating: un risc al țării mai mare scade valoarea lor; "
                "nemăsurat pe FP"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "prin investițiile firmelor din portofoliu (aeroporturile, porturile); cât din ele vine din fonduri UE, "
                "nemăsurat pe FP"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge prin firmele din portofoliu: traficul aeroporturilor (17,7 milioane de pasageri în 2025, "
                "+10,6%; RA 2025, p. 30) și al porturilor urmează economia"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "averea fondului e în lei, în firme românești; un investitor străin o socotește în euro; efectul pe "
                "firmele din portofoliu, nemăsurat pe FP"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe FP"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin inflație și prin costul zborurilor (traficul aeroporturilor); nemăsurat pe FP"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin inflație și prin costurile firmelor din portofoliu; nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe FP"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat se aplică firmelor din portofoliu (consiliile, dividendele); FP "
                "are 1,09% din BET (compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini "
                "și la el"),
    ),
    # fișa EVER, 2.12.2026 (pasul 4 al planului autorului): canalele trec prin acțiunile listate, 69,5% din active la
    # 31.10.2026 (Banca Transilvania 38,7%, OMV Petrom 17,5%, Aerostar 8,2%; buletinul lunar, p. 2), prin proiectele
    # imobiliare (8,1%) și prin creditul în euro (87,1 mil. lei; raportul VAN, rândul 12.3)
    "EVER": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge prin Banca Transilvania (38,7% din active), al cărei profit urmează dobânzile, și prin "
                "depozite (499,6 mil. la 31.10.2026, raportul VAN, rândul 8), care aduc dobânzi (23,6 mil. pe 9 luni "
                "2026, grupul); efectul net asupra VUAN-ului, nemăsurat pe EVER"),
        PeTitlu("inflația anuală", LA_FEL,
                "prin firmele din portofoliu (prețurile și salariile lor) și prin dobânzi; nemăsurat pe EVER"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditul BCR al fondului e în euro, cu dobândă variabilă (RA 2025, nota 18, p. 185): o dobândă BCE "
                "mai mare îl scumpește (dobânzile, 5,3 mil. în 2025, p. 164); restul, ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "prin taxele pe bănci și pe energie (Banca Transilvania și OMV Petrom fac 56,2% din active) și prin "
                "impozitul pe dividende, pe care fondul îl plătește la dividendele încasate (17,6 mil. în 2025; RA "
                "2025, nota 12, p. 164)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "fondul n-are rating propriu (fișierul fondului, rândul 23); ratingul Băncii Transilvania e legat de "
                "al țării (Fitch, BBB-, perspectivă negativă; RA 2025, p. 20)"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "prin bănci și prin prețul acțiunilor românești, ca la rating; nemăsurat pe EVER"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "prin creditele băncilor și investițiile firmelor din portofoliu; nemăsurat pe EVER"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "prin creditele Băncii Transilvania și prin proiectele imobiliare (Atria Urban Resort, Veranda Mall), "
                "care urmează economia"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditul fondului e în euro, fără acoperire (rândul 24): un leu mai slab îl mărește în lei "
                "(diferențele de curs, 3,1 mil. în 2025; RA 2025, nota 10, p. 163); Aerostar vinde mai ales în afara "
                "țării; efectul net, nemăsurat pe EVER"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe EVER"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin OMV Petrom, 17,5% din active (buletinul lunar, octombrie 2026, p. 2)"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin OMV Petrom, care produce și vinde gaze, și prin inflație; nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa: 69,5% din active sunt acțiuni listate; nemăsurat pe EVER"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "EVER nu e în BET (compoziția bvb.ro din 06.11.2026, bet.json), dar Banca Transilvania și OMV Petrom "
                "sunt primele două ponderi (20,68% și 16,96%): promovarea pieței aduce bani străini în ele"),
    ),
    # fișa LION, 2.12.2026 (pasul 4 al planului autorului): canalele trec prin acțiunile listate, 71,8% din active la
    # 30.09.2026 (Banca Transilvania 39,27% din VAN, OMV Petrom 7,70%, BRD 3,32%; raportul T3 2026, p. 16 și 18), prin
    # imobiliare (SIF Imobiliare 7,16%, SIF1 IMGB 5,07%) și prin depozite (851,4 mil. lei; raportul VAN, rândul 8);
    # fondul n-are împrumuturi (fișierul fondului, rândul 24)
    "LION": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge prin Banca Transilvania (39,27% din VAN) și BRD (3,32%), al căror profit urmează dobânzile, și "
                "prin depozite (851,4 mil. la 31.10.2026, raportul VAN, rândul 8), care aduc dobânzi (41,3 mil. pe 9 "
                "luni 2026, grupul); efectul net asupra VUAN-ului, nemăsurat pe LION"),
        PeTitlu("inflația anuală", LA_FEL,
                "prin firmele din portofoliu (prețurile și salariile lor) și prin dobânzi; nemăsurat pe LION"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "fondul n-are credite (rândul 24), deci nici dobânzi în euro de plătit; o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "prin taxele pe bănci și pe energie (Banca Transilvania, BRD și OMV Petrom fac 50,29% din VAN la "
                "30.09.2026; raportul T3 2026, p. 18) și prin impozitul pe dividendele încasate"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "fondul n-are rating propriu (fișierul fondului, rândul 23); ratingul Băncii Transilvania e legat de "
                "al țării"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "prin bănci și prin prețul acțiunilor românești, ca la rating; nemăsurat pe LION"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "prin creditele băncilor și investițiile firmelor din portofoliu; nemăsurat pe LION"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "prin creditele Băncii Transilvania și prin imobiliare (SIF Imobiliare și SIF1 IMGB, 12,23% din VAN), "
                "care urmează economia"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "fără datorii în euro; activele în valută sunt acțiuni, două împrumuturi în euro către filiale și "
                "depozite (raportul anual 2025, p. 25 și 103): un leu mai slab le mărește în lei; efectul net, "
                "nemăsurat pe LION"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe LION"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin OMV Petrom, 7,70% din VAN (raportul T3 2026, p. 18)"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin OMV Petrom, care produce și vinde gaze, și prin inflație; nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa: 71,8% din active sunt acțiuni listate; nemăsurat pe LION"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "LION nu e în BET (compoziția bvb.ro din 06.11.2026, bet.json), dar Banca Transilvania, OMV Petrom și "
                "BRD sunt acolo (20,68%, 16,96% și 6,01%): promovarea pieței aduce bani străini în ele"),
    ),
    # fișa LONG, 2.12.2026 (pasul 4 al planului autorului): canalele trec prin acțiunile listate, 61,97% din activul
    # total la 30.09.2026 (Banca Transilvania 31,12%, Romgaz 4,07%, OMV Petrom 4,07%, BRD 3,53%; raportul T3 2026,
    # p. 14 și 17), prin depozite (887,2 mil. lei, 20,88%) și prin filialele nelistate (Finagrom IFN 5,47%); fondul
    # n-are împrumuturi (fișierul fondului, rândul 24)
    "LONG": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge prin Banca Transilvania (31,12% din activul total) și BRD (3,53%), al căror profit urmează "
                "dobânzile, și prin depozite (887,2 mil. la 30.09.2026, 20,88% din active), care aduc dobânzi (16,7 "
                "mil. pe 9 luni 2026); efectul net asupra VUAN-ului, nemăsurat pe LONG"),
        PeTitlu("inflația anuală", LA_FEL,
                "prin firmele din portofoliu (prețurile și salariile lor) și prin dobânzi; nemăsurat pe LONG"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "fondul n-are credite (rândul 24), deci nici dobânzi în euro de plătit; o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "prin taxele pe bănci și pe energie (Banca Transilvania, BRD, Romgaz și OMV Petrom fac 42,79% din "
                "activul total la 30.09.2026; raportul T3 2026, p. 17) și prin impozitul pe dividendele încasate"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "fondul n-are rating propriu (fișierul fondului, rândul 23); ratingul Băncii Transilvania e legat de "
                "al țării"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "prin bănci și prin prețul acțiunilor românești, ca la rating; nemăsurat pe LONG"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "prin creditele băncilor și investițiile firmelor din portofoliu; nemăsurat pe LONG"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "prin creditele Băncii Transilvania și ale Finagrom IFN (5,47% din activul total, credite pentru "
                "agricultură) și prin filialele nelistate, care urmează economia"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "fără datorii în euro (în afară de chiria sediului, nesemnificativă); riscul valutar al portofoliului, "
                "4,58% din activul total la 30.09.2026 (raportul T3 2026, p. 24): un leu mai slab mărește puțin "
                "activele în lei"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe LONG"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin OMV Petrom, 4,07% din activul total (raportul T3 2026, p. 17)"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin Romgaz și OMV Petrom, care produc și vând gaze (8,14% din activul total), și prin inflație; "
                "nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa: 61,97% din active sunt acțiuni listate; nemăsurat pe LONG"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "LONG nu e în BET (compoziția bvb.ro din 06.11.2026, bet.json), dar Banca Transilvania, OMV Petrom, "
                "Romgaz și BRD sunt acolo (20,68%, 16,96%, 14,16% și 6,01%): promovarea pieței aduce bani străini în "
                "ele"),
    ),
    # fișa TRANSI, 2.12.2026 (pasul 4 al planului autorului): canalele trec prin acțiunile listate, 78,44% din
    # portofoliu la 31.10.2026 (Banca Transilvania 28,43% din activul net, Evergent 10,82%, BRD 8,62%, OMV Petrom
    # 6,49%; buletinul lunar din octombrie 2026, p. 6), prin turism (Turism Felix 7,61%, Aro-Palace, THR Marea Neagră:
    # 20,77% din portofoliu) și prin depozite (159,0 mil. lei, 5,52% din active); fondul n-are împrumuturi (fișierul
    # fondului, rândul 24)
    "TRANSI": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge prin Banca Transilvania (28,43% din activul net) și BRD (8,62%), al căror profit urmează "
                "dobânzile, și prin depozite și titluri de stat (dobânzi de 7,1 mil. pe 9 luni 2026); efectul net "
                "asupra VUAN-ului, nemăsurat pe TRANSI"),
        PeTitlu("inflația anuală", LA_FEL,
                "prin firmele din portofoliu (prețurile și salariile lor; la hotelurile Turism Felix, Aro-Palace și THR "
                "Marea Neagră, și prin cât cheltuiesc turiștii) și prin dobânzi; nemăsurat pe TRANSI"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "fondul n-are credite (rândul 24), deci nici dobânzi în euro de plătit; depozitele în euro (60,9 mil. "
                "lei la 30.09.2026) iau dobânda zonei euro; o simte ca toată bursa"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "fără o legătură directă găsită; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "prin taxele pe bănci și pe energie (Banca Transilvania, BRD și OMV Petrom fac 43,54% din activul net "
                "la 31.10.2026) și prin impozitul pe dividendele încasate"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "fondul n-are rating propriu (fișierul fondului, rândul 23); ratingul Băncii Transilvania e legat de "
                "al țării"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "prin bănci și prin prețul acțiunilor românești, ca la rating; nemăsurat pe TRANSI"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "prin creditele băncilor și investițiile firmelor din portofoliu (renovările hotelurilor Aro-Palace și "
                "Turism Felix); nemăsurat pe TRANSI"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "prin creditele Băncii Transilvania și ale BRD și prin turismul intern (20,77% din portofoliu), care "
                "urmează veniturile oamenilor"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "fără datorii în euro; riscul valutar al fondului, 1,10% la 30.09.2026 (raportul T3 2026, p. 40; "
                "depozitele în euro, 2,20% din active, p. 65): un leu mai slab mărește puțin activele în lei"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe TRANSI"),
        PeTitlu("petrolul Brent", LA_FEL,
                "prin OMV Petrom, 6,49% din activul net (buletinul lunar din octombrie 2026, p. 6)"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "prin OMV Petrom, care produce și vinde gaze, prin costul energiei la hoteluri și prin inflație; "
                "nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa: 78,44% din portofoliu sunt acțiuni listate; nemăsurat pe TRANSI"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "TRANSI nu e în BET (compoziția bvb.ro din 06.11.2026, bet.json), dar Banca Transilvania, OMV Petrom "
                "și BRD sunt acolo (20,68%, 16,96% și 6,01%): promovarea pieței aduce bani străini în ele"),
    ),
    # Fișa DIGI (3.12.2026, docs/DIGI-analiza-fundamentala.md): Digi Communications N.V., holding din Olanda; operatorul
    # de telecomunicații în România (cam 52% din vânzări) și Spania (cam 43%), plus Portugalia, Italia, Anglia. Raportează
    # în euro și, din iulie 2026, lucrează în euro (prețurile din România, aliniate la euro). Sursele: raportul pe
    # trimestrul III 2026 („T3 2026”) și raportul anual 2025 („RA 2025”), în `date/cache/documente-digi/`. Măsurătorile
    # pe istoric, nefăcute: „nemăsurat”.
    "DIGI": (
        PeTitlu("dobânda BNR", LA_FEL,
                "creditele sunt în euro, pe EURIBOR (RA 2025, p. 453), deci dobânda BNR nu le scumpește direct; o "
                "atinge prin cât cheltuiesc oamenii din România pe abonamente (cam 52% din vânzări) și prin prețul "
                "cerut acțiunilor, ca pe toată bursa"),
        PeTitlu("inflația anuală", LA_FEL,
                "costurile urcă odată cu inflația (energia și utilitățile, 81,7 mil. euro pe 9 luni 2026; T3 2026, "
                "p. 45); prețurile abonamentelor le mută firma, iar în România sunt în euro din iulie 2026 (T3 2026, "
                "p. 14). Nemăsurat pe DIGI"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o atinge mai direct decât pe toată bursa: creditele sindicalizate, 1.052,4 mil. euro la 31.12.2025, au "
                "dobândă variabilă, pe EURIBOR; un punct procentual în plus costă 10,5 mil. euro pe an înainte de "
                "impozit (RA 2025, p. 453). Obligațiunile, 600 mil. euro, au dobânda fixă, 4,625%, până în 2031 "
                "(p. 43). Dobânzile plătite se acoperă numai de 1,63 ori din profitul din exploatare (fișierul "
                "firmei, rândul 19)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "datoriile în dolari sunt mici (3,4 mil. euro descoperit de cont și 2,0 leasing la 31.12.2025; RA "
                "2025, p. 452); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (RCS Management și dl. Teszári au cam 95% din voturi; fișierul firmei, rândul "
                "30), dar taxele către autorități au urcat la 47,7 mil. euro pe 9 luni 2026, de la 25,2 (T3 2026, "
                "p. 45; cauza nescrisă în raport), iar licențele de spectru se plătesc statului an de an: un buget "
                "strâmt aduce taxe noi pe telecomunicații. Spania (cam 43% din vânzări) nu ține de bugetul României"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "are rating propriu, BB− (S&P) și BB (Fitch), perspectivă stabilă (fișierul firmei, rândul 23); "
                "ratingul României o atinge prin costul la care se refinanțează datoria, jumătate din afacere fiind "
                "în România"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria e mare (2,60 ani de EBITDA; fișierul firmei, rândul 18) și se reînnoiește mereu (creditele "
                "sindicalizate, obligațiunile din 2031): riscul țării îi urcă marja la credite"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită în rapoartele citite (căutat „PNRR” și „nerambursabil” în "
                "rapoartele din 2025–2026); rețelele se fac pe credite și din banii firmei; o simte ca toată bursa; "
                "nemăsurat pe DIGI"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "trăiește din abonamentele oamenilor și ale firmelor, care urmează economia, dar numai pe partea din "
                "România (cam 52% din vânzări): Spania (cam 43%) urmează economia ei, pe care PIB-ul României n-o "
                "atinge. Nemăsurat pe DIGI"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "din iulie 2026 prețurile din România sunt în euro (T3 2026, p. 9 și 14), deci un leu mai slab "
                "scumpește abonamentul în lei al clienților, nu mai micșorează veniturile firmei în euro; datoria, "
                "tot în euro, nu se mai scumpește față de venituri (fișierul firmei, rândul 24). Până atunci un euro "
                "cu 10% mai scump costa 141,5 mil. euro înainte de impozit (RA 2025, p. 452). Dividendul se plătește "
                "în lei, din profitul în euro. Nemăsurat pe DIGI"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe DIGI"),
        PeTitlu("petrolul Brent", ZERO,
                "DIGI nu vinde și nu cumpără petrol; ce face petrolul prin prețuri e prins în rândul inflației. "
                "Punctul e 0. Nemăsurat pe DIGI"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "gazele scumpe urcă prețul energiei electrice, iar rețelele consumă mult: energia și utilitățile, "
                "81,7 mil. euro pe 9 luni 2026 (T3 2026, p. 45), cât 61% din profitul din exploatare al perioadei "
                "(134,7). Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe DIGI"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în BET, cu 4,72% (compoziția "
                "bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la toată bursa"),
    ),
    # Fișa ONE (3.12.2026, docs/ONE-analiza-fundamentala.md): One United Properties S.A., București; dezvoltator
    # imobiliar: vinde locuințe scumpe și închiriază birouri și spații comerciale, prin filiale. Raportează în lei.
    # Sursele: raportul pe trimestrul III 2026 („T3 2026”) și raportul anual 2025 („RA 2025”), în
    # `date/cache/documente-one/`. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "ONE": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge mai mult decât pe toată bursa: clienții cumpără locuințele mai ales cu credit ipotecar în lei, "
                "deci o dobândă mai mare împuținează cumpărătorii; creditele firmei sunt însă în euro, pe EURIBOR "
                "(fișierul firmei, rândul 24). Nemăsurat pe ONE"),
        PeTitlu("inflația anuală", LA_FEL,
                "costul construcțiilor (materialele, manopera) urcă odată cu inflația, iar prețul locuințelor se fixează "
                "la precontractare, cu ani înainte de predare; chiriile sunt în euro (29,1 mil. euro pe 2025; RA 2025, "
                "p. 24). Nemăsurat pe ONE"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o atinge direct: 89,8% din credite sunt în euro, la EURIBOR 3 luni + 1,5–3,0% (T3 2026, p. 22 și "
                "69), iar dobânzile plătite se acoperă numai de 3,83 ori din profitul din exploatare, 1,28 fără "
                "reevaluarea clădirilor (fișierul firmei, rândul 19)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are datorii în dolari; intră în SUA cu sume mici față de grup (un teren în Tennessee; 15 mil. "
                "dolari în Miami, T3 2026, p. 7 și 13); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (fondatorii au 51,54%; fișierul firmei, rândul 30), dar legile despre locuințe o "
                "ating direct: legea nouă a avansurilor (din decembrie 2025) a amânat veniturile, iar sfârșitul cotei "
                "reduse de TVA de 9% a grăbit contractele din septembrie 2026 (T3 2026, p. 10 și 18); un buget strâmt "
                "aduce taxe noi pe locuințe"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin dobânzile la "
                "creditele ipotecare ale clienților și prin costul la care se refinanțează"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria e mare (5,93 ani de EBITDA; fișierul firmei, rândul 18) și se reînnoiește: riscul țării îi "
                "urcă marja la credite"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită în raportul pe trimestrul III 2026 (căutat „PNRR” și "
                "„nerambursabil”); proiectele se fac pe credite, din avansurile clienților și din banii firmei; o simte "
                "ca toată bursa; nemăsurat pe ONE"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge mai mult decât pe toată bursa: firma pune o parte din scăderea pe 9 luni 2026 pe „dinamica "
                "mai slabă a PIB-ului și tendințele mai temperate ale consumului” (T3 2026, p. 19); locuințele scumpe "
                "și birourile urmează economia. Nemăsurat pe ONE"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "o atinge direct: 89,8% din credite sunt în euro, iar moneda firmei e leul; un leu cu 5% mai slab scade "
                "profitul cu 54,8 mil. (RA 2025, p. 136–137); pe 9 luni 2026, pierderea nerealizată din curs, 57,7 "
                "mil. (T3 2026, p. 49). Chiriile, în euro, acoperă o parte (fișierul firmei, rândul 24). Nemăsurat pe "
                "ONE"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe ONE"),
        PeTitlu("petrolul Brent", ZERO,
                "ONE nu vinde și nu cumpără petrol; ce face petrolul prin prețuri (transportul, materialele) e prins în "
                "rândul inflației. Punctul e 0. Nemăsurat pe ONE"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "gazele scumpe urcă prețul materialelor de construcție (cimentul, oțelul), prins în rândul inflației; "
                "clădirile consumă energie, dar utilitățile se refacturează chiriașilor, prin taxele de serviciu (RA "
                "2025, p. 168). Punctul e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe ONE"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în BET, cu 1,03% (compoziția "
                "bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la toată bursa"),
    ),
    # Fișa CFH (3.12.2026, docs/CFH-analiza-fundamentala.md): Cris-Tim Family Holding S.A., Filipeștii de Pădure;
    # producătorul de mezeluri Cris-Tim, cu mâncăruri gata preparate; vinde mai ales prin marile magazine din România.
    # Raportează în lei. Sursele: raportul pe trimestrul III 2026 („T3 2026”), raportul anual 2025 („RA 2025”), bugetul
    # (raportul curent 05/2026) și bugetul actualizat (raportul curent 25/2026), în `date/cache/documente-cfh/`. Toate
    # rândurile o ating; măsurătorile pe istoric, nefăcute (un an la bursă): „nemăsurat”.
    "CFH": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge puțin: clienții cumpără mezeluri din venitul curent, nu pe credit, iar datoria e mică (0,47 "
                "ani de EBITDA; fișierul firmei, rândul 18); overdraftul pentru carne (90,6 mil. la 30.09.2026, T3 "
                "2026, p. 52) are moneda nescrisă. Nemăsurat pe CFH"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge direct, prin costuri: carnea (materiile prime, 55,1% din vânzări în 2025), salariile (costul "
                "cu angajații +27% în 2025; RA 2025, p. 34) și energia; firma le trece în prețuri numai în parte și cu "
                "întârziere, prin negocierile cu marile magazine. Bugetul pe 2026 e făcut pe o inflație de 4,5% "
                "(raportul curent 05/2026, p. 2). Nemăsurat pe CFH"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele bancare și leasingul sunt în euro, fără acoperire (fișierul firmei, rândul 24); datoria e mică "
                "acum, dar crește după achiziția Via Trend (cu un împrumut preluat de 9,38 mil. euro; raportul curent "
                "36/2026)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (fișierul firmei, rândul 24); o simte ca toată bursa, prin banii fondurilor "
                "străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (familia Timiș are 65,49%; fișierul firmei, rândul 30), dar deciziile guvernului o "
                "ating direct: salariul minim (bugetul pe 2026 cuprinde majorarea din iulie 2026; raportul curent "
                "05/2026, p. 2), taxele pe consum (cota standard de TVA a urcat de la 19% la 21% în 2025; RA 2025, "
                "p. 17) și ajutorul de stat pentru fabrică (226 mil. din 374, programul național INVESTALIM, prin AFIR; "
                "RA 2025, p. 75), plătit din bugetul statului; un buget strâmt aduce taxe noi pe muncă și pe consum"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin costul creditelor "
                "și prin banii fondurilor străine"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria e mică (0,47 ani de EBITDA), dar crește după achiziția din 27.11.2026 (estimat cam 1,1 ani; "
                "fișierul firmei, rândul 18): riscul țării îi urcă marja la creditele noi"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită: ajutorul de stat pentru fabrică (226 mil. lei) vine din programul "
                "național multianual al guvernului, INVESTALIM (RA 2025, p. 75), prins la rândul guvernului; o simte "
                "ca toată bursa; nemăsurat pe CFH"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "mezelurile sunt consum zilnic, mai puțin legat de economie decât locuințele sau mașinile; o economie "
                "slabă împinge cumpărătorii spre produsele ieftine (firma are și o marcă pentru „consumatorii "
                "sensibili la preț”; T3 2026, p. 10). Nemăsurat pe CFH"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditele și leasingul sunt în euro, fără acoperire, iar moneda firmei e leul: un leu cu 5% mai slab "
                "scade profitul net cu 7,46 mil. (RA 2025, p. 240–242); exporturile, cam 6% din vânzări (T3 2026, "
                "p. 15), aduc puțini euro (fișierul firmei, rândul 24). Nemăsurat pe CFH"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe CFH"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge prin carburanți: mezelurile ajung la magazine cu flota proprie de camioane frigorifice (T3 "
                "2026, p. 12), iar bugetul "
                "actualizat pune „creșterea prețurilor la carburanți” între costurile peste buget (raportul curent "
                "25/2026, p. 1). Nemăsurat pe CFH"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge prin costuri: fabricile (fierbere, afumare) și cele nouă depozite frigorifice (T3 2026, p. "
                "12) consumă gaze și energie electrică, iar "
                "bugetul actualizat pune gazele naturale și energia electrică între costurile peste buget (raportul "
                "curent 25/2026, p. 1). Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe CFH"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în BET, cu 0,73% (compoziția "
                "bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la toată bursa"),
    ),
    # Fișa AQ (3.12.2026, docs/AQ-analiza-fundamentala.md): Aquila Part Prod Com S.A., Ploiești; distribuitor de bunuri
    # de larg consum (95% din venituri), cu logistică și transport; filiale în Republica Moldova și Ungaria. Raportează
    # în lei. Sursele: raportul pe trimestrul III 2026 („T3 2026”) și raportul anual 2025 („RA 2025”), în
    # `date/cache/documente-aq/`. Toate rândurile o ating; măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "AQ": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge prin datorie: datoria netă a urcat la 463,7 mil. (2,97 ani de EBITDA; fișierul firmei, rândul "
                "18), cu o parte din credite pe ROBOR (RA 2025, p. 120–121); clienții cumpără bunuri de larg consum din "
                "venitul curent, nu pe credit. Nemăsurat pe AQ"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge în amândouă părțile: prin cerere (firma scrie că rezultatele depind de „inflația, veniturile "
                "disponibile, nivelul consumului”; T3 2026, p. 15) și prin costuri: salariile (278,1 mil. pe 9 luni 2026), "
                "combustibilul și transportul (76,3 mil.; T3 2026, p. 7). Marja e subțire (1,9% din exploatare pe 12 "
                "luni), deci o scumpire netrecută în prețuri o mănâncă repede. Nemăsurat pe AQ"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele bancare sunt 87,5% în euro, iar leasingul 99,4%, fără acoperire (fișierul firmei, rândul 24); "
                "creditele noi sunt pe EURIBOR plus marjă (RA 2025, p. 120–121)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (fișierul firmei, rândul 24); o simte ca toată bursa, prin banii fondurilor "
                "străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (fondatorii au 50,33%; fișierul firmei, rândul 30), dar deciziile guvernului o ating "
                "direct: taxele pe consum (firma pune „impozitele aplicabile” între condițiile care îi ating rezultatele; "
                "T3 2026, p. 15) și salariul minim, pe o firmă cu mulți angajați în depozite și transport; un buget "
                "strâmt aduce taxe noi pe muncă și pe consum"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin costul creditelor "
                "și prin banii fondurilor străine"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria a crescut (463,7 mil. la 30.09.2026, față de 391,3 la 31.12.2025): riscul țării îi urcă marja "
                "la creditele noi"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită în raportul anual 2025; o simte ca toată bursa, prin economie; "
                "nemăsurat pe AQ"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge prin consum: „într-un mediu economic nefavorabil […] clienții pot reduce frecvența cu care "
                "achiziționează bunuri de larg consum sau pot alege opțiuni mai ieftine” (T3 2026, p. 15); vinde și în "
                "Republica Moldova și Ungaria. Nemăsurat pe AQ"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditele și leasingul sunt aproape toate în euro, fără acoperire, iar moneda firmei e leul: "
                "diferențele de curs au costat 20,1 mil. pe 9 luni 2026, față de 9,4 acum un an (T3 2026, p. 18; "
                "fișierul firmei, rândul 24); filialele din Moldova și Ungaria aduc și leul moldovenesc și forintul. "
                "Nemăsurat pe AQ"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe AQ"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge direct, prin combustibil: flota proprie de camioane, cu „costul combustibilului și al "
                "serviciilor de transport” de 76,3 mil. pe 9 luni 2026 (69,5 acum un an; T3 2026, p. 7). Nemăsurat "
                "pe AQ"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge prin energie: depozitele țin marfa pe trei niveluri de temperatură, ambient, refrigerat și "
                "congelat (RA 2025, p. 17). Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe AQ"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în BET, cu 0,72% (compoziția "
                "bvb.ro din 06.11.2026, bet.json), și în indicii MSCI Frontier și MSCI România (RA 2025, p. 16): "
                "promovarea pieței aduce bani străini, ca la toată bursa"),
    ),
    # Fișa TTS (3.12.2026, docs/TTS-analiza-fundamentala.md): Transport Trade Services S.A., București; logistica de pe
    # coridorul Dunăre – Marea Neagră (expediție, transport fluvial cu NAVROM, operare portuară în Constanța și pe
    # Dunăre). Raportează în lei. Sursele: raportul pe trimestrul III 2026 („T3 2026”), raportul anual 2024 și 2025
    # („RA 2024”, „RA 2025”) și situațiile consolidate 2025 („SF conso 2025”), în `date/cache/documente-tts/`. Toate
    # rândurile o ating; măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "TTS": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge puțin prin datorie: datoria netă e mică (46,8 mil., 0,27 ani de EBITDA; fără leasing, "
                "numerar net; fișierul firmei, rândul 18), iar creditele sunt 84% în euro (rândul 24); mai mult prin "
                "economie și prin banii fondurilor. Nemăsurat pe TTS"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge prin costuri: salariile (117,8 mil. pe 9 luni 2026) și combustibilul flotei; tarifele de "
                "transport și de operare se negociază pe contracte, o parte în euro și dolari (SF conso 2025, p. 65). "
                "Nemăsurat pe TTS"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele sunt 84,4% în euro, pe EURIBOR + 1,2–1,9%, fără acoperire (fișierul firmei, rândul 24; SF "
                "conso 2025, p. 59 și 63)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari, dar încasează în dolari (expunerea netă, +34,4 mil. lei; SF conso 2025, "
                "p. 65); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "statul nu e acționar (niciun acționar majoritar; fișierul firmei, rândul 30), dar deciziile "
                "guvernului o ating prin taxe (pe profit, pe dividende, pe muncă: salariul minim, pe o firmă cu mulți "
                "angajați în flotă și în porturi) și prin banii pentru porturi și pentru navigația pe Dunăre"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin costul creditelor "
                "și prin banii fondurilor străine"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria e mică (46,8 mil. la 30.09.2026): riscul țării îi urcă marja la creditele noi, dar puțin; "
                "o simte mai ales prin banii fondurilor străine"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge direct: modernizarea portului Giurgiu, cofinanțată din fonduri europene (RA 2024, p. 21), și "
                "proiectul FAIRway Danube II al NAVROM, cofinanțat de Uniunea Europeană, pentru navigația pe Dunăre "
                "(raportul curent din 08.10.2025). Nemăsurat pe TTS"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge prin volumele de marfă: minereurile și cărbunele pentru combinatele din Galați, Serbia și "
                "Tulcea (BVC 2026, p. 3), îngrășămintele, produsele chimice; cerealele țin mai mult de recoltă, de "
                "prețurile mondiale și de exporturile Ucrainei decât de PIB-ul României (T3 2026, p. 1–2). Nemăsurat "
                "pe TTS"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditele (84,4%) și leasingul sunt în euro, fără acoperire, iar moneda firmei e leul; o parte din "
                "venituri vin în euro, deci expunerea netă în euro e mai mică decât datoria: −123,9 mil. lei (SF conso "
                "2025, p. 65; fișierul firmei, rândul 24). Nemăsurat pe TTS"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe TTS"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge direct, prin motorina flotei fluviale (NAVROM): conducerea pune „menținerea "
                "prețurilor combustibililor” între premisele estimării pe 2026 (T3 2026, p. 25). Nemăsurat pe TTS"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge prin marfă: îngrășămintele și produsele chimice transportate se fac din gaze, iar o "
                "fabrică oprită de gazele scumpe nu mai trimite marfă (T3 2026, p. 4–25, mărfurile). Nemăsurat: "
                "seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe TTS"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în BET din 20.09.2021, cu "
                "0,66% (compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la "
                "toată bursa"),
    ),
    "EAI": (
        PeTitlu("dobânda BNR", LA_FEL,
                "n-o atinge prin datorie: are numerar net (367,6 mil. la 30.09.2026; fișierul firmei, rândul 16), "
                "iar depozitele de 385,5 mil. aduc venituri financiare (9,0 mil. pe 9 luni 2026; T3 2026, p. 44), "
                "deci o dobândă mai mare o ajută puțin aici; o atinge prin economie, prin investițiile clienților și "
                "prin banii fondurilor. Nemăsurat pe EAI"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge prin costuri: materiile prime (342,9 mil. pe 9 luni 2026: cupru, oțel, componente din "
                "import), salariile (98,6 mil., dublate față de 9 luni 2025, cu filialele noi; T3 2026, p. 44); "
                "prețurile producției industriale +13,8% în septembrie 2026 „semnalează presiuni asupra costurilor” "
                "(T3 2026, p. 5). Contractele EPC au prețul fixat la semnare. Nemăsurat pe EAI"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele de investiții sunt mai ales în euro, pe EURIBOR (99,7% din credite la 31.12.2025; 73% la "
                "30.09.2026), fără acoperire (fișierul firmei, rândul 24); datoria e însă mică față de numerar"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o parte din export merge în SUA (cu Ucraina, aproape 184,5 mil. pe 9 luni "
                "2026; T3 2026, p. 6); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge direct: clienții principali sunt distribuitorii de energie și Transelectrica, iar o parte "
                "din lucrări se plătesc din bani publici; „contextul fiscal poate influența calendarul licitațiilor "
                "și ritmul plăților” (T3 2026, p. 5). Statul nu e acționar (Gheorghe Ciubotaru, 52%)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin costul "
                "creditelor, prin banii publici pentru rețele și prin banii fondurilor străine"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "are numerar net, deci riscul țării nu-i scumpește datoria; o simte prin banii publici pentru "
                "energie și prin banii fondurilor străine"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge direct: investițiile operatorilor de rețea sunt „finanțate în bună măsură prin Fondul "
                "pentru Modernizare”; după încheierea PNRR (august 2026), rămân Fondul pentru Modernizare și "
                "investițiile private, iar electrificarea căilor ferate a trecut de pe PNRR pe Fondul pentru "
                "Modernizare (T3 2026, p. 5). Nemăsurat pe EAI"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge prin investiții: construcțiile au crescut cu 15,4% pe 8 luni 2026, în recesiunea tehnică "
                "din semestrul I (T3 2026, p. 5); comenzile țin mai mult de programele de rețele și de energie decât "
                "de PIB. Nemăsurat pe EAI"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditele sunt mai ales în euro, fără acoperire (rândul 24), dar exportul (~32% din vânzări) și "
                "activele în euro (62,9 mil. la 31.12.2025) acoperă o parte; „deprecierea leului sprijină exporturile, "
                "dar scumpește componentele din import” (T3 2026, p. 5). Nemăsurat pe EAI"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe EAI"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge puțin, prin transport și prin prețurile energiei, care cresc costurile; mai mult prin "
                "investițiile în energie, care urcă odată cu prețurile ei. Nemăsurat pe EAI"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge prin investițiile în energie: prețurile mari ale energiei grăbesc parcurile, stocarea în "
                "baterii (BESS: peste 9 GW de proiecte în România; T3 2026, p. 5) și rețelele, adică comenzile "
                "firmei. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe EAI"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în BET din 21.09.2026, cu "
                "0,62% (compoziția bvb.ro din 06.11.2026, bet.json): promovarea pieței aduce bani străini, ca la "
                "toată bursa"),
    ),
    "ATB": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge direct prin datorie: credite bancare de 339,0 mil. la 30.09.2026, cu numerar de 1,0 mil. "
                "(datoria netă, 3,97 ori EBITDA; fișierul firmei, rândurile 16 și 18); partea în lei (linia "
                "Unicredit, 114,5 mil., și linia BT) e pe ROBOR. Nemăsurat pe ATB"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge prin costuri (materiile prime, salariile, energia), în timp ce prețurile medicamentelor "
                "compensate sunt plafonate: costul crește, prețul nu; pe 9 luni 2026 marja din exploatare a scăzut "
                "la 4,5% (rândul 29). Nemăsurat pe ATB"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "58–63% din credite sunt în euro (BEI și creditul de investiții BT), fără acoperire găsită (fișierul "
                "firmei, rândul 24)"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; o parte din export se încasează în dolari, iar acolo creanțele depășesc "
                "datoriile (raportul anual 2025, p. 26); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge direct, pe trei căi: statul e acționar majoritar (Ministerul Sănătății, 53,02%) și a cerut "
                "90% din profitul pe 2025 ca dividend (Memorandumul din 16.04.2026); taxa clawback (28,7 mil. pe 9 "
                "luni 2026) și prețurile medicamentelor compensate le stabilește statul; spitalele plătesc cu "
                "întârziere când bugetul e strâns (creanțele se încasează în ~193 de zile; T3 2026, p. 3–4 și 44)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin costul "
                "creditelor, prin bugetul sănătății și prin banii fondurilor străine"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "cu datoria de 339 mil., riscul țării îi scumpește creditele; o simte și prin bugetul sănătății și "
                "prin banii fondurilor străine"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge prin investiții: fabrica de produse sterile (200,1 mil., din care 85 mil. ajutor de stat) "
                "și STEP INOVA a+ (374,5 mil.) au bani publici și europeni (fișierul firmei, rândul 12). Nemăsurat "
                "pe ATB"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge prin piața farmaceutică și puterea de cumpărare: piața a scăzut cu 7,2% pe 9 luni 2026, iar "
                "vânzările în țară cu 11% (T3 2026, p. 3–4); medicamentele se cumpără și la economie slabă, dar "
                "bugetul sănătății se strânge. Nemăsurat pe ATB"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditele sunt mai ales în euro, fără acoperire: pe 9 luni 2026, pierderea din reevaluarea lor a fost "
                "6,89 mil. (T3 2026, p. 25); exportul (208,6 mil. pe 9 luni) acoperă o parte (rândul 24). Nemăsurat "
                "pe ATB"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe ATB"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge puțin, prin transport (exportul, distribuția în țară) și prin prețul energiei; nemăsurat "
                "pe ATB"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge prin costul energiei în fabrici (sinteza, sterilizarea); nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe ATB"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "firmă de stat: regulile OCDE pentru guvernanța firmelor de stat o ating (conducerea, dividendele "
                "cerute de stat); e în BET, BET-XT și BET Plus, deci promovarea pieței aduce bani străini, ca la "
                "toată bursa"),
    ),
    # BVB e chiar bursa (fișa BVB, 4.12.2026, un document de lucru privat): venitul vine din câte se
    # tranzacționează, din câte firme se listează și din capitalizare (taxele Depozitarului Central), deci tot ce
    # mișcă piața o atinge, de obicei mai tare decât pe o firmă oarecare. Toate rândurile, „la fel”.
    "BVB": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge pe două căi, în sens opus: dobânzile mari trag banii spre depozite și titluri de stat, deci "
                "mai puține tranzacții cu acțiuni (venitul ei); dar grupul are ~199 mil. în depozite și titluri de stat "
                "(fișierul firmei, rândul 16), care câștigă mai mult. N-are credite. Nemăsurat pe BVB"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge prin costuri: salariile sunt cea mai mare cheltuială (33,3 din 63,3 mil. cheltuieli "
                "operaționale pe 9 luni 2026, grupul, T3 2026, p. 19), și prin dobânzile care o urmează; "
                "comisioanele sunt procente din valoarea tranzacțiilor, deci urcă odată cu prețurile. Nemăsurat pe BVB"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "n-are credite; leasingul sediului (19,16 mil.) poate fi în euro, moneda necitită (fișierul firmei, "
                "rândul 24); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are datorii în dolari; o simte ca toată bursa, prin banii fondurilor străine, care pleacă din "
                "piețele mici când dobânzile americane urcă: mai puține tranzacții, deci mai puține comisioane"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "listările statului (Hidroelectrica în 2023) i-au adus cele mai mari venituri din oferte; un buget "
                "strâmtorat poate grăbi vânzarea de acțiuni ale statului prin bursă, iar un guvern instabil ține "
                "investitorii departe"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României mișcă banii fondurilor străine, "
                "deci volumele"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "n-are credite; riscul țării ține investitorii străini departe de bursă, deci de comisioanele ei"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge indirect: proiectele cu bani europeni urcă profiturile firmelor listate și apetitul pentru "
                "acțiuni; nemăsurat pe BVB"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o economie în creștere aduce listări noi și tranzacții mai multe; nemăsurat pe BVB"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "venituri în lei; leasingul poate fi în euro (rândul 24); un leu slab îndepărtează investitorii "
                "străini. Nemăsurat pe BVB"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; la BVB, prin volume și prin capitalizarea de pe care "
                "Depozitarul își ia taxele. Nemăsurat pe BVB"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge prin capitalizarea firmelor de energie, cele mai mari de la bursă (taxele Depozitarului "
                "Central urcă odată cu capitalizarea, T3 2026, p. 3); nemăsurat pe BVB"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "la fel ca petrolul: prin capitalizarea și volumele firmelor de energie listate; nemăsurat: seria TTF "
                "nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; panica scade prețurile, dar poate urca volumele pe termen scurt. Nemăsurat pe BVB"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "o atinge direct: promovarea la piață emergentă (FTSE, MSCI) e scopul ei declarat și aduce bani "
                "străini și tranzacții; BVB e în FTSE Global Micro Cap și în FTSE Mondo Visione Exchanges (T3 2026, "
                "p. 29)"),
    ),
    # Fișa SFG (4.12.2026, docs/SFG-analiza-fundamentala.md): Sphera Franchise Group S.A., restaurantele KFC, Pizza Hut și
    # Taco Bell din România, KFC în Italia și Moldova. Raportează în lei; 85,7% din vânzări în România. Sursele: raportul pe
    # trimestrul III 2026 („T3 2026”) și raportul anual 2025 („RA 2025”), în `date/cache/documente-sfg/`. Toate
    # rândurile o ating; măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "SFG": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge prin cerere: oamenii cu rate mai mari mănâncă mai rar în oraș; creditele firmei sunt în euro, "
                "pe EURIBOR (fișierul firmei, rândul 24), deci dobânda BNR nu le scumpește direct. Nemăsurat pe SFG"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge în amândouă părțile: inflația de peste 10% din prima jumătate a lui 2026 „a erodat venitul "
                "disponibil”, deci traficul în restaurante, iar costurile urcă și ele: alimentele (31,3% din vânzări în "
                "T3 2026), salariile (22,4%), utilitățile (T3 2026, p. 7 și 16). Firma a ales să nu scumpească "
                "meniul cât inflația. Nemăsurat pe SFG"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "toate creditele bancare sunt în euro, pe EURIBOR 3M plus marjă, fără acoperire (RA 2025, p. 263–264; "
                "fișierul firmei, rândul 24): dobânda BCE îi mută direct costul creditelor"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari (RA 2025, p. 268–269); o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge direct: majorarea TVA la 21% și celelalte măsuri fiscale au scumpit consumul, iar firma "
                "pune scăderea traficului pe „incertitudinea prelungită privind cadrul fiscal și politic din România” "
                "(T3 2026, p. 16); salariul minim îi urcă costul cu personalul, pe o rețea cu mulți angajați"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin costul creditelor "
                "noi și prin banii fondurilor străine"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "creditele (159,4 mil. la 30.09.2026) se reînnoiesc la bănci din România (UniCredit, din 28.10.2026): "
                "riscul țării le urcă marja"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită; o simte prin economie și consum; nemăsurat pe SFG"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge prin consum: vânzările au scăzut în T2 2026, când consumul gospodăriilor a slăbit, și au "
                "revenit pe creștere în T3 (T3 2026, p. 6–8); 85,7% din vânzări vin din România. Nemăsurat pe SFG"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "creditele sunt în euro, fără acoperire (1,4% pe curs = 5,9 mil. la profitul înainte de impozit; RA "
                "2025, p. 268–269), iar chiriile și redevențele (6% din vânzări, lui Yum!) sunt legate de euro; "
                "pierderile din curs au urcat costurile financiare în T3 2026 (p. 7). Vânzările sunt în lei"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe SFG"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge indirect, prin transportul mărfii și prin livrările la domiciliu (~19% din vânzări, bugetul "
                "2026, p. 2), și prin prețurile la alimente. Nemăsurat pe SFG"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge prin utilități: bucătăriile restaurantelor; firma numără utilitățile între costurile cu "
                "inflație (T3 2026, p. 16). Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe SFG"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); e în FTSE Russell Global Micro "
                "Cap din 2022 (bugetul 2022, p. 3): promovarea pieței aduce bani străini, ca la toată bursa"),
    ),
    # Fișa AROBS (4.12.2026, docs/AROBS-analiza-fundamentala.md): AROBS Transilvania Software S.A., software la comandă
    # pentru clienți din străinătate, produse proprii și sisteme integrate pentru stat. 69% din venituri în valută (26% din
    # SUA), costurile mai ales în lei (salariile). Sursele: raportul pe trimestrul III 2026 („T3 2026”) și raportul anual
    # 2025 („RA 2025”), în `date/cache/documente-arobs/`. Un rând nu o atinge ca pe toată bursa: leul față de euro (un
    # leu mai slab o ajută). Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "AROBS": (
        PeTitlu("dobânda BNR", LA_FEL,
                "n-o atinge prin credite: are numerar net (162,2 mil. la 30.09.2026), iar creditele, mici, sunt în euro "
                "(fișierul firmei, rândurile 16 și 24); o simte ca toată bursa, fiindcă o acțiune de creștere se compară "
                "cu titlurile de stat. Nemăsurat pe AROBS"),
        PeTitlu("inflația anuală", LA_FEL,
                "o atinge prin costul principal, salariile (costul serviciilor software „se compune din salariile și "
                "beneficiile” angajaților; T3 2026, p. 55), care urcă odată cu prețurile din țară, pe când 69% din venituri sunt "
                "în valută, pe contracte cu clienți din străinătate. Nemăsurat pe AROBS"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "creditele bancare (19,6 mil. la 30.09.2026) sunt în euro, pe EURIBOR 1M + 1,1% (fișierul firmei, rândul "
                "24): dobânda BCE le mută costul, dar suma e mică; prin clienții din Europa, cererea de software urmează "
                "costul banilor de acolo. Nemăsurat pe AROBS"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are credite în dolari; 26% din venituri vin din SUA (119 mil. pe 9 luni 2026; T3 2026, p. 16), unde "
                "cererea de software urmează costul banilor; o simte și ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge direct prin divizia de sisteme integrate (18% din venituri pe 9 luni 2026, 83% din ea clienți "
                "publici, ca APIA): un buget strâmtorat amână contractele statului (80,9 mil. semnate și neîncepute; T3 "
                "2026, p. 4–6); măsurile fiscale îi urcă și costul cu salariile"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin banii fondurilor "
                "străine și prin bugetul clienților publici"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "n-are nevoie de credite noi (numerar net); riscul țării o atinge prin banii fondurilor străine și prin "
                "plata la timp a contractelor cu statul"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "o atinge direct: o parte din contractele publice sunt finanțate prin PNRR (sistemul informatic al ANOFM, "
                "cu Power Net Consulting, din 26.08.2025; sistemul de tip low-code al Universității Babeș-Bolyai, 9,94 "
                "mil.; RA 2025, p. 20 și 31). Nemăsurat pe AROBS"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge mai puțin decât pe toată bursa: 69% din venituri vin din străinătate; economia României "
                "contează pentru produse (TrackGPS, programele pentru farmacii și firme) și pentru sistemele integrate. "
                "Nemăsurat pe AROBS"),
        PeTitlu("leul față de euro (cursul BNR)", ZERO,
                "pe AROBS, un leu mai slab ajută: 69% din venituri sunt în valută (315 mil. pe 9 luni 2026), iar costurile "
                "sunt mai ales în lei; pe 9 luni 2026, diferențele de curs au adus 7,4 mil. la profit (transcrierea "
                "conferinței pe 9 luni, p. 7), iar în T3 2026 profitul a scăzut față de T2 tocmai fiindcă leul „s-a "
                "depreciat mult mai puțin față de dolar” (T3 2026, p. 4). Creditele în euro sunt mici față de numerarul în "
                "euro (fișierul firmei, rândul 24). Invers decât pe toată bursa; scorul are numai „la fel” și „nu o "
                "atinge”, deci punctul e 0. Nemăsurat pe AROBS"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine, și prin clienții din SUA (26% din venituri), care "
                "cheltuiesc pe software mai ușor când economia americană merge bine; nemăsurat pe AROBS"),
        PeTitlu("petrolul Brent", LA_FEL,
                "o atinge indirect, ca toată bursa, prin inflație; clienții TrackGPS (flotele de transport) simt "
                "carburantul. Nemăsurat pe AROBS"),
        PeTitlu("gazele în Europa (TTF)", LA_FEL,
                "o atinge puțin: birourile; mai mult, prin clienții industriali din Europa (software pentru "
                "automobile, unul din cei doi piloni ai serviciilor; T3 2026, p. 42). Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe AROBS"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); promovarea pieței aduce bani "
                "străini, ca la toată bursa"),
    ),
    # Fișa IMP (5.12.2026, docs/IMP-analiza-fundamentala.md): Impact Developer & Contractor S.A., dezvoltator de
    # cartiere de locuințe (Greenfield Băneasa, Boreal Plus, Aria Verdi), cu firma de construcții RCTI. Apartamentele se
    # vând în euro, 69,8% din credite sunt în euro; clienții cumpără cu credit ipotecar. Sursele: raportul pe trimestrul
    # III 2026 („T3 2026”) și raportul anual 2025 („RA 2025”), în `date/cache/documente-imp/`. Două rânduri nu o ating
    # (petrolul, gazele: prinse în inflație), ca la ONE. Măsurătorile pe istoric, nefăcute: „nemăsurat”.
    "IMP": (
        PeTitlu("dobânda BNR", LA_FEL,
                "o atinge mai mult decât pe toată bursa: clienții cumpără apartamentele mai ales cu credit ipotecar în "
                "lei, deci o dobândă mai mare împuținează cumpărătorii; 30% din creditele firmei sunt în lei (Vista Bank; "
                "fișierul firmei, rândul 24), iar dobânzile plătite se acoperă de 4,27 ori din profitul din exploatare, "
                "deloc fără reevaluarea clădirilor (rândul 19). Nemăsurat pe IMP"),
        PeTitlu("inflația anuală", LA_FEL,
                "costul construcțiilor (materialele, manopera) urcă odată cu inflația, iar prețul apartamentelor se "
                "fixează la vânzare, înainte de predare; RCTI construiește și pentru alții, pe contracte cu preț "
                "stabilit. Firma pune scăderea din 2026 și pe „presiunile inflaționiste” (T3 2026, p. 25). Nemăsurat pe "
                "IMP"),
        PeTitlu("dobânda BCE (facilitatea de depozit)", LA_FEL,
                "o atinge direct: 69,8% din credite sunt în euro (obligațiunile, Libra, Alpha Bank, Garanti BBVA; T3 "
                "2026, p. 80–81), la EURIBOR plus marjă (fișierul firmei, rândul 24). Nemăsurat pe IMP"),
        PeTitlu("dobânda Fed (limita de sus)", LA_FEL,
                "n-are datorii în dolari și nici afaceri în SUA; o simte ca toată bursa, prin banii fondurilor străine"),
        PeTitlu("deficitul bugetar și guvernul", LA_FEL,
                "o atinge direct prin taxe: firma pune scăderea vânzărilor de apartamente din 2026 (45 pe 9 luni, față de "
                "227) „în principal” pe creșterea TVA-ului la 21% (T3 2026, p. 8, 20 și 25); un buget strâmt aduce taxe "
                "noi pe locuințe. Statul nu e acționar (Gheorghe Iaciu are 58,52%; fișierul firmei, rândul 30)"),
        PeTitlu("ratingul și perspectiva", LA_FEL,
                "n-are rating propriu (fișierul firmei, rândul 23); ratingul României o atinge prin dobânzile la "
                "creditele ipotecare ale clienților și prin costul la care se refinanțează"),
        PeTitlu("CDS-ul pe 5 ani (prețul asigurării împotriva neplății)", LA_FEL,
                "datoria se reînnoiește des: obligațiunile de 6,58 mil. euro se plătesc pe 24.12.2026, cele de 3 mil. "
                "euro pe 12.02.2027 (fișierul firmei, rândul 24); fără reevaluări, datoria netă ar cere 67 de ani de "
                "EBITDA (rândul 18): riscul țării îi urcă marja la credite"),
        PeTitlu("PNRR și fondurile UE", LA_FEL,
                "nicio finanțare europeană găsită în raportul pe trimestrul III 2026 (căutat „PNRR”, „nerambursabil” și "
                "„fonduri europene”); proiectele se fac pe credite, din avansurile clienților și din banii firmei; o "
                "simte ca toată bursa; nemăsurat pe IMP"),
        PeTitlu("PIB-ul, creșterea față de același trimestru al anului trecut", LA_FEL,
                "o atinge mai mult decât pe toată bursa: cererea de locuințe urmează salariile și încrederea; firma pune "
                "scăderea și pe „mediul economic incert” (T3 2026, p. 8 și 25). Nemăsurat pe IMP"),
        PeTitlu("leul față de euro (cursul BNR)", LA_FEL,
                "o atinge direct: 69,8% din credite sunt în euro, iar moneda firmei e leul; apartamentele se vând în "
                "euro, o acoperire „naturală”, nemăsurată de firmă, dar cumpărătorii câștigă în lei (fișierul firmei, "
                "rândul 24). Nemăsurat pe IMP"),
        PeTitlu("S&P 500, câștigul peste inflația americană", LA_FEL,
                "ca toată bursa, prin banii fondurilor străine; nemăsurat pe IMP"),
        PeTitlu("petrolul Brent", ZERO,
                "IMP nu vinde și nu cumpără petrol; ce face petrolul prin prețuri (transportul, materialele) e prins în "
                "rândul inflației. Punctul e 0. Nemăsurat pe IMP"),
        PeTitlu("gazele în Europa (TTF)", ZERO,
                "gazele scumpe urcă prețul materialelor de construcție (cimentul, oțelul), prins în rândul inflației. "
                "Punctul e 0. Nemăsurat: seria TTF nu e la noi"),
        PeTitlu("indicele fricii (VIX)", LA_FEL,
                "ca toată bursa; nemăsurat pe IMP"),
        PeTitlu("FTSE, MSCI, OCDE", LA_FEL,
                "regulile OCDE pentru firmele de stat nu i se aplică (firmă privată); promovarea pieței aduce bani "
                "străini, ca la toată bursa"),
    ),
}


# Pe un titlu fără reguli scrise (planul fișelor pe firme, pasul 2, aprobat de autor pe 20.11.2026): fiecare rând
# rămâne cu punctul general, marcat, până se scriu regulile firmei; nimic nu se presupune despre firmă.
NESCRIS = "nescris încă pe firmă: rămâne punctul general, până se citește cum ajunge canalul la firmă"


def scris(simbol: str) -> bool:
    """Titlul are regulile lui scrise de mână (`TITLURI`)."""
    return simbol.upper() in TITLURI


def reguli(simbol: str, factori=None) -> tuple:
    """(factorul general, regula pe titlu), în ordinea scorului general; pe un titlu fără reguli scrise, fiecare rând
    LA_FEL, cu motivul `NESCRIS`. `factori`: rândurile scorului (implicit ediția; pe pagină, cele la zi,
    `macro_la_zi.factori`)."""
    ff = m.FACTORI if factori is None else factori
    if not scris(simbol):
        return tuple((f, PeTitlu(f.ce, LA_FEL, NESCRIS)) for f in ff)
    pe = {r.ce: r for r in TITLURI[simbol.upper()]}
    return tuple((f, pe[f.ce]) for f in ff)


def punct(f: m.Factor, r: PeTitlu, i: int) -> int:
    """Punctul titlului pe coloana i: al scorului general sau 0."""
    return 0 if r.cum == ZERO else m.punct(f, i)[0]


def maxim(simbol: str, factori=None) -> int:
    """Maximul scorului pe titlu: ponderile rândurilor care îl ating (un rând ZERO nu poate da nimic)."""
    return sum(f.pondere for f, r in reguli(simbol, factori) if r.cum != ZERO)


def scor(simbol: str, factori=None) -> tuple[int, ...]:
    """Suma punctelor titlului pe fiecare coloană."""
    rr = reguli(simbol, factori)
    return tuple(sum(punct(f, r, i) for f, r in rr) for i in range(len(m.COLOANE)))


def diferite(simbol: str, factori=None) -> tuple:
    """Rândurile al căror punct diferă de cel general pe măcar o coloană: (factorul, [(coloana, general, titlu)])."""
    rez = []
    for f, r in reguli(simbol, factori):
        d = [(c, m.punct(f, i)[0], punct(f, r, i)) for i, c in enumerate(m.COLOANE) if m.punct(f, i)[0] != punct(f, r, i)]
        if d:
            rez.append((f, d))
    return tuple(rez)


def scor_trecut(simbol: str) -> tuple[int, ...]:
    """Scorul titlului în ediția trecută (`macro_scor.TRECUTA`): rândurile care nu-l ating, pe zero."""
    zero = {r.ce for r in TITLURI.get(simbol.upper(), ()) if r.cum == ZERO}
    return tuple(sum(p[i] for ce, (p, _) in m.TRECUTA.items() if ce not in zero) for i in range(len(m.COLOANE)))
