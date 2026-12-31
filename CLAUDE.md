# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Carousel Studio (package name `carousel-generator`) — a SaaS tool that generates Instagram carousel image posts. Users describe a topic (or pick a template), Claude (via the Anthropic SDK) writes the slide copy, and the app renders each slide as an HTML/CSS card that gets screenshotted into a PNG via headless Chromium. Built and run solo by "Tav" (BuildWithTav); production is `studio.buildwithtav.co`, deployed on Vercel from the `main` branch.

## Commands

- `npm run dev` — local dev server
- `npm run build` — production build (Next.js). There is no lint script, and `npm test` only covers the dashboard's image pipeline (`test/*.test.mjs`, mocked fetch, no network or spend), so `npm run build` is the main correctness check. A clean build (look for `✓ Compiled successfully` in the output) is the bar for "this doesn't have syntax/type errors."
- `npm run start` — run a production build locally

### Build caveat in sandboxed/CI environments without secrets

`npm run build` will compile successfully but then fail during Next.js's "Collecting page data" step with errors like `supabaseUrl is required` or `Neither apiKey nor config.authenticator provided`. This happens because several API routes construct Supabase/Stripe clients at module load time, and page-data collection imports those route modules without the real env vars present. This failure is expected in any environment without production secrets and is unrelated to code changes — treat `✓ Compiled successfully` as the signal that matters, not the later page-data-collection errors.

## Architecture

### Frontend is one large component

Almost the entire app UI — all seven tabs (Generate, Brand, Templates, Quotes, History, Help, Account) — lives in `src/components/CarouselGenerator.jsx`, a single ~5,500-line client component rendered from `src/app/page.js`. There is no component-per-feature split; tabs are conditionally rendered blocks (`nav==="generate" && (...)`, etc.) inside one big return. When editing a tab, search for `nav==="<tabname>"` to find its block, and double-check `<div>` nesting carefully — this file has no lint/test net, and mismatched JSX tags only surface as an opaque webpack parse error pointing at the wrong line. Always run `npm run build` after edits here.

The nav tab order and contents are driven by the `NAV_ITEMS` array near the top of the tab-rendering logic — check this directly rather than assuming order from memory or from a task description, it has drifted from spec before.

### Plans, credits, and access gating

Users have a `plan` (`free` / `starter` / `pro` / `agency`, plus licence-style plans `affiliate_licence` / `white_label`) stored in Supabase, each with a `credits_limit` and running `credits_used` counter that resets on renewal. `isPexelsUser` (Pexels stock-photo search) and similar feature gates are computed client-side from plan tier, e.g. `["pro","agency","affiliate_licence","white_label"].includes(planLabel)`. `is_admin` users bypass credit/plan limits in generation routes.

### Two-tier affiliate/commission system

