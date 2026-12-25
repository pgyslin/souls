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

## Deuxième demande (branche `monde-vivant`)
1. Fait : introduction animée, zone de tutoriel (13 étapes), habitants, quêtes secondaires, animaux, bâtiments.
2. Fait : attaques propres à chaque classe, avec effets et sons.
3. Fait : nouveaux modèles des ennemis et des boss.
4. Fait : présentation de chaque boss à l'entrée de son arène.
5. Fait : quête principale en 11 étapes, du Seuil à la mort d'Ouroth.

`main` et la Release v0.1.0 ne changent pas tant que la branche n'est pas validée.

### Tests de cette branche
- Quête principale jouée en entier par script, avec un second joueur connecté : les 11 étapes s'enchaînent, les voiles se ferment et s'ouvrent, le second joueur voit la même progression. Les ennemis y sont tués par une commande de test, pas au combat.
- Tutoriel joué en entier avec les vraies touches.
- Anciennes sauvegardes (Vharn vaincu, puis partie finie) : la quête reprend au bon endroit.
- Présentations des quatre boss filmées ; passage avec Espace vérifié.
- Vharn battu par deux robots (Guerrier et Clerc).
- Script de la quête : `python Tools/make_story_test.py`, puis `bash Tools/script.sh story Saved/tmp/story.txt 135 -SutureHost -SutureNew -SutureMap=ValCousu`.

## Troisième demande (même branche)
1. Fait : touches modifiables au clavier, à la souris et à la manette.
2. Fait : réglages en cinq pages (affichage, son, jeu, interface, commandes).
3. Fait : toute l'interface refaite (menus, jauges, dialogues, quêtes, boss, Ancre, pause, chargement, victoire).
4. Fait : monde embelli (matières du terrain, eau, ciel, lumière, brume, végétation), avec quatre qualités d'image.

### Tests
- Toutes les pages vues en 1280 × 720 et 1024 × 768 ; navigation au clavier et avec des boutons de manette simulés.
- Touches changées, échangées, remises à zéro et sauvegardées ; l'effet est vérifié en partie.
- Tutoriel joué avec les vraies touches (13 étapes sur 13) ; quête principale jouée par script avec un second joueur.
- Les quatre boss battus par des robots sur le nouveau terrain, deux parties à la fois, 60 à 87 images/s.
- Une partie arrêtée après Vharn reprend avec son sceau, ses éclats et sa quête.
- Version Windows : quête principale jouée par script à deux joueurs ; région entière parcourue par trois robots (Guerrier, Clerc, Pisteur, Normal, attributs 18) en 13 min 52, aucun mort, 87 images/s en moyenne en 720p, une image à 262 ms au pire. Seul le fond du suivi de quête a changé ensuite.
- Son d'un combat de boss enregistré : pic à 0,63, aucune saturation.
- Temps par image en 1080p, six points de vue, Ryzen 5 3600 et RX 9060 XT : Basse 4 à 5 ms, Moyenne 7 à 8 ms, Haute 8 à 10 ms, Épique 13 à 18 ms.

### Non testé
- Vraie manette (vibrations comprises), écran ultra-large, plusieurs PC.
