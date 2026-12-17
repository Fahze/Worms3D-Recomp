# Analyse de l'exécutable de Worms 3D (PS2 PAL)

Première analyse du dump `SLES-51843`. Tout ce qui suit a été lu directement dans l'ISO et l'ELF avec `tools/iso_extract.py` et `readelf`, sauf les points marqués **(hypothèse)**.

## Disque

`SYSTEM.CNF` :

```
BOOT2 = cdrom0:\SLES_518.43;1
VER = 1.01
VMODE = PAL
```

194 fichiers au total :

| Contenu | Fichiers | Remarque |
|---|---|---|
| `SLES_518.43` | 1 | ELF principal, 8 772 408 octets, SHA-1 `64759fbf3595b123ab919b14f1b03ba1f0d361f7` |
| `MODULES/*.IRX` + `IOPRP241.IMG` | 12 | Modules IOP (voir plus bas) |
| `PS2BNDLS/ZIPDAT.ZIP` | 1 | 50 Mo, toutes les données du moteur Xom. `DEFAULT.CFG` contient juste `/BUNDLE` |
| `AUDIO/MUSIC/*.MIC` | 46 | Musiques |
| `*.PSS` | 31 | Vidéos MPEG-2 (lues via libmpeg + IPU) |
| `*.VAG` | 100 | Voix et effets en streaming |

Pas d'autre exécutable ni d'overlay de code EE sur le disque : **tout le code EE est dans `SLES_518.43`**.

## ELF principal

| | |
|---|---|
| Type | `EXEC`, MIPS R5900 (flags `0x20924001` : 5900, eabi64, mips3, noreorder) |
| Point d'entrée | `0x00100008` |
| Segment chargé | un seul `LOAD`, `0x00100000`, 0x4DC548 octets en fichier, 0x5D4554 en mémoire |
| Compilateur | GCC 2.9x (mangling C++ ancien style, `.gcc_except_table`, section `typeinfo`) |
| SDK Sony | 2.4 (`PsIIlibcdvd 2400`, `libpad 2410`, `libmpeg 2300`…) |

Sections utiles :

| Section | Adresse | Taille | Rôle |
|---|---|---|---|
| `.text` | `0x100000` | 3,7 Mo | Code EE |
| `.vutext` | `0x4AC3F0` | 0x4460 | Microcode VU1 + tags DMA/VIF, envoyé tel quel au VU1 |
| `c_class_sect` | `0x4B0880` | 0x9440 | Section propre au moteur **(hypothèse : tables de classes Xom)** |
| `.data` / `.rodata` / `.sdata` | `0x4B9D00`… | ~1,2 Mo | |
| `.bss` + `.sbss` | `0x5DC580` | ~1 Mo | |
| `.mdebug` | | 1,9 Mo | Infos de debug ECOFF (fichiers, lignes, types) |
| `.symtab` | | environ 36 200 entrées | Voir ci-dessous |

### Symboles

L'ELF **n'est pas strippé** :

- 22 270 fonctions (`FUNC`), 9 452 objets, environ 13 300 noms C++ manglés.
- Les noms des classes du jeu et du moteur sont lisibles : `XLuaContext`, `XAnimClipLibrary`, `GunWeaponLogicEntity`, `PS2MemoryCardService`…
- Les chemins des sources sont dans `.mdebug` (`c:\Projects\Xom2\...`).

Bibliothèques reconnues dans les symboles :

- **Lua 5.0** (`$Lua: Lua 5.0 ... $`, 109 fonctions `lua_*`/`luaL_*`) : le jeu a une couche de scripts Lua.
- **zlib** (`inflate 1.0.4`) pour lire `ZIPDAT.ZIP`.
- SDK Sony : libpad, libmtap, libmc, libcdvd, libsdr, libmpeg, libipu, libdma, libgraph (`sceGs*`), libvu0 (`sceDevVu0*`), libscf, SIF.

Un seul `CreateThread`/`StartThread` côté EE **(hypothèse : un thread principal + un thread secondaire, à confirmer en suivant les appels)**.

## Unités vectorielles (VU)

### VU1 : un seul gros microprogramme

Le README disait « 8 microprogrammes VU ». En fait c'est **un seul microprogramme VU1**, `MainVU1Renderer` (`0x4AC3F0` à `0x4B0160`, ~15,7 Ko), assemblé depuis un seul fichier `renderers_preprocessed.vsm`. L'outil DVP de Sony l'a découpé en 8 sections `.DVP.overlay` de 2 Ko (adresses VU `0x0000` à `0x3800`) parce qu'il remplit presque toute la mémoire micro du VU1 (16 Ko). Il est chargé une fois par `DRUploadMicrocode` puis on y saute à différents points d'entrée.

Les labels sont tous dans la table des symboles. Points d'entrée principaux :