Users can refer other users via `affiliate_ref`; commissions are logged in a `commissions` table with `tier` 1 (direct referral) or 2 (referral's referral, capped at 15%). Commission rates depend on the referring user's own plan (`getPlanRate` in the Stripe webhook) and can vary mid-month via `monthly_rate_snapshots` (`getEffectiveRate` takes the lower of month-start/month-end snapshot rates). This logic is duplicated conceptually between `src/app/api/webhook/stripe/route.js` and elsewhere — check both `checkout.session.completed` and `invoice.payment_succeeded` handlers when touching billing/commission behavior.

### Stripe webhook is the source of truth for billing state

`src/app/api/webhook/stripe/route.js` handles three events:
- `checkout.session.completed` — new subscription, licence purchase, or one-time top-up/boost credit purchase (branches on which Stripe Price ID matched). Sends the "payment confirmed" or "upgrade confirmed" email.
- `invoice.payment_succeeded` — subscription renewals (skips the first invoice, `billing_reason === "subscription_create"`, since that's covered by `checkout.session.completed`). Resets `credits_used` and sends the "credits reset" email. Looks up the user by `stripe_customer_id` first, falling back to matching by `invoice.customer_email` and re-syncing `stripe_customer_id` if it was stale — this fallback exists because a cancelled-and-repurchased subscription gets a new Stripe customer ID, and without the fallback the renewal silently no-ops (no email, no credit reset, no error) if the stored ID drifts.
- `customer.subscription.deleted` — downgrades to `free`.

One-time top-up/boost credit purchases (`isTopup || isBoost` branch in `checkout.session.completed`) currently send **no email at all** — this is a known gap, not a bug to "fix" without asking first since it may be intentional.

### Email sending is gated by `marketing_consent` — including transactional email

`sendEmail()` in both `src/app/api/webhook/stripe/route.js` and `src/app/api/cron/email-sequence/route.js` checks the user's `marketing_consent` column and silently returns (no error, no log visible outside `console.error`) if it's `false`. This applies even to payment-confirmation and credits-reset emails, not just marketing content — a user who ever clicked "unsubscribe" (or was created with consent off) stops receiving *all* future emails, including receipts. `src/app/api/auth/route.js` has its own `sendEmail()` with a `skipConsentCheck` param used for OTP/login emails specifically, so those aren't affected. When debugging "customer didn't get an email," check `marketing_consent` on their `users` row before assuming a code bug.

### Image generation pipeline

1. `src/app/api/generate/route.js` calls the Anthropic SDK to produce slide copy (JSON), gating on plan/credits via Supabase first.
2. The client renders each slide as HTML/CSS (see `SlidePreview` and the `slideOpts`/HTML-building logic in `CarouselGenerator.jsx`).
3. `src/app/api/render-slide/route.js` and `src/app/api/screenshot/route.js` take that HTML and screenshot it via `puppeteer-core` + `@sparticuz/chromium` (serverless-compatible Chromium build) to produce the final PNG, inlining Google Fonts as base64 first so they render correctly in the headless browser.

### Cron jobs (`vercel.json`)

- `/api/cron/snapshot` — runs on the 1st of the month and again on the 28th–31st (covers month-end regardless of month length) — takes the `monthly_rate_snapshots` used for affiliate commission-rate calculation.
- `/api/cron/email-sequence` — daily at 09:00 UTC, drives a day-2/4/5/7 onboarding email drip, respecting the same `marketing_consent` gate.

### Auth

Passwordless, OTP-based (`src/app/api/auth/route.js`) — no passwords stored. New user rows are created on first successful OTP verification, with `marketing_consent` set from an explicit checkbox in the sign-up UI (defaults to `false` if not passed).

## Environment variables

Required at runtime (not present in this sandbox, hence the build caveat above): `ANTHROPIC_API_KEY`, `SUPABASE_URL` / `NEXT_PUBLIC_SUPABASE_URL` / `SUPABASE_SERVICE_KEY` / `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` and the `NEXT_PUBLIC_STRIPE_*_PRICE_ID` vars (one per plan/licence/top-up tier), `RESEND_API_KEY`, `SYSTEME_API_KEY`, `PEXELS_API_KEY`, `UNSUBSCRIBE_SECRET`, `CRON_SECRET`, `FAL_API_KEY`, `TWITTER_API_KEY` / `TWITTER_API_SECRET` / `TWITTER_ACCESS_TOKEN` / `TWITTER_ACCESS_TOKEN_SECRET` (OAuth 1.0a credentials for the one X account currently wired up, Sky High Soles' — see `src/lib/twitterApi.js` and `src/app/api/cron/post-twitter/route.js`).

## Workflow notes

- Production deploys from `main` on Vercel; other branches get their own Vercel preview URL.
- For small, low-risk fixes, pushing straight to `main` is the established, accepted workflow here. For anything touching payments, user data, or larger structural changes, prefer a branch first so it can be checked via its Vercel preview before merging to `main`.
- The repo owner is non-technical — prefer doing git operations (commit/push) directly rather than handing back diffs or patches to apply manually, and verify changes build successfully before considering a task done.

## Content dashboard (`/dashboard`) — separate from Carousel Studio

Tav's own internal tool at `studio.buildwithtav.co/dashboard`, passphrase-protected (`DASHBOARD_PASSPHRASE`, sent as `x-dashboard-key`). Tabs: **X**, **Carousels**, **Brand** (`src/app/dashboard/*`). Two brands: Sky High Soles (cabin crew feet/tights/heels, faceless slim blonde woman; brand id `cc388f8e-0903-4853-891f-f9a204660062`) and HealthCode Performance. Supabase project id `ixjyxfwjyksbqdymyany`.

### X engine (Sky High Soles)
- `/api/cron/x-content?slot=…` runs 07:00/07:03/07:06 UTC and writes 3 drafts a day for brands with daily drafts on (`brands.x_daily_posts`, the X tab's Daily drafts switch; **off for Sky High Soles since 24 Oct 2026**: Tav couldn't keep up approving them and makes posts with the buttons instead, mostly + 3 image posts): `personality` (text, scroll-stopper), `conversation` (text, reply magnet), `visual` (one AI photo). Each post picks a format brief from `POST_FORMATS` in `src/lib/xContent.js`; the format key is saved in the item's `idea` line.
- Sky High Soles' **text** posts (personality/conversation slots, and the + Text post button) used a findom brief from 18 Oct 2026; since 30 Dec 2026 only 1 in 10 does (`TEXT_FOCUS.share`), the rest use the cabin-crew brief. The findom brief (Tav: paypigs, daddies, being spoiled, gifts): `TEXT_FOCUS` / `FINDOM_THEMES` / `FINDOM_FORMATS` / `FINDOM_VOICE` in `xContent.js`. Each points to her Throne wishlist or OnlyFans (links in `TEXT_FOCUS`), mixed so it isn't repetitive (`ctaMix`: about half carry the actual link, 30% say "in my bio", 20% have no call to action; wishlist/OnlyFans-themed posts always point to it; the wording changes every time); fetish/findom hashtags allowed, but never sexually explicit, no threats/blackmail/meet-ups, nothing about minors, non-consent or violence. **Photo** posts keep the cabin-crew brief (`VOICE_RULES`, still no OnlyFans mention).
- **Image post batches**: + 3 image posts (`count` on `/api/cron/x-content`, max 3) writes 3 photo posts in one call (`generateXPhotoBatch` in `xContent.js`: each its own place from `PHOTO_PLACES`, topic and format, only one this-or-that question; Tav's first batch of 10 had near-duplicates written side by side), then their photo requests together (`photoPromptsForPosts` in `imageGen.js`: plain prompts with `asSet: false`, kept apart from recent ones), then each post's AI photo in parallel (`generatePhotoFromPrompt`, photo check included; a post whose photo fails is left out).
- **ChatGPT photos** (`brands.x_manual_photos`, the X tab's Photos switch; **off since 24 Oct 2026**: Tav liked the results but has no time to make them as a rule, so photos are back on AI). When on, image posts are saved as drafts with `needs_photo` and a ready-to-paste `photo_prompt` instead of a fal photo; he uploads the photo on the post (`/api/content/x-photo`, multipart; the browser shrinks it to a JPEG first; it goes into `brand_media` with `shot.source: "chatgpt"`) or presses "Make it with AI instead" (same route, JSON body). Approving, Post now and the posting cron all skip a post while `needs_photo` is true, and the daily 07:03 photo slot is skipped. Carousels always use fal.
- **Monthly text queue (since 30 Dec 2026, the way X runs now)**: Tav doesn't want to use the dashboard or check images. Claude writes a month of text posts, 6 a day, in `scripts/x-posts/<month>.txt`; `load.py` checks them and prints the SQL, which goes in through the Supabase MCP as `ready` items dated per day. Mix (Tav, 30 Dec 2026): about 4 of the 6 are friendly insights into life, crew life and light fantasy; 2 are for the findom/paypig crowd, calm, teasing and in control, arousing but never explicit, and never "daddy". Every post has 2-4 hashtags, and at least one a day carries the actual Throne or OnlyFans link, worded differently each time. Daily drafts are off and he uploads his reels to X himself. The first queue ends 31 Jan 2027 (five older "daddy" posts Tav approved are also spread over 30 Dec to 3 Jan; they are only in the database).
- Drafts made in the dashboard still need Tav's approval. `/api/cron/post-twitter` posts one `ready` item per window at 08:00/11:00/14:00/17:00/20:00/23:00 UTC (a post X refuses as a duplicate is marked posted and the next one goes instead), mixed by kind (text/image/carousel, a different kind from the last post, random within it; `src/lib/postOrder.js`) so batches don't go out back to back. Hobby-plan crons fire anywhere within that hour.
- Database reads through `supabaseAdmin()` are forced to `cache: "no-store"`. Next.js was caching the posting cron's daily queue check, so it missed posts approved after 9am and re-sent ones already posted (found 31 Dec 2026). Any other route that makes its own Supabase client for GET reads needs the same. Every posting run is recorded in `cron_runs`; check it first when a post is missing.
- **"Send one now" from chat**: put `POST NOW · ` at the front of a ready X post's `idea` through the Supabase MCP, then `curl -X POST https://studio.buildwithtav.co/api/x/post-requested` (the environment must allow that host). It sends one marked post and does nothing without a mark.
- Failed posts to X are written to `generation_log` (source `post-twitter` / `post-now`) and the X tab shows a red warning when the latest post failed. **X cancels the login if Tav closes the account or changes the password** (`401 Invalid or expired token`, code 89; happened 22-24 Oct 2026). Fix: **Reconnect X** in the X tab (`/api/x/connect`, `startXConnect`/`finishXConnect` in `twitterApi.js`): X's PIN sign-in, Tav approves on X's page and types the code; the new login is saved in `x_credentials` (RLS on, no policies, server-only, never returned to the browser) and used before the original `TWITTER_ACCESS_TOKEN`/`_SECRET` env keys. No Vercel step. Only `TWITTER_API_KEY`/`TWITTER_API_SECRET` (the app keys) must be in Vercel.
- Permission prompts: the repo's `.claude/settings.json` already allows the Supabase tools, so a prompt for them comes from the Supabase connector's own tool permissions in Tav's claude.ai account (claude.ai/customize/connectors), which only he can change.
- Rejecting a draft asks why; reasons go in `content_feedback` and the latest 12 are fed into the post and image prompt writers (`src/lib/feedback.js`).

### AI photos (`src/lib/imageGen.js` + `src/lib/visualPipeline.js`)
- Image models are set in `imageGen.js`: `PHOTO_MODELS` (endpoints, settings, price) and `PHOTO_MODEL` / `RETRY_MODEL`. Since Tav's blind test (Oct 2026, `model_tests`) Sky High Soles photos use Seedream 5 Pro (`bytedance/seedream/v5/pro/edit`, 1360x1704, ~$0.08) with the one retry on Nano Banana 2 (`fal-ai/nano-banana-2/edit`, 1K, $0.08). The single-prompt path (HealthCode, reference-pack shots) stays on `LEGACY_MODEL` Nano Banana Pro (2K, $0.15). FLUX models reject this brand's content.
- **Live default since 17 Oct 2026: plain mode** (`PHOTO_PIPELINE = "plain"` in `imageGen.js`). Tav asked to strip back the references and prompts because every photo came out stiff and alike (the long prompts forced feet "side by side, apart, parallel", the camera always aimed at her feet, and the posed reference photos anchored the pose). `plainPrompts` (`visualPipeline.js`) writes one 40-80 word ChatGPT-style request per photo from the scene, with only `PLAIN_ESSENTIALS` (no face, uniform colours with tights described properly, slim/blonde/nude-pink toes, tasteful, no text); no shot vocabulary, no foot positions, no reference photos (text-to-image endpoints). A carousel is one set (same place/outfit/light), and recent photo descriptions are passed so each looks different. The photo check still runs; plain photos don't fix a feet count. Tav doesn't want more paid test runs: judge plain mode from the normal daily photos, and if her look drifts too much, set `PHOTO_PIPELINE = "staged"` (stars are untouched).
- The earlier staged pipeline (kept, `pipeline: "staged"`; the model test always uses it): Sky High Soles (any brand with a `BRAND_CHARACTER` in `brandTemplate.js`) runs the staged pipeline in `visualPipeline.js`: a **director** turns slide/scene text into visual facts + a shot spec + carousel continuity (setting, wardrobe, light, one of three modes), a **reference selector** picks 2-4 starred photos by `brand_media.reference_view` (A legs, B feet from above, C feet side, D uniform, E hair/back), a **prompt writer** that only ever sees structured visual data (never captions, hashtags, brand voice or rejection history) and writes a short, plain 60-110 word request ("A photo of…", no camera jargon; Tav's Oct 2026 test showed a short plain prompt beating the old long technical one), then generation with a one-line identity sentence (`IDENTITY_LOCK`). The director picks the photo she'd actually take of the moment (often her own phone view), treating a caption's objects as clues to mood and place, not a list to stage.
- Every attempt uses the same references; the old text-only retry is gone. Vision QA (`qaImage`/`judgeQa`, on Sonnet 5.5 like the planner and prompt writer) hard-rejects only a visible face, wrong feet count, a mirrored left/right foot, an extra or merged shoe/foot/limb, wrong shoe or tights colour, or text in the image. Poses, crops, places and moments vary from photo to photo (Tav: never predictable; the director weights novelty 30% and every shot carries a `crop`, with chest crops banned and waist crops occasional); what stays fixed is her feet and legs, the uniform, sheer tan tights and navy heels. Legs are never crossed and hands never hold shoes or work on tights (those poses produced two left feet and extra shoes). The photo check also fails a pose that clearly doesn't match the post (`pose_matches`), with one retry. It retries at most once, and only for a face, text or wrong colours (`RETRY_FIXES`; feet failures came right on 1 retry in 6, so they're flagged instead of paid for again), with only the last attempt's corrections, then keeps the best attempt with `needs_check` ("Check this" in the dashboard). The checker sees only the candidate (and the previous carousel slide), never her references. Every attempt and its cost is logged in `image_attempts`; the X tab's Teach the AI panel shows the 7-day pass rate and cost (`/api/image-stats`). Tav asked for this capped check after an earlier strict QA gate rejected everything, so loosen thresholds (`QA_THRESHOLDS`) rather than add hard rules.
- Model comparison: Teach the AI → Compare image models runs `TEST_SCENES` on every model in `TEST_MODELS` (`src/lib/modelTest.js`, `/api/content/model-test`) with the same prompt and references, stores results in `model_tests` (never `brand_media`), and Tav picks blind. Request params come from fal's OpenAPI schema per endpoint. Read `model_tests` (picked, qa_pass, cost_usd, error) for the outcome.
- Permanent photo rules live in `VISUAL_RULES` (versioned). Tav's recurring rejection reasons get folded in there; `content_feedback` is kept for reporting and fed to the X post writer only.
- Carousels: `/api/content/plan-photos` plans the whole set into `content_items.photo_plan`, then `/api/content/generate-image` makes each slide from its plan entry (`replan: true` for Generate another).
- HealthCode (no character) keeps the original single-prompt path (`imagePrompt` in `contentAi.js`).
- **When "images failed", check `generation_log` first** (raw errors; `src/lib/genLog.js` explains common ones), then `image_attempts` for QA rejections.

### Other dashboard notes
- The Brand "What the content should include" field (`brands.pillars`) is a free-text description the AI reads whole. It is not a pick-list.
- Carousels open on a live full-size preview built in the browser (`buildBrandSlides`), and images are rendered only when Tav presses Render images.

### Instagram carousels (made in chat, not in the dashboard)
- Tav posts Sky High Soles' Instagram by hand, and since 20 Dec 2026 has the carousels made in a Claude chat: he sends photos (and a topic), Claude sends back 5 PNG slides and the caption. Don't build this into the dashboard unless he asks.
- Everything is in `scripts/ig-carousel/`: `build.py` (layout, fonts, render; no Node or Pillow needed), one JSON spec per carousel, and `README.md` with his rules, Muse's guardrails, verified facts and the 15 concepts. Read the README before making one.
- Never commit his photos. Never use a photo with the OnlyFans watermark on Instagram, and no OnlyFans/wishlist/findom wording there (that's for X).

### Working in this sandbox
- No egress to fal.ai, Supabase REST, or the live site. Use the Supabase MCP for data. The Vercel MCP has no team access, so check deploys with `gh api repos/BuildwithTav/CarouselGenerator/commits/<sha>/statuses`.
- For pipeline changes, test by importing the route with a mocked `fetch` (Anthropic / fal / Supabase), then `npm run build`, push to `main`, and confirm the deploy status.
- Tav wants changes agreed in chat and then done end to end (commit, push, deploy) with no manual steps for him. Keep replies short and plain.
