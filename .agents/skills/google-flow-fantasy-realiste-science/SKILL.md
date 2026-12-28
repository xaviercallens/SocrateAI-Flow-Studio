---
name: google-flow-fantasy-realiste-science
description: >-
  Cinematic style Bible, preset, and 5-block Veo 3.1 prompt builder for the
  "fantasyrealistescience" genre on Google Flow & Nano Banana 3: live-action
  35mm high fantasy grounded in concrete physical imperfections (banning
  photorealistic/8K buzzwords), frustrated 24-node crystal lattices, musical
  harmonics, NeverEnding Story-inspired family storytelling, bespoke Lyria 4
  1980s synth-pop + emotional film scores, and zero-drift asset-first production.
---

# `fantasyrealistescience` — Style Cinéma & Skill Google Flow (v1.1)

Le style **`fantasyrealistescience`** marie la **haute fantasy en prises de vues réelles 35mm** (défauts physiques concrets, grain organique, lumière latérale motivée — **zéro mot-clé plastique** `photorealistic` / `8K`) avec l'**émerveillement scientifique authentique** (cristal à 24 facettes « parfait frustré », harmonies musicales `2:1` et `3:2`, double échelle) et une narration familiale accessible façon *L'Histoire sans fin*.

> Compagnons : `google-flow-neon-agent-workflow`, `google-flow-director`, `google-flow-two-phase-pipeline`, `google-drive-media-delivery`.
> Preset JSON : `styles/fantasyrealistescience.json` · Générateur CLI 5 blocs : `scripts/frs_prompt_builder.py`.

---

## 1. Règle d'Or du Réalisme Physique (Google Cloud Docs & Veo 3.1, Déc. 2026)

- **Bannir les mots-clés génériques** : ne jamais écrire `photorealistic`, `hyper-realistic`, `ultra-realistic`, `8K`, `4K` ou `masterpiece` (ils lissent la peau et donnent un rendu plastique/CGI).
- **Décrire des défauts physiques concrets** :
  - **Visages (gros plan / plan moyen fixe)** : `visible pores, fine facial hair, uneven skin texture, natural asymmetry, directional side light`.
- **Créatures & matières** : `individual feather barbs, wind-ruffled fur strands, weathered stone, woven wool, micro-scratches on aged bronze, natural organic camera texture` *(évitez `film grain` qui peut déclencher des bordures irrégulières en fin de plan, `LL-36`)*.
- **Plan continu sans coupure (`LL-36`)** : toujours conclure les prompts vidéo par `Single continuous unbroken shot from start to finish with zero cuts and zero dissolves` pour bloquer les fondus internes Veo 3.1 vers `t = 5 s`.
- **Gestes physiques observables** : remplacer les émotions abstraites (`walking sadly`, `looking angrily`) par un geste visible (`shuffling with hunched shoulders`, `jaw tight, fingers gripping the staff`).
- **Structure officielle en 5 blocs Veo 3.1** :
  1. **Cinematography** : un seul mouvement simple (`static eye-level`, `slow dolly in`, `orbit`, `handheld follow`) + focale (`24mm`, `35mm`, `50mm`, `85mm`).
  2. **Subject** : 2–3 repères immuables + texture physique réelle.
  3. **Action** : une seule action physique observable au présent.
  4. **Context** : ancrage spatial du décor.
  5. **Style & Ambiance** : phrase de lumière verrouillée mot pour mot (omise en `I2V` sauf si la lumière bouge) + `no distortion, no morphing, keep identity` + `no dialogue`.
- **Son en phrases séparées** : toujours inclure `SFX: ...` et `Ambient noise: ...` même si la bande-son est remixée au montage — Veo génère l'audio nativement et cela cale le rythme physique de la scène.
- **Negative prompt sans négation** : lister directement les exclusions (`airbrushed skin, smooth plastic skin, glossy CGI, watermark, subtitle text, film border, frame`) — jamais `no ...` ni `don't ...`.
- **Contrainte continuité Veo 3.1** : `8 s` fixes à `24 ips` dès qu'on utilise Ingredients, Extend ou 1080p/4K ; si dialogue synchronisé natif, garder la réplique à `3–4 s` en plan rapproché fixe.

