# make demo: build both companies' views from the committed trees and serve them at http://localhost:4173,
# with the control company at /control/. Needs Node 22 or later.
.PHONY: demo
demo:
	cd web && npm ci && npm run build && npm run preview

# make recording: voice docs/recording/narration.md and record the README's demo to docs/recording/build/demo.mp4.
# Needs uv, Node 22 or later, and ffmpeg.
.PHONY: recording
recording:
	cd web && npm ci && npm run build
	uv run docs/recording/voice.py
	cd docs/recording && npm ci && node record.mjs
