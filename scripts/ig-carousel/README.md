# Sky High Soles Instagram carousels (made in chat)

Tav posts Sky High Soles' Instagram by hand. Since 20 Dec 2026 he has carousels made in a
Claude chat rather than the dashboard ("quicker for me to make them here for now"): he sends
photos (and usually a topic), Claude sends back the slides as PNGs plus the caption.

## Handle

Her Instagram is **@sky_high_soles1**. The old @skyhighsoles account was banned (Tav, 26 Dec 2026),
and the first carousels went out with the old handle on them. Every spec and the script's default
use the new one; check it before rendering. Instagram shows usernames in lower case.

## Making one

Make **one carousel per request**. Tav posts them over several days and asks for the next one
when he's ready ("I didn't need them all right now", 20 Dec 2026, after getting four at once).

1. His uploads land in `/root/.claude/uploads/<session>/`. Copy the photos into a folder in the
   scratchpad. **Never commit his photos.** JPEG or PNG only.
2. Look at every photo first. Leave out any with a face, and never use one with the
   **OnlyFans watermark** on Instagram (crop it out or skip the photo).
3. Copy `two-pairs.json` to a new spec, write the copy and pick a crop per photo:
   `crop: [x0, y0, cw]` is the top-left corner and the width of the cut, as fractions of the
   photo. The photo box is 1080x1000, so the cut is `cw` wide and `cw * 1000/1080` tall
   (in photo widths). The script stops if a cut runs off the photo.
