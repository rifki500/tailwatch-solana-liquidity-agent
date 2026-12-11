# Riset: Superteam Earn — Long Tail: AI Agents with Coingecko Data

Read-only, 11 Des 2026 ~21.01 WIB. Tidak ada form diisi/dikirim, sign-up, submit, connect wallet, push/publikasi, kredensial dipakai/diminta, atau dana disentuh. Angka yang tidak ada di sumber publik yang dibuka ditandai **belum terverifikasi**.

Listing: https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data

## 1. Listing: fakta halaman publik vs konteks browser pengguna

### Terverifikasi dari teks halaman publik (fetch 11 Des 2026 14:01 UTC)

- **Hadiah:** 1st $3.000 USDC + 1 tahun CoinGecko API Lite (senilai $5.988); 2nd $2.000 USDC + Lite; 3rd $1.250 USDC + Lite; 4th–5th hanya 1 tahun Analyst (senilai $1.548), **bukan cash**. USDC dibayar Superteam lewat Earn; plan tidak bisa diuangkan/dipindahtangankan/di-pause; tempat bisa tidak diberikan bila di bawah bar juri; satu proyek satu hadiah.
- **Pengumuman 22 Des** disebut di prize terms: pemenang mengirim email akun CoinGecko dalam 14 hari sejak pengumuman 22 Des; plan diterapkan paling lambat 15 Jan 2027 dan 12 bulannya mulai hari itu.
- **Eligibility:** individu/tim worldwide (tunduk terms Superteam Earn + regional eligibility CoinGecko); proyek dibangun selama hackathon — proyek lama hanya boleh dengan fitur baru terpisah jelas yang dibangun **dari 1 Des** dan dijelaskan di README; satu proyek satu track (tim boleh beberapa track dengan proyek berbeda, menang sekali per track); data CoinGecko API harus **inti** produk; wajib pakai Solana (data onchain Solana, atau user connect wallet Solana / tanda tangan tx / bayar / pakai program Solana); jangan pernah commit API key — key bocor atau hasil fabrikasi = keluar dari penilaian.
- **Submission:** link live app/demo (tanpa UI, agent/bot cukup link repo); repo GitHub publik; video demo maks. 3 menit (YouTube/Loom/X, bisa dilihat siapa pun dengan link); README berisi setup + `.env.example` (tanpa key asli), bagian "How Coingecko API is used", bagian "How Solana is used", 2–4 screenshot/GIF, dan untuk proyek lama apa yang dibangun dari 1 Des; data CoinGecko wajib diatribusikan di mana pun ditampilkan.
- **Tidak dipertimbangkan:** slides/mock-up/concept video tanpa build jalan; menyebut CoinGecko tanpa pemakaian API berarti; template/starter/resep Builder Kit dengan kulit baru; key bocor, hasil fabrikasi, satu proyek di beberapa track.
- **Kriteria juri:** usefulness (masalah nyata, user spesifik), data CoinGecko yang menggerakkan produk, execution end-to-end (juri bisa menjalankan dari README), integrasi Solana bermakna, design + demo 3 menit jelas. Lensa track: bertindak andal sendiri, jawaban grounded di data.
- **Akses Analyst gratis hackathon:** isi form akses **sebelum 12 Des 23:59 UTC** (= 13 Des 2026 06.59 WIB), key Analyst dikirim via email — **500k calls, 500 RPM**, gratis sampai **31 Des 2026**, termasuk endpoint eksklusif seperti onchain megafilter + WebSocket streaming; REST + WebSocket. Webhook **bukan** bagian akses hackathon (harus email support). Key hanya untuk proyek sendiri, dilarang share/jual/publish/resell data, dilarang minta beberapa key / mengakali rate limit, bisa dicabut kapan saja.
- Agent **tidak wajib trading** — riset/monitoring/reporting diterima sama. Ide contoh listing: token due-diligence, "why did it move?", treasury Squads, new-pool scout, price-check plugin. Network ID Solana di CoinGecko onchain: `solana`.

### Hanya dari konteks browser pengguna (tidak muncul di teks publik yang ter-fetch)

- **491 submissions** saat dicek ~21.00 WIB — belum terverifikasi dari fetch publik (angka submissions tidak ada di teks halaman).
- **Deadline submission persis: tidak ada di teks publik yang ter-fetch.** Listing hanya bilang "Submit here before the deadline" tanpa tanggal/jam di body.
- **Ketidakcocokan countdown vs banner:** countdown browser tersisa 4 hari 9 jam 59 menit dari ~11 Des 21.00 WIB → terhitung **Rabu 16 Des 2026 ~06.59 WIB**; banner menyebut submissions close **15 Dec**. Keduanya tidak bisa dikonfirmasi dari fetch publik. **Target aman: selesai + submit 15 Des**, jangan bertaruh pada countdown. Jam persis penutupan 15 Des belum terverifikasi — cek ulang di UI listing sebelum submit.