| Famille | Exemples de labels |
|---|---|
| Init / contrôle | `InitialEntry`, `DummyGifKick`, `_MatrixUpdate`, `_LightingUpdate`, `_ProjectionUpdate`, `_ShaderUpdate`, `_SetClipEnable` |
| Couleurs | `_ProcessByteColour`, `_ProcessLitColour`, `_ProcessFloatColour`, `_ProcessConstColour`, `_ProcessNoColour` |
| Géométrie | `_TriangleStripRender*`, `_TriangleListRender*`, `_STriangle*` (variantes 02, 04, 12, 14, 42, 44, 224, 244, 424, 444) |
| Skinning | `_Skinned8*`, `_Skinned32*`, `_SkinnedLit*`, `_SkinnedNonLit*`, `_SkinnedConst*`, `TwoBoneSkinning`, `_UpdateBoneList` |
| Sprites | `_SpriteSetRender*`, `_SSpriteSetRender*`, `_FastSpriteRenderer` |
| Eau | `_RenderWaterNew`, `DoWaterClip`, `SetupLayerGeometry` |
| Clipping | `_CLIP_SCAN_FOR_TRIS`, `XMINUS`…`ZPLUS`, `Interpolate_X/Y/Z` |

Conséquence pour la recompilation : il n'y a qu'**un** programme VU1 à traduire ou réimplémenter, avec des points d'entrée nommés. C'est plus simple que 8 programmes séparés.

### VU0 : très peu utilisé

Comptage des instructions dans `.text` :

| Instruction | Nombre |
|---|---|
| COP2 en mode macro (VU0 depuis l'EE) | 383 |
| `qmfc2` / `qmtc2` / `cfc2` / `ctc2` / `bc2` | 135 |
| `lqc2` / `sqc2` | 216 / 99 |
| MMI (instructions 128 bits propres au R5900) | 589 |
| `lq` / `sq` | 44 820 / 41 321 |

Pas de microprogramme VU0 trouvé **(hypothèse : VU0 sert seulement en mode macro pour les maths vectorielles ; à confirmer en cherchant des `vcallms`)**. Le nombre élevé de `lq`/`sq` vient surtout des sauvegardes de registres 128 bits dans les prologues.

## Modules IOP

Chargés depuis `cdrom0:\MODULES\` après un reboot IOP sur `IOPRP241.IMG`.

| Fichier | Nom du module | Version | Rôle |
|---|---|---|---|
| `IOPRP241.IMG` | image IOPRP | SDK 2.4.1 | Remplace le noyau IOP : LOADCORE, THREADMAN, CDVDMAN, CDVDFSV, FILEIO, MODLOAD, SIFCMD… |
| `SIO2MAN.IRX` | sio2man | 2.5 | Bus manette / carte mémoire |
| `PADMAN.IRX` | padman | 4.3 | Manettes |
| `MTAPMAN.IRX` | multitap_manager | 3.1 | Multitap (jeu à plusieurs) |
| `MCMAN.IRX` | mcman | 2.27 | Carte mémoire |
| `MCSERV.IRX` | mcserv | 2.14 | Serveur RPC carte mémoire |
| `LIBSD.IRX` | Sound_Device_Library | 2.1 | SPU2 bas niveau |
| `SDRDRV.IRX` | sdr_driver | 4.1 | Serveur RPC son (libsdr côté EE) |
| `STREAM.IRX` | multi_streamer | 1.2 | Streaming audio (musiques `.MIC`, voix `.VAG`) |
| `USBD.IRX` | USB_driver | 2.4 | Pile USB |
| `USBKB.IRX` | USB_Keyboard_Driver | 2.2 | Clavier USB |
| `USBMOUSE.IRX` | USB MOUSE SAMPLE | 2.2 | Souris USB |

Tous ces modules sont des modules Sony standard, à remplacer par du code PC (HLE), pas à recompiler.

## Ce que ça veut dire pour la suite

1. **Recompilation de l'EE** : un seul ELF, symboles complets, pas d'overlay de code. C'est le cas idéal pour PS2Recomp.
2. **VU1** : un seul microprogramme de ~2 000 instructions avec labels. Deux options : l'interpréter/recompiler, ou réécrire chaque point d'entrée en C++ ou en shader.
3. **IOP** : rien à recompiler, il faut émuler en HLE les services RPC (pad, mc, sdr, stream, cdvd).
4. **Données** : `ZIPDAT.ZIP` se lit avec zlib (déjà dans le jeu).

## Reproduire

```
python tools/iso_extract.py "Worms 3D.iso" extracted/ SLES_518.43 MODULES/ SYSTEM.CNF
readelf -hlSW extracted/SLES_518.43
readelf -sW extracted/SLES_518.43 | grep -E '_\$|__start_\.DVP'   # labels VU1
```
