# Kindify — From Noise to Peace

60-second presentation film for the Kindify | لُطف project (1920×1080, 30 fps, 1,800 frames, H.264 + AAC).
Everything lives in `kindfy-demo/`; no file of the application or its checkpoints is changed.

| Export (`output/`) | |
|---|---|
| `Kindify_Demo_Final.mp4` | Main 1080p version, no narration |
| `Kindify_Demo_Preview.mp4` | 960×540 preview |
| `Kindify_Demo_Thumbnail.png` | Character and official logo |

The brief spelled the name "Kindfy". The app, logo folder and reports all use **Kindify**, so the film and file names do too.

## What is real and what is conceptual

- **Real (0:35–0:43):** a screen recording of `app.py` running locally with the retrained MARBERTv2 model. Nothing on the page is mocked; only the mouse pointer is redrawn, because headless Chrome does not draw one.
- **Edited timing:** the recording is retimed. Typing and mouse travel are sped up, and about 33 s of waiting on the first, cold prediction is cut. The next two results took about 0.3–0.5 s.
- **Concept (0:43–0:48):** Kindify classifies one comment at a time and has no feed filter. The disappearing feed is animated and labelled **Filtering concept**. Its scores are real outputs.
- **Story scenes:** the floating cards are dramatization, not predictions. The hateful cards that dissolve in Scene 7 are limited to comments the model does flag.

### Predictions of the scripted examples (threshold 0.845)

| Comment | Score | Kindify | Intended |
|---|---|---|---|
| إنت فاشل | 0.784 | **Non-toxic** | Toxic, missed |
| إنت فااااشل | 0.784 | **Non-toxic** | Toxic, missed |
| إنت غ ب ي | 0.965 | Toxic | Toxic |
| إنت غ.ب.ي | 0.965 | Toxic | Toxic |
| محتواك جميل جدًا | 0.007 | Non-toxic | Safe |
| الفيديو محتاج تحسين شوية | 0.004 | Non-toxic | Constructive |
| أنا مش متفق معاك | 0.005 | Non-toxic | Disagreement |
| عاش يا بطل | 0.005 | Non-toxic | Safe |
| إنت مش غبي | 0.545 | Non-toxic | Reassurance |

إنت فاشل is therefore not used in the demonstration; the direct insult shown is إنت غبي ولا بتستعبط؟ (0.970).
Of the 15 Scene 3 comments, the model flags 10. It misses شكلك يضحك بجد, روح شوفلك حاجة مفيدة, يا فاااااشل, بطل تنزل بقى and امسح الأكونت أحسن.
Results for every comment: `assets/recording/predictions.json`.

## Commands (run inside `kindfy-demo/`, in Git Bash)

```bash
npm install
python scripts/test_predictions.py     # score all comments with the real app code
node scripts/record_app.mjs            # record the app (needs Google Chrome)
python scripts/conform_recording.py    # retime the capture to Scene 6
python scripts/clean_logo.py           # logo copy without stray edge pixels
python scripts/make_audio.py           # stems + master.wav
sh scripts/bundle.sh                   # type-check and bundle; repeat after any src/ or config change
sh scripts/render.sh preview            # or downscale the finished master with ffmpeg
sh scripts/render.sh final
npx remotion still output/bundle Thumbnail output/Kindify_Demo_Thumbnail.png
npx remotion studio src/index.ts       # edit interactively
```

The app runs on port 7861 with its own history database, so your Run History is not touched.

## Editing

`config.json` holds scene ranges, comments, captions, colours, logo, slogan, card timing, breathing rate, recording speed map and audio levels.
`src/`: `Character.tsx` (rig and poses), `Room.tsx`, `Cards.tsx`, `Film.tsx` (scenes, camera). Resolution also depends on the 1920×1080 layout; use `--scale` for other sizes.

**Replace the sigh:** the inhale and sigh are synthetic. Save a real recording as `assets/audio/sigh.wav`, starting with the inhale (51.6 s) and with the exhale about 1.1 s later, then rerun `make_audio.py` and `render.sh final`.

No narrated version is included: no natural voice was available on this computer.

## Credits and licences

| Asset | Source |
|---|---|
| Logo | Project's own `assets/kindify_logo.png`. The copy in `public/logo.png` only has stray cut-out pixels removed |
| Character, room, avatars, usernames | Original, drawn in code for this film; no real people |
| Music, effects, breathing | Original, synthesised by `scripts/make_audio.py`; no samples |
| Cairo font | SIL Open Font License 1.1 (`assets/fonts/Cairo-OFL.txt`) |
| Remotion | Free for individuals and small teams; larger companies need a licence (remotion.dev/license) |
| Emoji ❤️ | Drawn by the system emoji font |

**Note on versions:** the recording was made on 23 Dec 2026, just before the project code was moved into the `kindify/` package. The capture script now uses the new layout, and all 34 scripted comments give the same results in it.
