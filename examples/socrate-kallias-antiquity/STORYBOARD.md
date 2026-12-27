# Storyboard v2 — *Le dialogue retrouvé* (`3 min 11 s`, 30 plans courts)

> **Architecture**: 30 plans serrés (`2,21 s`–`10,10 s`, moyenne **`6,39 s`**), zéro plan long figé, alignement **100 % locuteur → personnage**, transitions `bridge_from_prev` explicites, sous-titres discrets dans la bande noire **sous** la scène (`854x540` en draft, `1920x1200` en final).

## Répartition Phase 1 (Dry Run `480p`) vs Phase 2 (Haute Résolution `1080p`)

| Tier | Nb plans | Phase 1 (`480p` Dry Run) | Phase 2 (`1080p` Final) | Coût estimé Flow |
|---|---:|---|---|---:|
| **`LIPSYNC_SPEAKING`** | `13` | `STILL_KB` (0 cr) | `Veo 3.1 - Lite` (`5 cr`) + Track A `MuseTalk 1.5`/`LatentSync 1.6` (FR, `0 ms` drift) | `65 cr` (+ ~`\$0,02–0,05` Spot T4) |
| **`HERO_MOTION`** | `8` | `STILL_KB` (0 cr) | `Veo 3.1 - Lite` (`5 cr`/clip, 1080p natif) | `40 cr` (optionnel : réduire à 3–4 plans clés = `15–20 cr`) |
| **`STILL_KB`** | `9` | `STILL_KB` (0 cr) | Planche 2K `Nano Banana 3` + Ken Burns `2560x1440` | **`0 cr`** |
| **Total** | **`30`** | **`0` crédit Flow** | **`105 cr` max** (ou **`~60–80 cr`** sélectif) | **Audio FR réutilisé (`0` appel TTS)** |

## Stratégie multilingue de lip-sync (Track A)

- Toutes les répliques françaises existantes (`02_audio/kallias_v2_3min_48k.wav`) sont **préservées intégralement** (zéro dérive de voix).
- Pour chaque plan `LIPSYNC_SPEAKING` (`V2-03`..`V2-20`), on génère une prise silencieuse naturelle (`NO DIALOGUE`) puis on applique le lip-sync guidé par l'audio (`MuseTalk 1.5` / `LatentSync 1.6`, indépendant de la langue : FR, EN, ES…).
- Pour une future version anglaise ou autre langue, il suffit de remplacer la piste audio (`02_audio/<lang>/`) et relancer la passe Track A sur les mêmes prises vidéo !