## 2. CoinGecko API resmi

Sumber: docs https://docs.coingecko.com/ · endpoint overview https://docs.coingecko.com/reference/endpoint-overview · onchain https://docs.coingecko.com/docs/querying-onchain-data · auth Pro https://docs.coingecko.com/reference/authentication.md · auth Demo https://docs.coingecko.com/demo/reference/authentication.md · errors/rate limits https://docs.coingecko.com/docs/errors-and-rate-limits · token info https://docs.coingecko.com/reference/token-info-contract-address · megafilter https://docs.coingecko.com/reference/pools-megafilter

Catatan docs: data onchain DEX (GeckoTerminal) memakai identifier GeckoTerminal, bukan CoinGecko; network Solana = `solana`.

### Auth, base URL, limit

| Tier | Base URL | Header (disarankan) | Query | Limit terdokumentasi |
|---|---|---|---|---|
| Demo (gratis, perlu key) | `https://api.coingecko.com/api/v3/` | `x-cg-demo-api-key` | `x_cg_demo_api_key` | **100 calls/menit** (docs errors). Kuota bulanan Demo tidak disebut di halaman docs yang dibuka — **belum terverifikasi** dari docs (docs mengarah ke pricing). |
| Pro/paid (Basic, Analyst, Lite, Pro, Pro+, Enterprise) | `https://pro-api.coingecko.com/api/v3/` | `x-cg-pro-api-key` | `x_cg_pro_api_key` | Tergantung plan. Untuk hackathon, listing menyebut Analyst **500k calls, 500 RPM** sampai 31 Des 2026. |
| Keyless | `api.coingecko.com` | — | — | Rate limit berbasis IP, dibagi semua user di IP sama; angka persis tidak disebut di halaman errors. |

- Onchain = auth sama, tambah `/onchain` di path.
- Setiap HTTP 200 = 1 kredit kuota bulanan; request gagal (4xx/5xx) tidak makan kredit tapi **tetap dihitung** ke rate limit per menit (docs auth Pro).
- Error penting: `429` rate limit; `10002` key hilang; `10005` **endpoint tidak tersedia di plan**; `10010`/`10011` key Pro/Demo salah root URL; CORS error → proxy lewat backend.
- Docs eksplisit: simpan key di backend + proxy; hindari query string di produksi (bocor di log/history). Ini juga syarat hackathon (key bocor = diskualifikasi).
- `/key` (monitor usage/rate limit/kredit) hanya Basic ke atas — berguna untuk verifikasi key Analyst begitu diterima, tidak ada di Demo.
- MCP resmi juga ada (keyless `https://mcp.api.coingecko.com/mcp`, dengan key `https://mcp.pro-api.coingecko.com/mcp`), tapi untuk MVP yang bisa diuji juri, REST langsung lebih deterministik dan mudah dibuktikan.

### Endpoint paling relevan (agent Solana long-tail, read-only)

Inti onchain/GeckoTerminal (`{network}` = `solana`):

- `GET /onchain/networks/{network}/tokens/{address}` — token data: harga, volume, FDV/mcap, `total_reserve_in_usd` (likuiditas semua pool); `include=top_pools`.
- `GET /onchain/networks/{network}/tokens/{address}/info` — metadata + keamanan: `gt_score` + breakdown, `gt_verified`, holders count + distribusi (Solana: `top_10`, `11_20`, `21_40`, `rest`; data holders **Beta**), `mint_authority`, `freeze_authority`, `is_honeypot` (bisa `unknown`), developer address + % holding, launchpad details, `coingecko_coin_id`. Metadata belum terverifikasi kecuali GT Verified / direview CoinGecko.
- `GET /onchain/networks/{network}/tokens/{token_address}/pools` — top pools token (`reserve_in_usd` per pool).
- `GET /onchain/simple/networks/{network}/token_price/{addresses}` — harga batch banyak mint (kunci untuk valuasi wallet hemat call).
- `GET /onchain/networks/{network}/tokens/multi/{addresses}` — data banyak token sekaligus.
- `GET /onchain/pools/megafilter` — screening pool lintas network (likuiditas, FDV, volume, network, DEX, umur pool; `sort=pool_created_at_desc` untuk pool baru). Listing menyebut ini endpoint **eksklusif** yang dibuka akses Analyst.
- `GET /onchain/networks/{network}/new_pools`, `.../trending_pools`, `/onchain/search/pools` — discovery/search.
- `GET /onchain/networks/{network}/tokens/{token_address}/ohlcv/{timeframe}` + pool OHLCV; `.../tokens/{token_address}/trades`; `.../tokens/{address}/top_holders` — pendalaman bila waktu cukup. Docs changelog: granularitas OHLCV sub-menit hanya paid Analyst ke atas; riwayat pool OHLCV Analyst+ sejak Sep 2021 (tergantung awal tracking), Basic 6 bulan.
- Wallet onchain juga ada (`/onchain/wallets/{address}/balances`, `.../pnl`, transfers/trades per network) — tapi untuk bukti integrasi Solana yang kuat, holdings lebih baik dibaca langsung dari Solana RPC (lihat §3), CoinGecko untuk harga/risiko. Cakupan Solana endpoint wallet ini belum diverifikasi per-endpoint.

