# MapLab3D · test LAN pentru două persoane

Versiunea experimentală folosește un modul separat de MapLabSim. Folosiți două profiluri multiplayer cu nume diferite și păstrați-le până la revenirea în campanie. Acest test este destinat unui LAN privat.

## Instalare pe PC2

1. Extrage arhiva versiunii 3D într-un folder nou. Închide Warband, pornește Steam și rulează Instaleaza.cmd. Dacă e necesar, indică folderul jocului fără ghilimele.
2. Rulează MapLab.cmd. La prima pornire introdu adresa IPv4 a gazdei și parola privată de test. Configure.cmd permite schimbarea lor. WSE2 citește aceste date în clar din Client/WSE/MapLab3D/ml3local.ini. Nu trimite acest fișier și nu reutiliza o parolă de cont.
3. Verifică profilul din Multiplayer, apoi revino în meniul principal. Folosește **Start a New Game → Join MapLab3D campaign**. Este o scurtătură pentru conexiunea directă pe UDP 7242. Lista LAN poate afișa doar vechea campanie pe portul 7240.
4. Dacă instalarea este o clonă Git, Actualizeaza.cmd actualizează din ramura main. Folosește această opțiune numai dacă gazda confirmă că versiunea 3D este publicată pe main.

## Testul luptei

1. Intrați amândoi în campanie. Al doilea jucător trebuie să fie liber pe hartă. Primul intră în contact cu o singură bandă de tâlhari, bandiți, dezertori sau pirați, cu maximum 64 de luptători apți.
2. Primul alege **Invite ally to a 3D battle**. Al doilea acceptă în cel mult 90 de secunde. Ambii clienți încearcă automat conectarea la arenă pe UDP 7241.
3. Arena atribuie echipa și echipamentul după ce ambii clienți confirmă încărcarea scenei. Dacă lipsește o confirmare după 120 de secunde de la preluarea rezervării, arena anulează lupta. Nu există reapariții.
4. Un jucător doborât așteaptă finalul alături de coleg. După victorie, înfrângere sau anulare, arena recitește raportul salvat și anunță clienții. După aproximativ trei secunde clienții încearcă automat revenirea în campanie. Prima revenire aplică rezultatul o singură dată. Dacă un transfer eșuează, folosiți același profil și **Start a New Game → Reconnect to the 3D battlefield** la intrare sau **Join MapLab3D campaign** după rezultat. Revenirea înainte de rezultat anulează lupta.
5. La victorie banda dispare. La înfrângere jucătorii se retrag și banda își păstrează răniții și pierde morții. Verificați că a doua reconectare nu dublează rezultatul.

## Limite

O singură luptă la un moment dat, maximum 20 de minute, pe scena multi_scene_1. Serverul folosește echipamentul și statisticile personajului din campanie la intrarea în luptă. Modificatorii de calitate ai obiectelor rămân în campanie. Prizonierii existenți rămân pe hartă. Salvarea aparține gazdei. Testele automate au folosit agenți AI cu eliminări comandate. Trecerea între servere și lupta cu doi oameni necesită test live.

## Dependențe și protocol

