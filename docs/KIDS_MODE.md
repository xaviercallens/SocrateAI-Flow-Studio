# Mon Studio Ciné — Kids Mode (`/enfant` & `/kids`)

`SocrateAI Flow Studio` ships a joyful, simplified **French 4-step studio** designed for young filmmakers (around 10 years old):

1. **Mes Héros** — Describe and draw characters for free (`0` Flow credits with `Nano Banana 3`).
2. **Mes Images** — Build storyboard pictures and fun scenes without spending video credits.
3. **Mon Film** — Animate selected favorite shots behind a **parent-gated per-clip and daily credit cap**.
4. **Regarder** — Assemble and watch the movie locally with captions.

## Built-In Safety Guardrails
- **Zero destructive actions**: `studio/kids.html` cannot call trash/delete/edit-cost endpoints (enforced automatically by `studio/test/unit.test.mjs`).
- **Parent-gated spending**: Free unlimited images by default; paid video calls stay capped by `max_credits`.
- **Same local login**: Runs on your existing signed-in `flow-mcp` Chrome session at `http://127.0.0.1:8788/enfant` (or `/kids`).

## Launch
```bash
cd studio && ./flow-studio.sh
# Then open http://127.0.0.1:8788/enfant
```
