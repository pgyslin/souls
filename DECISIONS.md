# Décisions
- Moteur : UE 5.9.0 (installée). Pas de module expérimental dans le jeu livré, pour faciliter UE6.
- Le CPU détecté est un Ryzen 5 3600, pas un 5600X : l'optimisation vise le 3600.
- Nom du jeu : SUTURE. Module C++ unique `Suture`.
- Réseau : serveur d'écoute, autorité serveur, connexion par IP et recherche LAN. Steam/EOS exigent un compte ; reporté.
- Combat maison en C++ plutôt que GAS : plus simple, moins de dépendances.
- Statistiques : CSV dans `Data/`, importés en Data Tables.
- Squelette humanoïde : Mannequin UE5 (modèle officiel Epic, licence EULA Unreal), ses animations servent de base ;
  armures, armes, monstres et décors sont créés dans Blender. Personnages masqués ou casqués : évite les visages.
- Terrain : maillages Nanite générés dans Blender ; navigation dynamique autour des ennemis (invokers).
- Contenu généré par scripts (`Tools/`) pour rester reproductible.
