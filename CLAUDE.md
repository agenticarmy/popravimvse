# popravimvse.si – navodila za vsako spremembo

Stalno navodilo lastnika (Sebastjan Stjepanović): vsaka sprememba strani mora ostati
**Schema.org**, **SEO**, **GEO** in **agentic-search** optimizirana. Ne sprašuj znova, naredi vedno.

Postopek:
1. Uredi `content/*.html` (JSON glava: title ≤ 65 znakov, description 70–160 znakov, h1, lead, crumb) ali `build.py`.
2. Nova poslovna dejstva (cena, plačilo, publika, območje) vnesi povsod: vsebina, FAQ (`<details>` → FAQPage), JSON-LD v `build.py` (business_ld, hour_price, Service), `llms.txt` (Ključna dejstva). Brez protislovij med stranmi.
3. Pred gradnjo `git fetch --depth=2000 origin main` in preveri `git rev-parse --is-shallow-repository` = false: plitev klon da napačne datume (sitemap lastmod, datePublished/dateModified – 14. 12. 2026 je 26 strani v živo kazalo 28. 10. namesto 25.–27. 10.).
   `python3 build.py`, nato preveri: vsi JSON-LD bloki se parsajo, dolžine meta, sitemap, 301 v `root/.htaccess` za odstranjene strani.
   Če build izpiše »pisava nima znakov«, zaženi `python3 tools/pisava.py` (podmnožica Archivo iz `fonts-src/`) in build znova.
   Zgodbe (`content/reference__*.html`) se samodejno pokažejo na straneh storitev iz `about` (ožje: `primer_za`), če jih vsebina še ne povezuje.
   Mobilno preveri pri 320, 360 in 412 px: brez vodoravnega drsenja (mreže z `minmax(0, 1fr)`).
4. Commit + push. Objava je samodejna: cron v cPanelu vsakih 30 minut (ob :00 in :30) naredi `git pull` z GitHuba (main) in, če je kaj novega,
   Deploy (`.cpanel.yml` kopira `public/` v `public_html`); dnevnik `/home/igvzfmyz/deploy.log`. Vse na `main` gre torej v živo v ≤ 30 min,
   zato spremembe strani pripravi na ločeni veji in jih na `main` prenesi šele, ko Sebastjan reče »objavi«.
   IZJEMA – nov video (Sebastjan, 14. 11. 2026): ko Sebastjan sporoči, da je video na YouTubu objavljen, je to že »objavi« za vse,
   kar ta video zadeva: vgradnja na ustrezno stran (VideoObject, poglavja, razdelek z id, FAQ, llms.txt, Short) gre takoj na `main`
   (veja → ff → push → preveri živo stran), in v Google Business Profile objaviš post (3 ležeče izreze 4:3 iz videa, brez telefona v besedilu,
   gumb »Learn more« na razdelek) ter dodaš fotografije dela. Ne sprašuj znova. Vprašaj samo, če kaj krši pravila za fotografije/regulirana dela
   ali če gre za spremembo zunaj tega videa. Opisov JAVNIH videov na YouTubu brez potrditve še vedno ne spreminjaj; objavo na YouTubu klikne Sebastjan.
   GBP: URL-ji in postopek v projektnem dokumentu claude/google-business-profile.md (file_upload samo iz /mnt/user-data/uploads po device_stage_files).
   Hostko ne dovoli cron opravil pogosteje kot 1× na 30 min (splošni pogoji, razdelek Omejitve); krajši interval strežnik vsako uro sam vrne na `*/30`. Po objavi preveri živo stran.
   Ročno (če cron ne dela): Git Version Control → Manage → Pull or Deploy → Update from Remote → Deploy HEAD Commit.
   Po vsakem Deployu `.cpanel.yml` zažene `api/_indexnow.php`: IndexNow (Bing, Yandex, Seznam …) dobi samo strani s spremenjeno vsebino
   (ključ `root/0e6f1c85e2fd2860f1c9516442ade4d0.txt`, dnevnik `~/indexnow.log`, stanje `~/povprasevanja/indexnow.json`). Google IndexNow ne uporablja.

