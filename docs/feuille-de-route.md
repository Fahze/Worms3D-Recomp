# Premier passage de recompilation et feuille de route

Passage fait le 17 décembre 2026 avec PS2Recomp `a25c97a` (le commit du sous-module), sur `SLES_518.43` (SHA-1 `64759fbf3595b123ab919b14f1b03ba1f0d361f7`), sous Linux avec GCC 13.

## Ce qui marche déjà

| Étape | Résultat |
|---|---|
| `ps2_analyzer` | 7 s. 366 fonctions du SDK reconnues et liées à des handlers du runtime (`malloc`, `sceGs*`, `sceSif*`, `sceCd*`, libc…), 1 table de sauts. |
| `ps2_recomp` | 12 s. 22 273 fonctions, 21 903 recompilées et 370 stubs. **0 instruction non gérée, 0 échec de décodage, 0 erreur.** 353 Mo de C++. |
| Compilation du C++ avec `ps2_runtime` | Aucune erreur de compilation. Le build ne passe qu'en compilant `register_functions.cpp` en `-O0` (voir plus bas). |
| Lancement | Le jeu démarre, règle le mode vidéo PAL, initialise SIF/RPC, lit le disque et charge les vrais modules IOP du disque (`LIBSD`, `SDRDRV`, `STREAM`, `SIO2MAN`, `PADMAN`, `MTAPMAN`, `USBD`). Le runtime tourne à 50 VSync/s. |

**Où il s'arrête** : écran noir, boucle infinie dans `sceMtapInit` (0x433570). Le jeu attend que le serveur RPC de `MTAPMAN.IRX` (SID `0x80000901`) réponde au `sceSifBindRpc`, et ce serveur ne répond jamais.

## Ce qui casse, par catégorie

### Instructions

Rien à signaler. Aucune instruction R5900 n'est non gérée. Le jeu utilise peu le VU0 en mode macro : environ 800 instructions COP2 (`vmula`, `vmadd`, `lqc2`/`sqc2`…), toutes traduites.

Il y a 6 726 avertissements « unresolved JR/JALR ». Ce sont les appels virtuels C++ (`jalr` via la vtable) : ils passent par `runtime->lookupFunction`. Ça fonctionne, mais c'est plus lent qu'un appel direct.

### Build

1. **`register_functions.cpp` bloque GCC.** Ce fichier généré fait 51 Mo : c'est une seule fonction de 464 000 affectations. En `-O2`, GCC tourne plus d'une heure sur ce fichier, et avec LTO l'édition de liens ne finit pas non plus. En `-O0`, le fichier compile en une minute.
   Correctif à mettre dans notre `CMakeLists.txt` :
   ```cmake
   set_source_files_properties(generated/register_functions.cpp PROPERTIES COMPILE_OPTIONS "-O0")  # /Od sous MSVC
   ```
   Il faudrait aussi le signaler en amont à PS2Recomp : une table statique `constexpr` remplacerait avantageusement la fonction.
2. **LTO** : il faut `-DPS2X_ENABLE_LTO=OFF` pour itérer, sinon l'édition de liens prend des heures.
3. **Temps de build** : comptez environ 40 minutes sur 4 cœurs pour les 22 000 fichiers en unity build. Notre cible `worms3d` n'active pas le unity build : à ajouter.
4. **`stubs = []` dans `config/worms3d.toml`** : le passage ci-dessus utilisait la config générée par `ps2_analyzer`, avec 366 stubs. Sans eux, `malloc`, `sceGs*` et les autres resteraient du code PS2 recompilé au lieu de passer par le runtime. Il faut générer la liste avec `ps2_analyzer` et la versionner (des noms et des adresses, aucune donnée du jeu).

### Accès au disque