CoinGecko core (konteks pasar, token terdaftar):

- `GET /simple/price`, `GET /simple/token_price/{id}` (harga by contract address per asset platform), `GET /coins/markets`, `GET /coins/{id}/contract/{contract_address}` (metadata+market by platform+contract — hanya token yang terdaftar CoinGecko, long-tail murni sering tidak ada), `GET /search`, `GET /search/trending`, `GET /coins/categories`, `GET /global`, `GET /asset_platforms`, `GET /ping`.
- Restriksi plan terdokumentasi di docs: `/coins/top_gainers_losers` dan `/coins/{id}/ohlc/range` **tidak tersedia di Demo**; WebSocket butuh Basic ke atas; webhook di luar akses hackathon.

## 3. Solana JSON-RPC resmi (read-only, tanpa wallet pengguna)

Sumber: metode https://solana.com/developers/docs/rpc/http · getTokenAccountsByOwner https://solana.com/developers/docs/rpc/http/gettokenaccountsbyowner.md · clusters/rate limit https://solana.com/developers/docs/references/clusters.md

- JSON-RPC 2.0 over HTTP POST, `Content-Type: application/json`.
- Endpoint publik resmi mainnet saat ini di docs: **`https://api.mainnet.solana.com`** (devnet `https://api.devnet.solana.com`). Rate limit publik mainnet: 100 request/10 detik/IP total, 40/10 detik/IP per RPC method, 40 koneksi konkuren/IP, 100 MB/30 detik; 429 = lewat limit (hormati `Retry-After`), 403 = IP diblokir. Docs tegas: endpoint publik **bukan untuk produksi**, limit bisa berubah tanpa pemberitahuan → buat `SOLANA_RPC_URL` configurable di `.env`, default publik untuk demo.
- Metode read-only yang dibutuhkan:
  - `getBalance` — saldo lamport satu akun (SOL native).
  - `getTokenAccountsByOwner` — semua token account SPL milik owner; filter wajib salah satu `mint` atau `programId`; pakai `encoding: "jsonParsed"` + `commitment: "finalized"` (default finalized). **Caveat penting: satu call = satu program.** SPL Token `TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA` dan Token-2022 `TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb` perlu **dua call terpisah**, kalau tidak token 2022 hilang diam-diam. `jsonParsed` jatuh ke base64 bila parser tidak ada.
  - `getAccountInfo` — state+metadata satu alamat (`null` bila tidak ada); dengan `jsonParsed` bisa membaca mint account (decimals, supply, mint/freeze authority) untuk cross-check onchain terhadap klaim CoinGecko.
  - `getTokenSupply`, `getTokenAccountBalance`, `getMultipleAccounts`, `getSlot` — pendukung.
- Commitment: `processed` paling baru tapi block bisa di-skip; `finalized` terkuat. Untuk laporan yang bisa diaudit pakai `finalized` dan catat `context.slot` di output.
- Caveat data: token account bisa kosong/dust/spam airdrop (filter amount 0, tandai mint tak dikenal, jangan buang diam-diam); nama/simbol tidak ada di RPC dasar (itu peran CoinGecko); wallet besar = respons besar, perlu cap + paginasi tampilan; alamat input harus divalidasi base58 32-byte sebelum call. Semua ini read-only — tidak perlu connect wallet, tanda tangan, atau dana; user cukup paste alamat publik mana pun.

## 4. Arsitektur endpoint minimum MVP + risiko plan Analyst

### MVP yang disarankan: agent due-diligence + risiko wallet Solana, read-only

Satu alur yang menutup semua kriteria juri tanpa trading: paste alamat wallet publik (atau satu mint) → holdings asli dari Solana RPC → tiap mint dinilai data CoinGecko onchain → memo risiko deterministik di mana **setiap angka bisa ditelusuri ke endpoint + slot/waktu ambil**, plus mode scout pool baru bila Analyst datang.