---

## 2. Double Échelle Optique & Antagoniste « Grand Lissage »

1. **Échelle 1 — Monde Réel** : `50mm` / `35mm`, pluie gris-ardoise froide (`6500K`) à la fenêtre contre lampe ambrée (`2700K`) au grenier, **crayon rustique en bois brut** posé à côté du carnet ou tenu en main (jamais derrière l'oreille).
2. **Échelle 2 — Royaume Scientifique Fantastique** : `24mm` aérien / `50–85mm` visages, granit blanc, sel gemme bleu cobalt, **cristal à 24 facettes avec grain de sable doré central** (« parfait frustré »), créatures zoologiquement cohérentes.
3. **Le Grand Lissage (effacement calme, zéro destruction)** : brume blanche mate immaculée sans ombre (`smooth matte-white mist/fog`, jamais `white veil` qui déclenche un drap de tissu) balayant de droite à gauche pour aplatir courbes, flammes et reliefs dans un néant blanc calme — **aucun gravat ni explosion**.

---

## 3. ADN Narratif & Musical (`lyria-4`, Zéro Son de Transition Discordant)

- **Narration accessible dès 10 ans** : Double Échelle = *musicien et sa partition / deux cordes d'un même instrument* ; Pourquoi 24 = *un cristal 100 % parfait casse net, un infime grain de sable (« parfait frustré ») le rend invincible et fait vibrer la musique*.
- **Musique sur mesure `lyria-4` (48 kHz stéréo)** :
  - **Aventure & Finale** : synth-pop d'aventure européenne années 80 entraînante (`122–126 BPM`, arpèges analogiques lumineux, cors héroïques).
  - **Passages tristes / sacrifice** : musique de film acoustique poignante (`68 BPM`, violoncelle solo, piano délicat, cordes de chambre).
  - **Zéro carillon/bip synthétique discordant** entre les plans : uniquement des fondus musicaux doux (`qsin`) + silences respectueux (`~2,0 s` sur un sacrifice).

---

## 4. Utilisation CLI (`scripts/frs_prompt_builder.py`)

```bash
# Prompt 5 blocs Veo 3.1 (Ingredients + peau réaliste + SFX/Ambient séparés + negative prompt sans négation)
python3 scripts/frs_prompt_builder.py prompt \
  --scale real_attic --mode ingredients --human-closeup \
  --camera "Static eye-level medium close-up, 50mm lens" \
  --subject "11-year-old French boy in plain dark navy hoodie, clean ears" \
  --action "lowers his shoulders on a slow breath and picks up the slender rustic wooden pencil resting beside the open vellum book" \
  --context "antique oak attic desk beside a rain-streaked dormer window" \
  --json

# Prompt I2V (omet automatiquement la lumière statique, garde SFX/Ambient pour le rythme physique)
python3 scripts/frs_prompt_builder.py prompt \
  --scale aldenor --mode i2v --creature-detail \
  --camera "Slow dolly in, 50mm lens" \
  --action "the silver stag steps four meters ahead of the crouching boy and lowers its antlers against the advancing smooth white mist"

# Retouche chirurgicale 3 blocs
python3 scripts/frs_prompt_builder.py retouch \
  --change "Place the slender rustic wooden pencil neatly beside the sketchbook and keep both ears clean" \
  --preserve "Boy's exact face, uneven natural skin texture, navy hoodie, window rain light" \
  --do-not-change "Camera framing, desk layout, gnarled oak sketch"
```

## 5. Références Officielles & Communautaires (Déc. 2026)
- [Google Cloud Docs — Video generation prompt guide (Dec 2026)](https://docs.cloud.google.com/gemini/platform/models/video/video-gen-prompt-guide)
- [Google Cloud Blog — Ultimate prompting guide for Veo 3.1](https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1)
- [Google DeepMind — How to create effective prompts with Veo 3](https://deepmind.google/models/veo/prompt-guide/)
- GitHub : `agbelemi/google-flow-scripting-skill`, `ffroliva/gflow-cli`, `GTAI-1/flow-mcp`, `cnemri/awesome-gemini-omni`, `geekjourneyx/awesome-ai-video-prompts`.