4. `python3 -I scripts/ig-carousel/build.py SPEC.json PHOTO_DIR OUT_DIR` (about 3 s; fetches
   the fonts from Google Fonts, renders with the sandbox's headless Chromium).
5. Check `OUT_DIR/strip.png`, then each slide (feet not hidden by text, no awkward crop,
   headline not leaving one word on its own line). Fix and re-run.
6. Send the PNGs with SendUserFile (`display: render`) and the caption in a copy box.
7. Commit the spec (copy and caption only) so there's a record of what's been made.

## Layout (agreed with Tav, 20 Dec 2026)

- 1080x1350, **5 slides**. Near-black `#0E0C0A`, gold `#C9A84C`, ivory text. Headlines in
  Cormorant Garamond italic 600, everything else Montserrat.
- Slide 1 (cover): series badge top left, gold label, big italic headline, one plain line.
- Slides 2-4: photo on top (1000px, fading into black), gold label and one italic sentence
  below. Text never sits over the feet.
- Slide 5 (end card): one line, a gold rule and **one instruction**, usually FOLLOW @SKY_HIGH_SOLES1.
  Tav: "It needs one clear instruction not 3 or 4." No follow/share/save list. Since Tav said
  "share worthy and send worthy is key" (21 Dec 2026), a facts post can end on one send line
  instead ("SEND THIS TO SOMEONE\nON THEIR FEET ALL DAY"; `\n` breaks the line), and then the
  small handle stays on the card.
- `NN / 05` and a gold progress line on every slide; the small @sky_high_soles1 is left off
  the end card because it already says it.

## Tav's rules (these win over Muse's file)

- Crops can be fuller than knee-down: thighs and the skirt are fine ("knee down is a bit
  too PG when it's not naked"). Never naked.
- Topics must read as educational/informative, not fetish. "Spoil me", wishlist, OnlyFans
  and findom wording are for X only, never Instagram. Keep OnlyFans out of the IG bio.
- The binary question (e.g. "Heels or flats for the aisle?") goes in the caption.
- Caption: honest and plain, max 5 hashtags inside it, editorial/crew/fashion tags only (no
  body-part tags). It's her account, so no "— Tav" sign-off.

## Muse's guardrails (from Muse's PDF of 15 concepts, 20 Dec 2026)

- **One true, checkable fact per post**, hedged: "many airlines", "about", "credited to",
  "researchers measured".
- **Never** in slides, caption or hashtags: fetish, worship, sexy, feet pics, DM, hot,
  naughty, tease, strip, "for you", "you know you want", prices, toe/sole hashtags.
- **House words**: veil, sheen, seam, ritual, after hours, unhurried, the last layer, quiet
  detail, remembered, finish, ease, release, warmth returned. Verbs of care (ease, roll,
  elevate, polish, rest), not verbs aimed at the viewer. Third person or crew "we".
- Questions are always binary and about objects or rituals (matte or sheen?), never about her.
- **Series badges** (top left of the cover), only these: FOOT FACTS, TOE FACTS, NYLON NOTES,
  CREW RITUALS, HEEL HISTORY, SOLE SCIENCE, AFTER HOURS (the riskiest: at most 1 in 4 posts,
  never two in a row).
- **Risk rhythm**: mostly Low; never three Mediums in a row. The cover is the most editorial
  photo in the set (non-followers see it); the boldest photo goes on slide 4. Check Account
  Status 24h after a Medium post. If a post is flagged, don't delete it in a panic; make the
  next three Low (HEEL HISTORY / FOOT FACTS).

### Verified facts to use

- Nylon stockings: shown at the 1939 New York World's Fair, on sale nationwide 15 May 1940
  ("N-Day"). Early nylons were fully fashioned (knitted flat, seamed up the back) because they
  didn't stretch; seamless came later (late 1950s on). In wartime shortages women painted
  their legs and drew the seam with eyebrow pencil.
- Denier: grams per 9,000 m of yarn. Roughly 15 sheer, 30-40 semi-opaque, 50+ opaque; a
  guide, not a guarantee.
- Heels: worn in Persia/Western Asia for horse riding (keeping the foot in the stirrup)
  long before Europe; European aristocrats took them up around 1600 as status; Louis XIV's
  red heels marked royal favour; men largely stopped wearing them in the 18th century.
- Stiletto: depends on a thin steel shaft in the heel (1950s). Credited to Roger Vivier at
  Dior (1954), also André Perugia and Salvatore Ferragamo. Say "credited to".
- Foot: 26 bones each, so 52 of an adult's 206 (about a quarter). No muscles inside the toes:
  muscles in the foot and lower leg move them on tendons (lift your toes and the cords show on
  top of the foot). The ankle bumps are the ends of the leg bones (inner: tibia, outer: fibula);
  the real ankle bone, the talus, sits between them.
- Foot: 26 bones, 33 joints, three arches. At push-off the big toe bends, the plantar
  fascia tightens like a windlass and the arch rises into a lever.
- Sole: the inner arch is the thinnest, softest, most sensitive part; the heel the least.
- Heels shift pressure toward the ball and toes (no single % figure). Researchers measured
  shorter strides and faster cadence in heels.
- Flying: sitting still lets fluid pool in the lower legs; cabins are pressurised to about
  6,000-8,000 ft with dry air. Moving, ankle pumps and feet up after landing help (general
  education, not medical advice).
- Revlon (founded 1932) sold opaque cream nail enamel; earlier polish was a transparent tint.
- Toenails grow about 1-1.6 mm a month; a big toenail takes about 12-18 months to replace.
- Uniform rules vary by airline: say "many crew" / "some airlines" (e.g. a higher ground
  court shoe and a lower cabin shoe; skin-tone sheer tights; a spare pair for snags).

**Don't print**: "nylon = NY + London"; heels were invented for women; one man invented the
stiletto; an exact % of weight on the ball; a high arch is healthier; reflexology detoxes or
fixes circulation; compression tights = medical stockings; crew all wear stilettos on board.

### Muse's 15 concepts (badge, risk)

1. Bare, or veiled? (NYLON NOTES, Low)
2. The seam had to be straight (NYLON NOTES, Low)
3. Fifteen denier, after dark (NYLON NOTES, Low-Medium)
4. Red, seen through a veil (TOE FACTS, Medium)
5. The shoe that stays by a thread (AFTER HOURS, Medium)
6. A shorter stride, on purpose (HEEL HISTORY, Low)
7. The arch is a lever (FOOT FACTS, Low)
8. You hear her before you see her (CREW RITUALS, Low-Medium)
9. The last layer of the uniform (CREW RITUALS, Medium-High): hold for now
10. Soles up, shift over (CREW RITUALS, Medium)
11. Ten small freedoms (TOE FACTS, Low-Medium)
12. One small buckle (AFTER HOURS, Medium)
13. Warmth, returned slowly (SOLE SCIENCE, Medium)
14. Silk remembers the shape (AFTER HOURS, Medium)
15. The detail that is remembered (FOOT FACTS, Medium-High): hold for now

## Made so far

| Spec | Badge | Made | Notes |
|---|---|---|---|
| `two-pairs.json` | CREW RITUALS | 20 Dec 2026 | Test set from Tav's 4 photos; not one of Muse's 15 |
| `nylon-spotlight.json` | NYLON NOTES | 20 Dec 2026 | Spotlight effect (Gilovich et al. 2000). Suggested post 1 |
| `crew-shoes-off.json` | CREW RITUALS | 20 Dec 2026 | Role transitions (Ashforth et al. 2000), doorway effect (Radvansky). Post 2 |
| `crew-peak-end.json` | CREW RITUALS | 20 Dec 2026 | Peak-end rule, cold-water study (Kahneman et al. 1993). Post 3 |
| `toe-fresh-start.json` | TOE FACTS | 20 Dec 2026 | Fresh start effect (Dai, Milkman & Riis 2014). Post 4 (Medium: bare toes) |
| `foot-facts-strings.json` | FOOT FACTS | 21 Dec 2026 | From 2 photos (tan tights, carpet), each slide a crop of the part it's about. No muscles in the toes, windlass try-it, ankle bumps, 52 bones; ends on a send line. Low |

**Psychology angle (Tav, 20 Dec 2026):** "the best viral ones will be about psychology that really
makes people relate to themselves." Lead with a relatable, well-established finding (name the
study loosely: "Cornell researchers", "in one study"), tie it to the photos, keep the one hedged
fact rule. Avoid shaky pop psychology (power posing, "dopamine dressing", body-language claims).

Photos from that batch not used yet: jump seat and terminal shots (good for a jump-seat set), the
black-tights bar photo (AFTER HOURS), near-duplicates of the stairs/door shots. Left out on
purpose: a pedicure shot with the technician's masked face, a knees-apart stairs shot, a hand
adjusting tights at the toe, and legs up on a door with the red strap across the window (crew may
read it as an armed door). The Wolford packet has a model's face on it, so it's cropped out.
