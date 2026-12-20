# Talking-head pipeline (Economía de Bolsillo)

Per-video edit dir: `footageN/edit/` with `grade_filter.txt`, `voice_chain.txt`, `scripts/cards_list.py`
(`HOOK = ("text | *gold*", secs)`, `CARDS = [(word_index, "title *gold*", subtitle_or_None), ...]`).

1. `ELEVENLABS_API_KEY=proxy-injected .venv/bin/python helpers/transcribe.py SRC --edit-dir EDIT` (fallback: `pipeline/whisper_transcribe.py SRC OUT.json`)
2. `pipeline/build_edl.py SRC EDIT --thr -22 --mingap 0.30 --end T [--excise a-b ...]` (pauses from audio envelope)
3. `helpers/render.py EDIT/edl.json -o EDIT/base_check.mp4 --no-loudnorm` (graded segments + base.mp4)
4. `pipeline/make_cards.py EDIT EDIT/transcripts/X.json > EDIT/verify/cards.log` (never pipe into head)
5. `pipeline/rebuild_audio.py EDIT` (sample-exact voice track per segment video length)
6. `pipeline/final_mix.py EDIT` (cards + voice chain + 25 ms latency comp + 2-pass loudnorm -14 LUFS, TP<=-1)
7. `pipeline/check_sync.py EDIT final.mp4 --all` (expect ±0.001 s)
8. Cover: `pipeline/make_cover.py FRAME.png OUTDIR "TAG" "line|W" "line|G" ...` (frame from base.mp4; check 3:4 grid crop)
9. Música (domingos): portada con `BRAND="Saga de Bolsillo"` antes del comando de make_cover.
10. Deliver: 2-pass x264 at ~(29 MB*8/dur − 200 kbps), AAC 192k, +faststart. Never commit videos.
