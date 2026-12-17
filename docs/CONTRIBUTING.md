# Règles du dépôt

- **Fichiers du jeu** : jamais commités (ISO, ELF, `SLES_*`, IRX, données extraites). Chacun fournit son propre dump. La CI refuse tout fichier du jeu, tout ELF MIPS et tout fichier de plus de 5 Mo.
- **Branches** : `feature` ou `feature/sous-feature-xx`, en minuscules avec des tirets.
- **`main`** : on n'y pousse pas directement. Tout passe par une pull request, et la CI doit être verte pour fusionner. Pas de force-push ni de suppression.
- **Commits** : aucune attribution à un assistant IA (pas de `Co-Authored-By`, pas de lien de session).

## CI

`.github/workflows/ci.yml` lance à chaque PR et push sur `main` :

| Job | Rôle |
|---|---|
| Règles du dépôt | fichiers du jeu, nom de branche, attribution dans les commits |
| Outils Python | compile les scripts de `tools/` |
| Build | `cmake` + `ctest` sur Windows, Linux et macOS, dès qu'un `CMakeLists.txt` existe |

## Protection de `main`

Le ruleset est versionné dans `.github/rulesets/main.json`. Pour l'appliquer : *Settings → Rules → Rulesets → New ruleset → Import a ruleset*, choisir ce fichier, puis *Create*.