Endpoint minimum (7 + 1 opsional):

1. Solana `getBalance` + 2× `getTokenAccountsByOwner` (SPL + Token-2022, jsonParsed, finalized) — integrasi Solana nyata.
2. CoinGecko `GET /onchain/simple/networks/solana/token_price/{addresses}` — valuasi batch, 1 call untuk banyak mint.
3. CoinGecko `GET /onchain/networks/solana/tokens/multi/{addresses}` — likuiditas/volume/FDV batch.
4. CoinGecko `GET /onchain/networks/solana/tokens/{address}/info` — hanya untuk top-N mint by value + yang ter-flag (gt_score, mint/freeze authority, honeypot, konsentrasi holder, dev holding); jangan fan-out ke semua dust.
5. CoinGecko `GET /onchain/networks/solana/tokens/{token_address}/pools` — bukti likuiditas pool teratas untuk token yang dibuka detailnya.
6. Solana `getAccountInfo` (jsonParsed) pada mint — cross-check mint/freeze authority + supply langsung onchain; selisih vs CoinGecko ditampilkan, bukan disembunyikan. Ini pembeda "grounded" yang murah.
7. CoinGecko `GET /simple/price` (SOL) + `GET /ping`/`/key` — harga SOL, health/usage.
8. Opsional Analyst: `GET /onchain/pools/megafilter` (scout pool Solana baru dengan aturan user) — **fitur bendera, bukan fondasi** (lihat risiko).

Aturan bangun: backend proxy satu-satunya pemegang key (header, bukan query); mode `demo|pro` dari `.env` mengganti base URL + nama header; cache TTL pendek + batch + cap top-N supaya Demo 100/menit pun cukup; skor/flag = aturan deterministik transparan (likuiditas tipis, authority hidup, top-10 pekat, honeypot unknown, umur pool, volume/likuiditas) — LLM, bila dipakai, hanya menulis narasi dari JSON fakta dan dilarang menambah angka; tiap laporan menyimpan provenance (endpoint, waktu, slot RPC) + atribusi CoinGecko; mint tanpa data CoinGecko ditampilkan sebagai "tidak ada data pasar", bukan dihapus. Demo harus jalan end-to-end dari README dengan key Demo juri sendiri.

### Risiko akses plan Analyst

- **Gerbang waktu keras:** form tutup 12 Des 23:59 UTC / 13 Des 06.59 WIB; key dikirim **via email oleh mereka** — waktu kirim tidak dijanjikan di listing, bisa datang setelah sebagian besar waktu bangun habis. Jangan jadikan Analyst jalur kritis.
- **Berakhir 31 Des 2026** dan bisa dicabut; juri yang menjalankan ulang sesudah itu (atau tanpa key hackathon) harus tetap bisa memakai inti produk dengan Demo. Megafilter/WebSocket/top-gainers harus degrade rapi (pesan "butuh plan paid", bukan crash) saat kena `10005`.
- Key Analyst = key **Pro**: root `pro-api.coingecko.com` + `x-cg-pro-api-key`; salah pasangan = `10010`/`10011`. Verifikasi sekali dengan `/key` begitu diterima (plan, RPM, kredit tersisa) sebelum percaya 500 RPM/500k.
- Syarat akses: satu key, proyek sendiri, tanpa share/resell/akali limit; key bocor di repo/video/screenshot = diskualifikasi listing. `.env.example` kosong, key tidak pernah masuk frontend/log.
- Webhook tidak termasuk; WebSocket termasuk menurut listing tapi menambah kompleksitas — polling tercache cukup untuk demo 3 menit.
- Kompetisi: 491 submissions saat dicek browser (belum terverifikasi publik) untuk 3 tempat USDC — peluang tipis; pembeda realistis adalah grounding yang bisa diaudit (RPC slot + cross-check authority + provenance per angka) dan demo yang benar-benar jalan, bukan jumlah endpoint.

## Sumber

- https://superteam.fun/earn/listing/long-tail-ai-agents-with-coingecko-data
- https://docs.coingecko.com/
- https://docs.coingecko.com/reference/endpoint-overview
- https://docs.coingecko.com/docs/querying-onchain-data
- https://docs.coingecko.com/reference/authentication.md
- https://docs.coingecko.com/demo/reference/authentication.md
- https://docs.coingecko.com/docs/errors-and-rate-limits
- https://docs.coingecko.com/reference/token-info-contract-address
- https://docs.coingecko.com/reference/pools-megafilter
- https://solana.com/developers/docs/rpc/http
- https://solana.com/developers/docs/rpc/http/gettokenaccountsbyowner.md
- https://solana.com/developers/docs/references/clusters.md
