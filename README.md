# MapLab PC2

Client experimental pentru testarea unei campanii Warband în LAN. Ai nevoie de Windows 10/11 pe 64 de biți, Warband instalat cu Native și Steam. Conectarea simultană a două PC-uri rămâne de testat.

## Instalare și sincronizare

Cu [Git pentru Windows](https://git-scm.com/download/win), deschide un terminal în folderul unde vrei instalatorul și execută o singură dată

    git clone https://github.com/alexbuturuga/MapLab-PC2.git

1. Închide jocul și rulează **Instaleaza.cmd** din folderul MapLab-PC2. Dacă jocul e în altă bibliotecă Steam, introdu calea folderului MountBlade Warband fără ghilimele.
2. Pornește Steam și **MapLab.cmd**. Alege Multiplayer → Join a Campaign → Local Area Network → MapLabSim. Cere gazdei adresa și parola în privat.
3. La următoarea versiune, închide jocul și rulează **Actualizeaza.cmd**. Acesta descarcă modificările din main și reconstruiește modulul. Gazda trebuie să ruleze aceeași versiune.

Fără Git, descarcă [arhiva ZIP](https://github.com/alexbuturuga/MapLab-PC2/archive/refs/heads/main.zip), extrage și rulează Instaleaza.cmd. Repetă la fiecare actualizare.

## Ce se instalează

Instalatorul verifică SHA-256 pentru [WSE2 1.1.5.8](https://github.com/Ruslan-700/WSE2-Releases/releases/tag/v1.1.5.8), [Native-Coop de K700](https://github.com/Ruslan-700/Native-Coop/tree/54c3601) și [Python 2.7.18 portabil](https://www.nuget.org/packages/python2/2.7.18). Python 2 este depășit și este folosit local doar pentru compilarea modulului de referință. Dependențele se descarcă separat de la autori.

Jocul original rămâne intact. Clientul se află în `%LOCALAPPDATA%\WarbandCoopLab\Client`. Instalatorul actualizează MapLabSim separat de vechiul MapLab. Păstrează arhivele, compilările și copiile anterioare în Downloads din WarbandCoopLab, deci spațiul ocupat crește cu fiecare actualizare.

## Proba de luptă

Într-o întâlnire cu o singură bandă, verifică numărul de combatanți și alege Simulate skirmish. Probabilitatea victoriei este proporția luptătorilor proprii din totalul celor apți. Pierzătorul se retrage. Nu există încă luptă 3D, pradă sau pierderi. Pentru întâlniri comune ori alte armate alege Leave. Verifică dacă celălalt jucător rămâne mobil și vede retragerea.

Protocolul experimental rezervă evenimentele server 9–10 și client 1–2, sloturile de jucător 61–62 pentru cerere și adversar și variabilele lab_sequence, lab_ticket, lab_ours și lab_theirs. Ambele capete trebuie să folosească aceeași versiune.