Vsebinska pravila:
- Preprost jezik, kratki citabilni stavki, konkretni primeri in številke. Ne izmišljuj dejstev.
- Brez reguliranih del (elektro, vodovod, plin, ometi, betoniranje); v primerih ne omenjaj vtičnic, luči, pip, priklopa ali menjave bojlerjev.
- Čiščenje bojlerja in menjava anode (Sebastjan, 23. 11. 2026): JE storitev (/ciscenje-bojlerja/, navodila za 4 fotografije #fotografije, pošiljanje na popravimvse@gmail.com); anoda in tesnilo prirobnice sta posebna dela (naroči on). Priklopa in menjave bojlerja NE dela.
- V referenci o vikendu ohrani omembo električnega bojlerja in preureditve ogrevanja.
- Fotografije: brez gesel/nalepk, tretjih oseb, registrskih tablic, AI slik; odstrani EXIF/GPS.

Dejstva (25. 10. 2026): 35 €/h, prevoz vključen; prva ura v celoti, nato na minuto natančno; če ne popravi, stranka ne plača nič (natančno: /cenik/#jamstvo – nič, če okvare ne more odpraviti, dela ni mogoče dobiti, je potreben pooblaščeni serviser ali se na kraju izkaže delo z obrtnim dovoljenjem; porabljeni čas s celo prvo uro, če stranka ne nadaljuje mogočega popravila, ne kupi potrebnega dela ali delo prekine; pred preseganjem ocene vpraša);
plačilo samo z gotovino na mestu, račun za vsako delo; DDV ne obračunava – mali davčni zavezanec, na računu »DDV ni obračunan na podlagi 1. odstavka 94. člena ZDDV-1«; ID za DDV SI74333372 ima samo za storitve podjetjem v drugih državah EU (obrnjena davčna obveznost), zato imeniki kažejo »v sistemu DDV« (21. 11. 2026; na strani /cenik/ FAQ, schema vatID); samo posamezniki in gospodinjstva (ne podjetja);
sedež Ronkova ulica 4, 2380 Slovenj Gradec (pisarna), dela iz Pernice pri Mariboru.
Čas se šteje od prihoda k stranki (stisk roke), vožnja ne; dela pon–pet 6–18, zvečer in ob vikendih ne (4. 11. 2026, enako v Google profilu in openingHoursSpecification); material kupi stranka (Sebastjan svetuje, brez pribitka);
potrošni material vključen; nakup materiala na poti k stranki brezplačen samo, če stranka nima prevoza (po dogovoru; vrne znesek z računa); nadaljevanje drug dan brez nove prve ure; zmanjka orodja = se ne šteje;
če kaj ni prav (npr. silikon odstopi), popravi brezplačno; na željo stranke snema ves čas dela (akcijska kamera na prsih, hramba 30 dni, kopija na zahtevo), YouTube samo s posebnim dovoljenjem (le kader dela, pred objavo pokaže stranki) – /zasebnost/#snemanje; v druge prostore NE obljubljaj spremstva stranke; termina se drži – če je preveč zaseden, raje takoj odkloni; brez predplačila.
Pomočnik »Poskusite sami« (27. 10. 2026): UI klepet (root/api/klepet.php, static/js/klepet.js) od 15. 11. 2026 samo na /reference/ in straneh z "pomocnik": true v JSON glavi (build.py klepet_tag; na domači, storitvah, ceniku, lokalnih straneh bi tekmoval s »Pokličite«), svetuje najcenejšo samopomoč, varnostna pravila (brez elektrike, vode pod tlakom, plina), predaja v obrazec; proračun 20 $/mesec (nastavitve), pogovori se shranijo samo s soglasjem 90 dni (/api/klepeti.php).
Google profil podjetja (preverjen 4. 11. 2026): https://www.google.com/maps?cid=17974519320533287577 – v sameAs in hasMap; opis in storitve brez reguliranih del, usklajeni s stranjo.
Komentarji na YouTubu (8. 11. 2026, veja yt-komentarji): /api/komentarji.php?k=… (ključ kot seznam), knjižnica root/api/_komentarji.php,
jutranji cron `40 6 * * * /usr/local/bin/php /home/igvzfmyz/public_html/api/komentarji-cron.php >> /home/igvzfmyz/komentarji.log 2>&1`.
Novi slovenski videi (spremljani kanali + iskanje) → hitri Claude razvrsti → Gemini si video ogleda prek povezave (brez prenosa) → Claude predlaga komentar
in odgovore na vprašanja gledalcev → Sebastjan objavi s klikom (nikoli samodejno; pravila YouTube API III.E.3.d). Odločitve 8. 11.: brez povezav in omemb strani
(kom_has_link zavrne), samo slovenski kanali (10. 11.: govor po Geminiju ≠ sl ali strojni prevod → neprimerno brez klica Claude; tuji kanali in »uradni kanal @… v slovenščini« se ne predlagajo, spremljani dobijo opozorilo), tudi odgovori gledalcem, do 5 predlogov na dan, največ 8 objav na dan. Povezati se sme samo kanal
UCOO6ihJvxkvTwFfNguWNO7w (yt-oauth.php zavrne drugega). Izkušnje v 1. osebi samo iz nastavitev (kom_izkusnje) in »iz_prakse« (_kontekst.json). Podatki tujih videov 30 dni.
Lokalni preizkus: PV_YT_URL, PV_GOOGLE_AUTH_URL, PV_GOOGLE_TOKEN_URL, PV_GOOGLE_REVOKE_URL, PV_GEMINI_URL (+ PV_ANTHROPIC_URL, PV_STORAGE, PV_MAIL_DIR).
Odtoki in kanalizacija (11. 12. 2026): OZS je Sebastjanu potrdil, da sme odmaševati v hiši in stanovanju (umivalnik, WC, cevi v steni) brez obrtnega dovoljenja.
Čiščenje kanalizacije: /ciscenje-kanalizacije/ (storitev, na domači brez ploščice – NO_TILE) + vodniki /ciscenje-kanalizacije/<ime>/ (content/ciscenje-kanalizacije__*.html, GUIDES v build.py, Article).
Območje za kanalizacijo do 60 km od Pernice (KANAL_KM, KANAL_KRAJI; Service areaServed GeoCircle); zunaj običajnega območja samo delo z oceno vsaj 4 ure ali z drugo stranko v bližini isti dan; prevoz vedno vključen, 35 €/h.
Oprema: Kärcher K 5 (do 145 bar, 500 l/h, sesa vodo iz posode), visokotlačna cev do 30 m, kanalizacijska kamera z metrskimi oznakami (50 m; posnetek pregleda stranka dobi na željo – Sebastjan 12. 12.), endoskopski kameri, spirali (15 m za 50–150 mm, aku 7,6 m), nastavki za obloge 40–50 mm.
NI sprejemnika (lokatorja): ne obljubljaj določanja točke ali globine s površine. Ne prazni greznic in MKČN (javna služba), ne čisti javne kanalizacije; v bloku samo odtoke v stanovanju.
Znamke (29. 12. 2026): servisira okna in vrata VSEH proizvajalcev, tudi avstrijskih in nemških (/popravilo-vrat-in-oken/#proizvajalci). Vedno »neodvisni serviser, ni pooblaščeni serviser«; znamka nikoli kot ime (ne »AJM servis Maribor«), brez logotipov, brez schema brand/manufacturer, brez ločenih strani za vsako znamko (doorway) – znamka dobi stran samo z resničnim primerom (Winkhaus, ~9 od 10 PVC oken v praksi: vodnik /popravilo-vrat-in-oken/okovje-winkhaus/ s štirimi primeri, 29. 12. 2026); v garanciji najprej proizvajalec ali monter; vrata z elektroniko samo mehanski del. Imenik /popravilo-vrat-in-oken/proizvajalci/ (29. 12. 2026, Sebastjan: »vse daj na stran«): podatki v content/proizvajalci-oken.json ({{IMENIK}} → tabele po regijah + ItemList Organization z foundingDate/dissolutionDate), vir razpredelnica https://claude.ai/artifact/9TXBvGev33Y1c1CMMTsBVN; samostojni podjetniki brez trgovskega imena (samo ime in priimek) NE gredo na stran; števila v glavi strani (406/308/97) uskladi ob spremembi JSON. Popolnost (29. 12., Sebastjan: manjkala sta MIK Celje in Pirnar): CompanyWall vrne največ 60 zadetkov na iskanje → rezati po regiji in pravni obliki (type) ter preveriti, ali je rezina polna; velika podjetja imajo pogosto drugo glavno SKD (MIK 22.240, Pirnar 46.74, Inotherm 16.230) → vedno preveriti še Bizi kategorijo TSmedia »Stavbno pohištvo« (bizi.si/TSMEDIA/S/stavbno-pohistvo-2901/, ~2034 podjetij) in znane znamke (AJM, MIK, Inotherm, Pirnar, M Sora, Jelovica, Inles, LIP Bled, KLI). Monterji (29. 12., Sebastjan: stranke iščejo monterja z računa, npr. Haas-Dom): dejavnost 43.320 samo z besedo okna/vrata/PVC/ALU v imenu ali z javnega seznama (Eko sklad ZER, ukrep D), trgovine z vgradnjo (Merkur), montažne hiše (okna vgrajena s hišo); blagovna znamka pred pravnim imenom, npr. »Haas-Dom (VAŠ DOM d.o.o.)«. Bauhaus in OBI (29. 12., Sebastjan: ljudje ne vedo, ali velja garancija za okno ali za montažo): vrsta »prodaja«, na svojih straneh vgradnje oken ne ponujata; razdelek #garancija (ZVPot-1 76. člen: vgradnja kot del nakupa = napaka blaga; sicer za vgradnjo odgovarja monter; jamčevalni rok 2 leti, domneva 1 leto).
Glavna prednost (USP, 27. 10. 2026): en mojster namesto desetih – več drobnih popravil v enem obisku (/drobna-popravila/ s seznamom za obkljukanje).
