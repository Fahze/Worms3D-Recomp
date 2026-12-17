# Construire Worms3D-Recomp

## Fichiers du jeu

Le dépôt ne contient aucun fichier du jeu. Il faut posséder Worms 3D PS2 PAL (`SLES-51843`) et faire soi-même le dump de son disque.

Place ton ISO dans le dossier du dépôt (ou dans `iso/`) : le `.gitignore` empêche de commiter l'ISO, l'ELF, les données extraites et le code généré (`generated/`).

Extrais l'exécutable et les modules IOP :

```bash
python tools/iso_extract.py "Worms 3D.iso" extracted/ SLES_518.43 MODULES/
```

## Prérequis

- CMake 3.21+, un compilateur C++20 (MSVC sous Windows, GCC ou Clang ailleurs), un processeur avec SSE4.1.
- Linux : paquets de dev pour raylib (`libx11-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev libasound2-dev`) et FFmpeg via pkg-config.
- macOS : `brew install ffmpeg pkg-config`.
- Windows : FFmpeg est téléchargé automatiquement.

On peut couper FFmpeg avec `-DPS2X_ENABLE_FFMPEG=OFF` : les vidéos ne seront alors pas décodées.

## Sources

Le build s'appuie sur [PS2Recomp](https://github.com/ran-j/PS2Recomp), en sous-module dans `external/PS2Recomp`.

```bash
git clone --recurse-submodules https://github.com/Fahze/Worms3D-Recomp.git
# ou, dans un clone existant :
git submodule update --init --recursive
```

## Étapes

1. Configurer, puis recompiler l'ELF en C++ (sortie dans `generated/`) :
   ```bash
   cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
   cmake --build build --target recompile
   ```
2. Reconfigurer pour que CMake voie `generated/`, puis construire le jeu :
   ```bash
   cmake -S . -B build
   cmake --build build --target worms3d
   ```
3. Lancer : `build/worms3d extracted/SLES_518.43` (l'ELF est relu au lancement pour ses données).

La configuration de la recompilation est dans [`config/worms3d.toml`](../config/worms3d.toml).

## Comment le build est organisé

- Les outils de PS2Recomp (`ps2_recomp`, `ps2_analyzer`) sont construits en projet externe (`ExternalProject`), parce que leur CMake suppose être le projet racine.
- Le runtime de PS2Recomp est inclus directement avec `add_subdirectory`.
- La cible `recompile` lance `ps2_recomp` via `cmake/RunRecomp.cmake` depuis la racine du dépôt.
- La cible `worms3d` n'existe qu'une fois `generated/register_functions.cpp` présent.
