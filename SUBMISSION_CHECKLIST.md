# Submission checklist — public repo pushed, submission pending

Public GitHub repo is pushed:
https://github.com/rifki500/tailwatch-solana-liquidity-agent
The 2:40 captioned demo video is uploaded unlisted (anyone with the link):
https://youtu.be/Zb1jf5gG8N4
No deployment or Superteam submission has happened yet. Live CoinGecko mode
is implemented and unit-tested, but not yet verified with the owner's key.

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
- [x] Upload the synthetic demo video with anyone-with-link visibility:
      https://youtu.be/Zb1jf5gG8N4 (unlisted, 2:40 in the YouTube player).
- [ ] Decide whether to re-record/add a live segment after key verification
      and replace the video link if a revised video is made.
- [x] Fresh-copy test without `.env`: README server command, UI/API step and
      replay, 20 tests, and byte-identical demo regeneration all pass.
- [x] Secret scan local package: no `.env`, keys, tokens, claim codes, private
      keys or secret arrays found. Repeated immediately before the first push
      (only false positives: empty example key, public Solana program IDs,
      one-character dummy keys in tests); 20 tests re-run and passing.
- [x] Draft Superteam submission text in `SUBMISSION_DRAFT.md`; GitHub and
      unlisted YouTube video URLs are real. There is no deployment yet, so the
      public repository is the main submission link.

## Publish + submit (explicit owner approval each step)
- [x] Public GitHub repo pushed with owner approval:
      https://github.com/rifki500/tailwatch-solana-liquidity-agent
- [ ] Optional live demo deployment (key server-side only, or demo-mode
      deployment with no key at all).
- [x] Upload video anyone-with-link and replace the draft video placeholder:
      https://youtu.be/Zb1jf5gG8N4
- [ ] Submission form: repo, live/demo link, video, description matching
      README claims exactly (synthetic demo labelled, live status accurate).
- [x] CoinGecko attribution visible in UI, README, screenshots and video.
- [ ] Screenshot the confirmation; note winner-announcement date from listing.
