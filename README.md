# Worms3D-Recomp

Recompilation statique de **Worms 3D** (PlayStation 2, version PAL `SLES-51843`) vers une version native pour Windows, et à terme macOS et Linux.

L'objectif est de construire les outils qui traduisent l'exécutable PS2 (MIPS R5900) en code C++ portable, puis de fournir le runtime nécessaire (graphismes, son, manettes, carte mémoire) pour le faire tourner sur PC.

## Fichiers du jeu

Ce dépôt ne contient **aucun** fichier du jeu et n'en contiendra jamais. Pour l'utiliser, il faut posséder le jeu et faire soi-même le dump de son disque.

- Version attendue : Worms 3D PS2 PAL, `SLES-51843`
- Exécutable principal : `SLES_518.43`
- Données : `PS2BNDLS/ZIPDAT.ZIP`

Place ton ISO dans le dossier du dépôt (ou dans `iso/`) : le `.gitignore` empêche de commiter l'ISO, l'ELF et les données extraites.

## Ce qu'on sait du jeu

- L'ELF `SLES_518.43` n'est pas strippé : environ 22 000 fonctions nommées, C++ compilé avec GCC 2.9x, infos de debug `.mdebug`. C'est un gros avantage pour la recompilation.
- Un seul microprogramme VU1 (`MainVU1Renderer`, ~2 000 instructions, labels nommés), découpé en 8 overlays de 2 Ko. VU0 n'est utilisé qu'en mode macro.
- Pas d'overlay de code : tout le code EE est dans `SLES_518.43`. Les modules IOP sont des modules Sony standard (SDK 2.4).

Détails : [docs/analyse-executable.md](docs/analyse-executable.md). Pour extraire l'ELF de ton ISO : `python tools/iso_extract.py "Worms 3D.iso" extracted/ SLES_518.43 MODULES/`.
- Les données du jeu sont dans `ZIPDAT.ZIP` (moteur Xom de Team17).

## Construire

Le dépôt s'appuie sur [PS2Recomp](https://github.com/ran-j/PS2Recomp), ajouté en sous-module dans `external/PS2Recomp`.

```bash
git clone --recurse-submodules https://github.com/Fahze/Worms3D-Recomp.git
# ou, dans un clone existant :
git submodule update --init --recursive
```

Prérequis : CMake 3.21+, un compilateur C++20 (MSVC sous Windows, GCC ou Clang ailleurs), un processeur avec SSE4.1.
Sous Linux, raylib demande les paquets de dev X11/OpenGL/ALSA (`libx11-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev libasound2-dev`) et FFmpeg via pkg-config. Sous macOS : `brew install ffmpeg pkg-config`. Sous Windows, FFmpeg est téléchargé automatiquement. On peut aussi couper FFmpeg avec `-DPS2X_ENABLE_FFMPEG=OFF` (les vidéos ne seront pas décodées).

1. Extraire `SLES_518.43` de son ISO dans `iso/SLES_518.43`.
2. Configurer, puis recompiler l'ELF en C++ (sortie dans `generated/`) :
   ```bash
   cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
   cmake --build build --target recompile
   ```
3. Reconfigurer pour que CMake voie `generated/`, puis construire le jeu :
   ```bash
   cmake -S . -B build
   cmake --build build --target worms3d
   ```
4. Lancer : `build/worms3d iso/SLES_518.43` (l'ELF est relu au lancement pour ses données).

La configuration de la recompilation est dans [`config/worms3d.toml`](config/worms3d.toml). `generated/` est dérivé du jeu et n'est jamais commité.

## État

Projet en tout début : la chaîne de build est en place, le jeu n'a pas encore été recompilé ni lancé.

## Licence

Code du dépôt sous licence MIT (voir [LICENSE.md](LICENSE.md)). Worms 3D est une marque de Team17 ; ce projet n'est ni affilié ni approuvé par Team17.
