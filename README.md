# Worms3D-Recomp

Recompilation statique de **Worms 3D** (PlayStation 2, version PAL `SLES-51843`) vers une version native pour Windows, et à terme macOS et Linux.

L'objectif est de construire les outils qui traduisent l'exécutable PS2 (MIPS R5900) en code C++ portable, puis de fournir le runtime nécessaire (graphismes, son, manettes, carte mémoire) pour le faire tourner sur PC.

## Fichiers du jeu

Ce dépôt ne contient **aucun** fichier du jeu et n'en contiendra jamais. Pour l'utiliser, il faut posséder le jeu (Worms 3D PS2 PAL, `SLES-51843`) et faire soi-même le dump de son disque.

## Ce qu'on sait du jeu

- L'ELF `SLES_518.43` n'est pas strippé : environ 22 000 fonctions nommées, C++ compilé avec GCC 2.9x, infos de debug `.mdebug`. C'est un gros avantage pour la recompilation.
- Un seul microprogramme VU1 (`MainVU1Renderer`, ~2 000 instructions, labels nommés), découpé en 8 overlays de 2 Ko. VU0 n'est utilisé qu'en mode macro.
- Pas d'overlay de code : tout le code EE est dans `SLES_518.43`. Les modules IOP sont des modules Sony standard (SDK 2.4).
- Les données du jeu sont dans `PS2BNDLS/ZIPDAT.ZIP` (moteur Xom de Team17).

## Comment ça marche

Le projet s'appuie sur [PS2Recomp](https://github.com/ran-j/PS2Recomp), un recompilateur statique qui traduit chaque fonction de l'ELF PS2 en C++, puis lie ce code à un runtime qui émule le matériel de la console.

## Documentation

- [Construire le projet](docs/build.md) : extraire les fichiers du jeu, prérequis, étapes de build.
- [Analyse de l'exécutable](docs/analyse-executable.md)

## État

Projet en tout début : la chaîne de build est en place, le jeu n'a pas encore été recompilé ni lancé.

## Licence

Code du dépôt sous licence MIT (voir [LICENSE.md](LICENSE.md)). Worms 3D est une marque de Team17 ; ce projet n'est ni affilié ni approuvé par Team17.
