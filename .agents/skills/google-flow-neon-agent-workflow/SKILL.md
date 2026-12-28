---
name: google-flow-neon-agent-workflow
description: >-
  Best-practice production workflow combining Gemini 4 Neon (1M-token reasoning &
  long-form scripting) with Google Flow, Flow Agent (Dec 15, 2026), Veo 3.1, and
  Omni 1.2 Flash. Enforces role separation, physical-defect realism (banning
  photorealistic/8K buzzwords), official 5-block Veo 3.1 structure, observable
  gestures, single camera moves, 8s @ 24fps continuity lock, 3-4s close-up dialogue,
  negation-free negative prompts, separated SFX/Ambient noise sentences, split
  face/outfit Ingredients, Change -> Preserve -> Do not change retouches, and
  3-tier model escalation.
---

# Gemini 4 Neon + Google Flow Agent & Veo 3.1 Realism (Déc. 2026)

Réussir un film **vraiment réaliste** dans **Google Flow** (`Veo 3.1` et `Omni 1.2 Flash`) repose sur deux piliers : une **séparation nette des rôles** entre **Gemini 4 Neon** et **Google Flow Agent**, et la **règle d'or physique** qui bannit les mots-clés génériques (`photorealistic`, `8K`) au profit de défauts concrets et de la structure officielle Google en 5 blocs.

> Linter pré-vol automatique : `scripts/flow_neon_lint.py` (vérifie toutes les règles ci-dessous avant de dépenser le moindre crédit).
> Compagnons : `google-flow-fantasy-realiste-science`, `google-flow-director`, `google-flow-two-phase-pipeline`, `google-flow-video-gen`.

---

## 1. Préparer le film avec Gemini 4 Neon (0 crédit Flow)

1. **Séparation stricte des rôles** : **Gemini 4 Neon** (nov. 2026, fenêtre `1M` tokens) gère le raisonnement, le scénario, les fiches personnages/décors et le découpage ; **Google Flow + son Agent** (déployé le 15 déc. 2026) produisent les plans (`Veo 3.1`, `Omni 1.2 Flash`, `Nano Banana 3`, `Lyria`). Ne demandez jamais de rendu vidéo à Neon.
2. **Fiches fixes par personnage et décor** : verrouillez **2 ou 3 repères visuels immuables** (visage, vêtement, palette) réutilisés tels quels dans chaque plan.
3. **Plans atomiques (`4 à 8 s`) & contrainte `8 s @ 24 ips` Veo 3.1** :
   - Une seule action physique observable au présent par plan.
   - **Contrainte Veo 3.1** : dès que vous utilisez des **Ingredients**, l'**extension de plan** (`Extend`) ou les exports **`1080p`/`4K`**, cadrez systématiquement à **`8 secondes` fixes en `24 ips`**.
   - **Dialogues synchronisés natifs** : gardez la réplique entre **`3 et 4 secondes`** en **plan rapproché fixe** (`close-up` ou `medium shot`).

---

## 2. Règle d'Or du Réalisme Physique (Google Cloud Docs & Veo 3.1, Déc. 2026)

1. **Bannissez `photorealistic`, `hyper-realistic`, `8K`, `4K`, `masterpiece`** : ces mots-clés produisent une peau lissée, cireuse et artificielle. Remplacez-les par des **défauts physiques concrets** :
   ```text
   visible pores, fine facial hair, uneven skin texture, natural asymmetry, directional side light
   ```
   *(Les visages humains restent les plus crédibles en plan rapproché fixe `close-up` ou `medium shot`.)*
2. **Structure officielle Google en 5 blocs (`Veo 3.1`)** :
   `[Cinematography]` + `[Subject]` + `[Action]` + `[Context]` + `[Style & Ambiance]`
3. **Un seul mouvement de caméra simple** : privilégiez `static eye-level`, `slow dolly in`, `orbit` ou `handheld follow`. Ne cumulez **jamais** panoramique + zoom + travelling dans le même plan.
4. **Gestes physiques observables** : préférez `shuffling with hunched shoulders` à une émotion abstraite comme `walking sadly`.
5. **Negative prompts SANS négation** : dans le champ dédié, listez directement les éléments exclus (`wall, frame, airbrushed skin, smooth plastic skin, subtitles, watermark`) — jamais `no walls` ni `don't show walls`.
6. **Audio en phrases séparées (`SFX:` et `Ambient noise:`)** : même si vous remplacez la bande-son au montage (`no dialogue`), nommez précisément les bruitages et l'ambiance dans des phrases séparées (`SFX: ...` / `Ambient noise: ...`), car l'audio natif aide le modèle à caler le rythme physique de la scène.

---

## 3. Exploiter l'Agent Flow, la Continuité & l'Éclairage