1. **Le jeu lit le disque par secteurs** (`sceCdRead` LBN 0x10, puis il parse lui-même l'ISO9660). Il faut donc une image disque : le runtime sait en lire une (`IoPaths::cdImage`), mais `main.cpp` ne permet pas de la fournir. Pour le test, je l'ai passée par une variable d'environnement (`PS2X_CD_IMAGE`). À ajouter proprement, par exemple avec un argument `--cd <iso>` ou un game override.
2. **Les modules sont chargés depuis `host0:modules/xxx.irx`** (chemin de développement, en minuscules), pas depuis `cdrom0:`. `host0:` pointe vers le dossier de l'ELF : il faut un dossier `modules/` en minuscules à côté de l'ELF. Sans lui, `libsd` retombe sur un HLE qui ne gère que le RPC et pas les imports directs de `STREAM.IRX` : on a vu 550 000 appels non gérés en 2 minutes. `iso_extract.py` pourrait créer ce dossier.
3. **Vidéos** : `FMV/FMV2/SEGA.PSS` est la première chose que le jeu joue. Il faut donc les FMV dans l'image disque.

### Appels système (EE)

La libkernel liée contient 144 numéros de syscall, dont 41 ne sont pas gérés par le dispatcher du runtime : `0`, `3`, `5`–`15`, `39`, `40`, `59`, `63`, `76`–`79`, `96`, `99`, `102`, `107`–`109`, `114`, `117`, `123`, `125`, `126`, `252`, `253`, et les négatifs `-38`, `-56`, `-58`, `-103`, `-106`, `-254`, `-255`. Ce sont surtout des appels de reset, d'exec, de TLB et des RFU que le jeu n'appelle sans doute pas. Aucun n'a été rencontré pendant le lancement. On ne s'en occupe que s'ils apparaissent dans les logs.

### IOP

- Les vrais IRX du disque se chargent et s'exécutent tous dans `ps2xIOP`.
- **Bloquant actuel** : le serveur RPC de `MTAPMAN.IRX` ne s'enregistre pas (module chargé avec `start=0`, mais aucun `SifRegisterRpc` pour `0x80000901`). Il faut regarder le thread de `mtapman` côté IOP et sa dépendance à `sio2man`. Solution de contournement possible : un HLE minimal de multitap (« pas de multitap branché »).
- `SDRDRV`/`STREAM` : le son passe par le SPU2 émulé de `ps2xIOP`. Il est à vérifier une fois les menus atteints.

### GS / VU

- **VU1** : un seul programme, `MainVU1Renderer`, découpé en 8 morceaux (`.DVP.overlay`, environ 16 Ko, dans `.vutext`). Il n'est pas recompilé : le runtime a un interpréteur VU1 et VIF1, qu'il faudra éprouver sur le rendu du terrain et des vers. Plus tard, recompiler ce programme en C++ pour la vitesse.
- **VU0 micro** : un seul `vcallmsr` (`sceDevVu0Exec`), routé vers `executeVU0Microprogram`.
- **GS** : backend logiciel (`gs_cpu_backend`) et frontend GIF présents. On n'a encore rien dessiné : le jeu bloque avant la première image.

## Feuille de route

1. **Build reproductible** (dans ce dépôt) : `-O0` sur `register_functions.cpp`, LTO coupé par défaut en Debug et en itération, unity build sur `worms3d`, stubs générés par `ps2_analyzer` dans `config/worms3d.toml`.
2. **Lancement depuis l'ISO** : option `--cd` (ou game override) pour l'image disque, et dossier `modules/` pour `host0:`.
3. **Débloquer `sceMtapInit`** : comprendre pourquoi `MTAPMAN.IRX` n'enregistre pas son RPC, ou écrire un HLE multitap minimal.
4. **Première image** : jouer `SEGA.PSS` et `T17LOGO.PSS` (décodage MPEG via FFmpeg dans le runtime), puis atteindre le menu principal. On verra alors le GS et le VU1 au travail.
5. **Données** : vérifier la lecture de `ZIPDAT.ZIP` (moteur Xom) et des streams audio (`.MIC`, `.VAG`).
6. **Partie jouable** : manette (`PADMAN`), carte mémoire (`MCMAN`/`MCSERV` vers `mc0/`), son.
7. **Performance** : recompiler le programme VU1, résoudre les appels virtuels fréquents en appels directs, réactiver LTO pour les builds de release.
8. **Portage** : build Windows (MSVC) d'abord, puis Linux et macOS via la CI existante.

## Reproduire

```bash
python tools/iso_extract.py "Worms 3D.iso" extracted/ SLES_518.43 SYSTEM.CNF MODULES/ PS2BNDLS/ FMV/
ps2_analyzer extracted/SLES_518.43 config.toml   # stubs
ps2_recomp config.toml
# compiler avec PS2X_ENABLE_LTO=OFF et register_functions.cpp en -O0
# dossier extracted/modules/ en minuscules = copie de extracted/MODULES/
PS2X_CD_IMAGE="Worms 3D.iso" ps2EntryRunner extracted/SLES_518.43   # nécessite le correctif main.cpp
```
