# Scénarios de démo

[Démo] = fonctionne dans l'application · [Vision] = prévu, non codé aujourd'hui.

## Parcours 1 · Lucía, voyageuse espagnole
1. **Présentation** — elle choisit « Voyageur », profil Voyageuse ; Rafiq lui parle dans sa langue, à l'écrit ou au micro. [Démo]
2. **Profil et goûts** — l'Agent Match (Rafiq) retient ville, dates, budget, intérêts (cuisine, football, artisanat, musique). [Démo]
3. **Recherche** — l'Agent Réservation propose 2 maisons au maximum, libres, avec nom, quartier, distance au stade, prix et packs. [Démo]
4. **Explication** — une phrase par maison : « Dar Lalla Khadija : 100 % Femmes, à 1,4 km du stade, et Khadija parle espagnol. » [Démo]
5. **Packs** — repas maison, visite du souk, hammam ; total affiché avant de confirmer. [Démo]
6. **Réservation** — une seule transaction vérifie chambre libre, profil autorisé, packs proposés. [Démo]
7. **Chambre déjà prise** — jamais réservée deux fois ; une autre maison est proposée tout de suite. [Démo] (`test_double.py`)
8. **Confirmation** — récapitulatif dans « Mes réservations ». [Démo]
9. **Avant l'arrivée** — l'Agent Traducteur & Coutumes explique thé d'accueil, chaussures, mosquée, hammam. [Démo] · Messagerie traduite avec l'hôte. [Vision]
10. **Séjour et avis** — accueil, packs, stade, avis. [Vision]

## Parcours 2 · Khadija, famille hôte à Maârif
1. **Présentation** — « Famille Dar Diyafa » ; salut en Darija avec le français entre parenthèses. [Démo]
2. **Inscription** — « 3ndi bit f Maarif l3a2ilat b 450 dh m3a ftour beldi o hammam » (écrit ou dicté). [Démo]
3. **Compréhension** — l'Agent Hôte Darija extrait ville, quartier, catégorie, prix, packs, règles et confirme. [Démo]
4. **Prix juste** — `suggest_price` ; au-delà de 600 DH, le garde-fou bloque et explique pourquoi. [Démo]
5. **Publication** — la maison apparaît tout de suite chez les voyageurs, annonce traduite FR / EN / ES. [Démo]
6. **Vérification de l'hôte** — identité et visite avant le badge « vérifiée ». [Vision] (démo : `verified = 1`)
7. **Tableau de bord** — qui vient, revenus, chambres libres, prix (refusé au-delà de 600 DH). [Démo]
8. **Accepter / refuser** — refuser libère la chambre. [Démo]
9. **Accueil, paiement, avis** — [Vision]

## Parcours 3 · Les garde-fous
- Un voyageur (homme) demande une maison 100 % Femmes → bloqué, alternatives proposées. [Démo]
- Un hôte publie à 4 000 DH → bloqué, prix juste conseillé. [Démo]
- Deux clics simultanés sur la dernière chambre → une seule réservation. [Démo]