1. **Plan-first dans l'Agent Flow** : activez **Agent** dans la zone de prompt pour valider d'abord le découpage (jusqu'à 1 min), les images de référence, la voix off et la musique Lyria avant tout crédit vidéo.
2. **Ingredients séparés + verrou d'identité** : importez une image de référence pour le **visage** et une autre pour la **tenue**, puis terminez par `no distortion, no morphing, keep identity`.
3. **Frames to Video (`Start` + `End`)** : figez première et dernière image pour bloquer toute dérive de décor ou de proportions pendant un mouvement de caméra.
4. **Retouche chirurgicale en 3 blocs (`Change → Preserve → Do not change`)** : corrigez un seul détail (ou une lumière néon) sans tout régénérer.
5. **Éclairage verrouillé & règle `I2V`** :
   - Réutilisez **mot pour mot** la même phrase de lumière dans toute une scène et gardez la source principale du même côté du cadre.
   - En **image-vers-vidéo (`first_frame`)**, **ne redécrivez PAS la lumière statique** (uniquement si elle bouge : néon qui clignote, éclair, personnage traversant un faisceau).
   - Exemple hybride FR/EN :
     ```text
     Low tracking shot, slow push-in. Détective au visage marqué (visible pores, uneven skin texture, natural asymmetry) en imperméable sombre qui s'arrête net, épaules légèrement rentrées sous la pluie dans une ruelle mouillée la nuit. Reflets néon cyan à gauche et magenta à droite sur le bitume, no dialogue. SFX: semelles mouillées s'immobilisant sur le gravier, gouttes sur le tissu imperméable. Ambient noise: pluie nocturne régulière, léger bourdonnement électrique de néon.
     ```
6. **Garde-fous empiriques `LL-36` (plan continu & conformité upload)** :
   - **Plan continu sans coupure interne** : terminez chaque prompt vidéo par `Single continuous unbroken shot from start to finish with zero cuts and zero dissolves. Natural organic camera texture` (évitez `film grain` / `35mm film` qui déclenchent parfois des bordures noires irrégulières, et préférez `mist` / `fog` à `white veil` pour éviter un effet de drap blanc littéral).
   - **Politique d'upload mineurs (passe double 100 % conforme)** : Google Flow refuse l'upload d'images contenant des visages rapprochés de mineurs (`0 cr` débité). Utilisez **`Frames-to-Video`** (`F0` / `F0+F_end`) sur les paysages, créatures, accessoires, plans larges et morphings, puis **`Ingredients-to-Video`** avec uniquement des actifs sans mineur (`BG_*`, `PROP_*`, `CHAR_*` adultes) + ADN visuel verrouillé pour les plans rapprochés avec de jeunes personnages.

---

## 4. Échelle de Crédits & Modèles en 3 Paliers

| Étape | Modèle / réglage | Objectif |
| :--- | :--- | :--- |
| **1. Brouillon (Draft)** | `Veo 3.1 - Lite` (`5 cr / 8s`) ou `Omni 1.2 Flash 360p` | Tester cadrage et mouvement à moindre coût |
| **2. Ajustement (Adjust)** | `Omni 1.2 Flash (720p)` ou `Fast` | Valider Ingredients et continuité |
| **3. Rendu final (Final)** | `Veo 3.1 Quality` (`8 s @ 24 ips`) | Exporter **uniquement** les plans déjà validés |

---

## 5. Documentation Officielle Google & Écosystème GitHub (Déc. 2026)

- **Documentation officielle Google** :
  - [Video generation prompt guide (Google Cloud Docs, déc. 2026)](https://docs.cloud.google.com/gemini/platform/models/video/video-gen-prompt-guide) — structure des plans, audio en phrases séparées (`SFX:` / `Ambient noise:`), negative prompts sans négation.
  - [Ultimate prompting guide for Veo 3.1 (Google Cloud Blog)](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1) — méthode officielle en 5 blocs + Ingredients to Video + First and Last Frame.
  - [How to create effective prompts with Veo 3 (Google DeepMind)](https://deepmind.google/models/veo/prompt-guide/) — personnages, jeu d'acteur et dialogues synchronisés `3–4 s`.
- **Dépôts GitHub de référence** :
  - [`agbelemi/google-flow-scripting-skill`](https://github.com/agbelemi/google-flow-scripting-skill) — continuité personnages/décors, planches-contacts `2x1`/`3x1`/`2x2`, validation Python `validate.py`.
  - [`ffroliva/gflow-cli`](https://github.com/ffroliva/gflow-cli) & [`GTAI-1/flow-mcp`](https://github.com/GTAI-1/flow-mcp) — CLI & serveur MCP pilotant Veo 3.1 / Omni en lot avec l'abonnement Google AI.
  - [`cnemri/awesome-gemini-omni`](https://github.com/cnemri/awesome-gemini-omni) — guides et cas pratiques Gemini Omni & Flow.
  - [`geekjourneyx/awesome-ai-video-prompts`](https://github.com/geekjourneyx/awesome-ai-video-prompts) — modèles de prompts, vocabulaire caméra et synchro audio-vidéo.

---

## 6. Linter Pré-Vol (`scripts/flow_neon_lint.py`)

```bash
python3 scripts/flow_neon_lint.py --shots shots.json
python3 scripts/flow_neon_lint.py --negative-prompt "airbrushed skin, wall, frame, watermark"
python3 scripts/flow_neon_lint.py --retouch-file retouch.txt
```