Instalatorul verifică SHA-256 pentru [WSE2 1.1.5.8](https://github.com/Ruslan-700/WSE2-Releases/releases/tag/v1.1.5.8), [Native-Coop](https://github.com/Ruslan-700/Native-Coop/tree/54c3601) și [Python 2.7.18](https://www.nuget.org/packages/python2/2.7.18). Python 2 este depășit și este folosit local doar pentru compilare. Arhivele și versiunile precedente se păstrează în WarbandCoopLab/Downloads.

Serverele de campanie și de luptă trebuie să folosească același director WSE/MapLab3D. Campania scrie ml3order.ini, iar arena scrie ml3arena.ini și ml3report.ini. Urmăriți LAB3 în world3.log și field3.log. Evenimentele client 1–5 și 20–30 și 40–44, respectiv server 9–14 și 30–42, sunt subtipuri de campanie. Sloturile de jucător 61–63 rețin cererea, ținta și indexul de profil. Identitatea este legată de ID-ul multiplayer și numele profilului. Rezultatele sunt acceptate doar din dicționarul gazdei pentru rezervarea curentă. Evenimentul 126 transmite identificatorul luptei și starea între arenă și clienți. Ambele servere și ambii clienți trebuie actualizați împreună.

## Salvări pe gazdă

Păstrați aceleași profiluri și nume pe ambele PC-uri. Versiunea nouă verifică salvarea la conectare, la ieșire, înainte de luptă și aproximativ la cinci minute de activitate pe hartă. Dacă o luptă este rezervată, scrierea se amână până la întoarcere. Oprirea serverului în timpul luptei pierde progresul de la ultimul punct salvat.

Pentru copii de siguranță, după oprirea serverului păstrați împreună directorul Documents/Mount&Blade Warband WSE2/MapLab3D/Savegames și fișierele ml3profilesA.wsedict și ml3profilesB.wsedict existente în Game/WSE/MapLab3D. Nu combinați versiuni diferite. La mesajul LAB3 restore blocked verificați copiile înainte de relansare. Versiunea nu importă automat campaniile MapLabSim.

## Inventar și progres individual

Folosește **I** pe hartă pentru inventar și **C** pentru personaj, dacă ai păstrat comenzile implicite. Interfața este în engleză, la fel ca meniurile de test existente. Escape sau Close închide fereastra. Refresh cere serverului o copie nouă.

- Inventar. Selectează un obiect, apoi locul destinației. Dacă ambele obiecte sunt compatibile se schimbă între ele. Pentru anulare selectează din nou obiectul. Previous și Next schimbă pagina fără să pierzi selecția. Serverul verifică tipul echipamentului și cerințele de bază. Poți muta hrana în rucsac, dar poziția internă 9 este rezervată.
- Personaj. Numerele din paranteze indică punctele disponibile. Apasă pe un atribut, o abilitate sau o competență pentru a investi un punct. Abilitățile sunt limitate la o treime din atributul asociat și cel mult 10. Călăria necesită Agilitate. Calul inițial necesită Riding 1. Competențele armelor cresc cu un punct până la 300.
- La prima conectare cu un inventar gol, personajul primește un set de bază cu sabie, scut, armură, arc, săgeți, toiag, hrană, cal, 100 de denari, două puncte de atribut și unul de abilitate. Personajele cu obiecte existente își păstrează inventarul.
- Fiecare învingător primește 100 XP plus 30 XP per inamic apt. Fondul comun este de 20 de denari plus 5 per inamic apt. La simulare, câștigătorul primei victorii asupra bandei primește întregul fond.
- Schimbările sunt blocate în timpul întâlnirilor. La intrarea în luptă, serverul transmite cele nouă poziții de echipament, patru atribute, nouă abilități și șase competențe. Clienții nu aleg identitatea pentru care se aplică schimbările.

## Date și verificare

Sloturile 320–324 ale eroilor de campanie păstrează versiunea inventarului, ultima victorie recompensată, XP, denarii și obiectul acelei victorii. Slotul 320 al grupurilor de bandiți marchează recompensa simulată. Aceste informații sunt în salvarea lumii. Variabilele sheet_ sunt pentru interfața clientului. Indicii primelor 1297 de variabile sunt verificați la compilare.

Testele în procesul dedicat au acoperit izolarea profilurilor, schimburile valide și invalide, repetarea unei cereri, persistența cantităților și modificatorilor, încărcarea unei salvări vechi și codarea datelor pentru ferestre. Mai sunt de verificat cu două persoane afișarea, actualizările prin rețea și echipamentul efectiv după apariția în scenă.

## Actualizare Armate 3D

- Actualizați simultan gazda și ambele instalări client între sesiuni. La prima conectare după actualizare, grupurile formate doar din erou primesc o singură dată șase recruți swadieni.
- Fiecare armată trimite primii 16 soldați apți în ordinea grupurilor. Eroii însoțitori, răniții și rezervele rămân în campanie. Aliații AI luptă în echipa comună și pot continua după căderea jucătorilor.
- Morții sunt eliminați din armata lor, răniții sunt marcați în campanie. La victorie, adversarii doborâți fără a fi uciși devin prizonieri alternativ, până la cinci per armată inclusiv cei existenți. Dacă ambele grupuri sunt pline, restul nu sunt recrutați. Înfrângerea nu acordă recompense. Anularea nu aplică pierderi.
- Denarii se împart egal, cu restul alternativ. Se distribuie cel mult două armuri fără modificatori, câte una de persoană, în ordinea eliminărilor. Prioritatea se schimbă la fiecare recompensă. În lipsa unei armuri se acordă pește, lână sau unelte după mărimea grupului. Un rucsac plin transformă obiectul în 25 de denari.
- În bridge.py, slotul persistent 325 al eroului marchează acordarea inițială, iar 326–328 păstrează morții, răniții și capturile ultimei lupte. Subtipul 14 afișează bilanțul individual. În arena.py, slotul temporar 40 al agentului identifică soldatul din ordin. Variabilele army_ sunt adăugate la finalul listei și sunt folosite pe durata rezervării. Nu încărcați o luptă în curs din versiunea anterioară.
- Teste separate pe servere dedicate cu AI în arenă și rapoarte controlate în campanie. Verificate victoria, înfrângerea, respingerea unei trupe străine, aplicarea o singură dată și păstrarea efectivelor, prizonierilor și recompenselor după reîncărcare. Testul integral cu două PC-uri rămâne necesar.

## Actualizare Party și recrutare

Actualizați ambele servere și ambii clienți între sesiuni. Folosiți instalarea obișnuită. Salvările anterioare păstrează indicii variabilelor. Stocurile se inițializează la prima vizită, iar experiența pentru promovări se acumulează din noile victorii 3D.

1. Pe hartă, apropie-te de un sat în stare normală și deschide **Party** (implicit **P**). Apasă **Refresh** dacă te-ai deplasat sau colegul tocmai a recrutat. Serverul caută cel mai apropiat sat eligibil la maximum două unități de hartă.
2. **Recruit one** angajează un soldat de cultura satului pentru 10 denari. Satul oferă șase voluntari comuni. La prima verificare după 24 de ore de campanie stocul revine la șase. Limita individuală este 20 de soldați plus cinci pentru fiecare punct de Leadership. Eroul și prizonierii nu ocupă aceste locuri. În arena 3D intră în continuare maximum 16 soldați apți per jucător.
3. **Total**, **Hurt** și **Ready** arată efectivul, răniții și numărul de promovări disponibile. Alege numele rangului următor pentru a promova un soldat apt cu 20 de denari. După victoria 3D, fiecare soldat desfășurat care a rămas în picioare contribuie cu 40 XP plus 10 per inamic. Experiența este comună soldaților de același tip din aceeași armată. O promovare consumă 50 XP plus 10 pentru fiecare nivel al tipului de trupă. Progresul este plafonat la o promovare per soldat.
4. **Dismiss** concediază un soldat apt. **Release** eliberează un prizonier. Apasă încă o dată același buton pentru confirmare. Eroii sunt protejați. **Previous** și **Next** schimbă pagina. **Close** sau Escape închid fereastra.
5. Pentru test LAN, folosiți același sat și verificați prin Refresh că stocul scade pentru amândoi, iar plata și soldatul apar doar la cumpărător. Verificați apoi o promovare după o victorie, o concediere și revenirea după salvare.

În company.py, sloturile persistente 330 și 331 ale satelor păstrează stocul și ora reînnoirii. Sloturile grupurilor de jucători de la 500 plus ID-ul tipului de trupă păstrează experiența. Versiunea eroului din slotul 320 protejează operațiile repetate. Variabilele roster_ servesc interfeței Party. Subtipurile 25–30 sunt cereri de la client, iar 34–38 transmit răspunsul. bridge.py actualizează experiența la finalul luptei.

Testele pe server dedicat izolat au verificat două profiluri, epuizarea și reînnoirea forțată a stocului, sold insuficient, sat greșit, distanță, cereri repetate, promovare, concediere, eliberare, salvare și reîncărcare. Afișarea și transportul mesajelor între două PC-uri rămân de verificat.

## Actualizare Town și comerț

Actualizați ambele servere și ambii clienți între sesiuni. Instalarea rămâne aceeași. Variabilele versiunii Party își păstrează indicii. Piețele se inițializează la prima vizită.

1. Apropie-te la maximum două unități de hartă de un oraș fără asediu. Deschide **I → Town**. Numele orașului, banii proprii și bugetul comerciantului apar sus. Folosește **Refresh** după deplasare sau după o tranzacție a colegului. **Inventory** revine la echiparea personajului.
2. În stânga alegi dintre nouă mărfuri sau nouă articole de echipament. Comută între **Goods** și **Equipment**. Fiecare oraș are prețuri locale fixe, opt unități inițiale per articol și 1.500 de denari comuni. Stocul și bugetul se resetează la prima vizită după 24 de ore de campanie.
3. Apasă de două ori pe același rând pentru a cumpăra din stânga sau a vinde din dreapta. O tranzacție transferă un obiect sau întregul pachet din poziția aleasă. **Previous** și **Next** schimbă pagina rucsacului. Scoate echipamentul purtat în rucsac înainte de vânzare. Prețul zero indică un articol neacceptat.
4. Pentru produsele din catalog primești 80% din prețul local, rotunjit în jos. Acestea reintră în stoc. Alte obiecte comerciale se vând la o treime din valoarea de bază, fără a apărea în catalog. Cantitatea rămasă reduce proporțional oferta. Calitatea nu modifică prețul. Cumpărăturile sunt de calitate standard.
5. **Heal one soldier** tratează primul soldat regulat rănit pentru 15 denari. **Ransom one prisoner** cedează primul prizonier obișnuit pentru 30 de denari. Serviciile se execută la un singur clic. Interacțiunile sunt în meniu, fără scene 3D de oraș.

În market.py, orașele păstrează bugetul în slotul 340, ora reînnoirii în 341 și cele 18 stocuri în 342–359. Variabilele market_ țin de interfața clientului. Subtipurile 40–44 sunt cereri de la client și 39–42 sunt răspunsuri. Serverul identifică armata și eroul, verifică orașul, stocul, banii și versiunea individuală din slotul 320. Salvarea urmează mecanismul de checkpoint al campaniei.

Test LAN recomandat. Deschideți aceeași piață, cumpărați pe rând ultima unitate dintr-un stoc, verificați cu Refresh și comparați inventarele. Verificați apoi o vânzare în alt oraș și serviciile fiecărui jucător. Testele izolate au acoperit logica serverului cu două profiluri, inclusiv refuzul cererilor repetate, asediul, distanța, bugetul epuizat, rucsacul plin și reîncărcarea salvării. Afișarea și transportul real al mesajelor rămân de verificat pe două PC-uri.
