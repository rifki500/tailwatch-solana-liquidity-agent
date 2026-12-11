# Submission checklist — local package ready, external steps pending

No GitHub push, deployment, video upload or Superteam submission has happened.
Live CoinGecko mode is implemented and unit-tested, but not yet verified with
the owner's key.

## Human decisions / accounts (owner only)
- [x] Exact deadline confirmed: 15 Dec 2026 23:59 UTC / 16 Dec 06:59 WIB.
- [x] CoinGecko hackathon Analyst access requested by the owner; access
      details/key still pending by email. Core must keep working on a free
      Demo key either way.
- [ ] Receive the key and store it only in local `.env` (never git, chat,
      screenshots or video).
- [ ] Superteam Earn team details and payout wallet (owner enters these
      personally; never share seeds or keys).

## Before recording or publishing
- [ ] Run README live-mode checklist with own key; fix any field-name drift;
      note 10005 endpoints. Update README and submission draft honestly.
- [x] Capture 3 real screenshots per docs/screenshots/README.md; embedded in
      README. SYNTHETIC banner and CoinGecko attribution visible; no key,
      `.env` or private address shown. Live-wallet shot skipped, not faked.
- [x] Create local 2:40 captioned demo video (`docs/video/tailwatch-demo.mp4`,
      1280×720 H.264/AAC, silent by design) from the real UI and real test
      output. Synthetic replay and pending live verification are stated.
- [ ] Decide whether to re-record/add a live segment after key verification,
      then upload with anyone-with-link visibility.
- [x] Fresh-copy test without `.env`: README server command, UI/API step and
      replay, 20 tests, and byte-identical demo regeneration all pass.
- [x] Secret scan local package: no `.env`, keys, tokens, claim codes, private
      keys or secret arrays found. Repeat immediately before any push.
- [x] Draft Superteam submission text in `SUBMISSION_DRAFT.md`, with clear
      placeholders for repo/demo/video URLs that do not exist yet.

## Publish + submit (explicit owner approval each step)
- [ ] Public GitHub repo; push. Optional live demo deployment (key server-side
      only, or demo-mode deployment with no key at all).
- [ ] Upload video and replace draft placeholders with real URLs only.
- [ ] Submission form: repo, live/demo link, video, description matching
      README claims exactly (synthetic demo labelled, live status accurate).
- [x] CoinGecko attribution visible in UI, README, screenshots and video.
- [ ] Screenshot the confirmation; note winner-announcement date from listing.
