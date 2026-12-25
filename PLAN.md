# Plan
## Fait
- Étape 1 : accès vérifiés, conception (Docs/CONCEPTION.md).
- Étape 2 : prototype réseau à 2 joueurs.
- Étape 3 : zone de Vharn complète.
- Étape 4 : région entière du Val Cousu, 11 classes, 4 boss (Vharn, la Matriarche des Câbles, Osric, Ouroth).
- Étape 5 : menus, sauvegarde, son, cinématique d'introduction (14 plans, 57 s, narration), version Windows (`Tools/package.sh`).
## Tests réalisés
Les parties sont jouées par des robots (`Source/Suture/SutureBot.cpp`), les menus par de vrais clics et touches simulés (`Tools/script.sh`).
- Chaque classe a battu chacun des quatre boss en solo, difficulté Dur, avec des personnages de niveau élevé.
- Aux niveaux attendus (Dur, solo, 200 à 260 s par essai, donc plusieurs tentatives possibles) :
  Vharn 11 classes sur 11 ; Ouroth 6 sur 11 (Guerrier, Sorcier, Tisse-Faille, Moissonneur, Chronarque à court de temps).
  Matriarche et Osric : ajustés en cours de mesure ; après réglage, seules les classes en échec ont été rejouées.
  Toutes gagnent, sauf le Voleur contre Osric (7 morts en 240 s).
- Parcours complets de la région, du départ à la victoire, dans la version Windows :
  - 4 joueurs, Dur, attributs 9 (Chevalier, Moissonneur, Gunslinger, Chronarque) : 23 min 34, 2 à 3 morts par joueur, aucun blocage.
  - 4 joueurs, Dur, attributs 18 (Guerrier, Clerc, Pisteur, Tisse-Faille) : 24 min 20, 2 blocages dans une Ancre, corrigés depuis.
  - 1 joueur, Facile, Gunslinger : 12 min 50, aucune mort.
- Version Windows finale (après le dernier réglage de lumière) : premier lancement, introduction puis menu ; Ouroth battu à 4 en Normal
  (Voleur, Sorcier, Forge-Âme, Pisteur). Le parcours complet date de la version juste avant, identique hors exposition.
- Réseau dégradé (80 ms, 2 % de pertes, simulés des deux côtés) : Vharn battu à 2 joueurs.
- Facile, Normal et Dur joués ; les trois curseurs changent bien les valeurs en partie, séparément.
- Facile et Normal n'ont pas été joués avec toutes les classes contre tous les boss, seulement Dur.
- Mort et retour après le combat, défaite du groupe, montée de niveau, sauvegarde et reprise, recherche LAN, partie complète.
- Clavier (positions ZQSD) et boutons de manette principaux.
- Son enregistré et mesuré : pas de saturation, narration 4 à 9 dB au-dessus de la musique.
- Environ 93 images/s en 1080p, qualité Haute, Ryzen 5 3600 et RX 9060 XT, avec trois autres copies du jeu sur le même PC.
## Défauts et limites connus
- Aucun être humain n'a encore joué : la sensation des combats et la difficulté sont à confirmer.
- Le multijoueur a été testé avec quatre copies sur un seul PC, pas entre plusieurs PC ni par Internet.
- Sans Steam ni EOS, jouer par Internet demande d'ouvrir le port UDP 7777 ou un VPN.
- Une mise en veille du PC hôte déconnecte les autres joueurs.
- Le Voleur peine contre Osric avec les robots ; à revoir après de vraies parties.
- Les robots ont des niveaux fixés au départ : la vitesse réelle de progression n'est pas mesurée.
- Une saccade ponctuelle est possible lors du premier affichage d'un effet.
- Les robots poursuivent mal la Matriarche au corps à corps : les temps mesurés contre elle sont pessimistes.
## À faire plus tard
- Autres régions, objets et équipements, invitations par Steam ou EOS.
