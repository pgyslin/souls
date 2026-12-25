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
- Assets libres : textures et rochers, troncs, herbes et statue de Poly Haven (https://polyhaven.com, licence CC0). Liste dans `Tools/fetch_polyhaven.py` ; masques d'opacité dans `Tools/make_foliage.py`.
- Animations humaines produites par un rig écrit en Python (`Tools/make_anims.py`), animations des créatures faites dans Blender.
- Le terrain est un maillage Nanite découpé en 64 tuiles, calculé par `Tools/make_world.py`, et non un Landscape : il se régénère par script.
- Le menu et la cinématique utilisent le même décor que la région (`Tools/ue_world.py menu`), pour montrer le vrai jeu.
- Musiques, bruitages et narration générés avec ElevenLabs (compte de l'utilisateur) ; voix : Martin Dupont. La musique du menu reprend celle de l'exploration pour limiter les crédits.
- L'arc se porte dans la main principale ; l'animation est inversée en conséquence.
- XGEController et les modules MCP sont désactivés pour les compilations et les tests automatiques.
- L'identité Git est locale au dépôt. Aucun envoi vers un serveur distant.
