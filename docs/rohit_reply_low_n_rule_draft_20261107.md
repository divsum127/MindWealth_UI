Reply to: Rohit WhatsApp 7 Nov 2026 00:42 ("Your 9 Oct pass/fail rules a) to e), with at least 8 distinct episodes -- dude ive moved beyonf 8 distinct ..."), about our 5 Nov macro mail (reply to his 29 Oct "PART 3 response", msg 1a18b71f3740dbaa). Channel: WhatsApp (short version) plus a follow-up mail on the same thread (long version). Attach: none.

---

**WhatsApp (short)**

Got it sir, the 8 is gone everywhere now. On rules a to e 3 episodes passes, and anything with 3 to 7 episodes shows with a low n flag and every episode listed with its dates and SPX returns, same on the Runic combo cards. I re-ran squeeze, liquidity exit and B/D/E with this and nothing flips to a pass, because the 8 was never what failed them, it's rule b and the pre/post 2023 split in c. The low n ones worth a look are B with CFTC below 15 (3 episodes, all up 13 weeks later) and E with FM at or above 85 (5 episodes, 52 week mean +2.8% against 13.0%), details in my mail. All on dev for now.

---

**Mail (long)**

Hi sir,

On your WhatsApp this morning: the 8 episode minimum is now removed. Rule a) is 3 or more episodes. Anything with 3 to 7 episodes passes a) with a low n flag, and its episodes are listed one by one with dates, positioning and SPX returns, like the analog table. This applies to the squeeze and liquidity exit re run, the B/D/E CFTC tests and the Runic combo cards. All of this is on dev; 8512 gets it at the next merge on [DATE].

**What changed on the re run**

Nothing passes a) to e), with or without the 8. The 8 was never what decided it: every level fails b) (no level gets 70% of episodes beating a normal period) and c) (the pre/post May 2023 and 2009 to 2017 / 2018 to 2026 splits). Only one level had failed on the episode count, and it now passes a) with the flag:

- Liquidity exit, RM bottom 10% and FM top 10% (6 episodes, SPX 4 weeks later): 8 May 2018 +3.8%, 31 Jul 2018 +2.9%, 23 Oct 2018 -3.6%, 20 Nov 2018 -6.6%, 17 Mar 2020 +10.0%, 10 May 2022 +2.9%. Down only 2 of 6, so no bearish edge. It still fails b), c) and d).

**Low n cases worth your attention**

- **B with CFTC below the 15th (3 episodes, SPX 13 weeks later):** 22 May 2020 +14.9%, 4 Sep 2020 +7.9%, 30 Sep 2022 +7.1%. All 3 up against a +3.3% normal 13 weeks. Passes a), b) and e), fails only c), because all 3 fall in 2020 to 2022.
- **E with FM at or above the 85th (5 matured episodes, SPX 52 weeks later):** 1 Dec 2017 +5.6%, 3 Aug 2018 +1.5%, 17 Sep 2021 -12.0%, 29 Apr 2022 -0.3%, 14 Mar 2025 +19.1% (3 Apr 2026 not matured yet). Mean +2.8% against 13.0% for all weeks, 4 of 5 below normal. Passes a) and b), fails c) and e).

**My question**

With 3 to 5 episodes, c) can almost never pass, since it needs right signed results in both halves of each split and a 3 episode level has nothing in one half. OK to show c) as "not testable, low n" with the flag for these, instead of a fail?

Thanks,
Divyanshu

---

### Note for Divyanshu (not part of the reply)

- **Where we made the mistake:** your 5 Nov macro mail, line 13 ("with at least 8 distinct episodes ... Anything short of that shows as provisional") and line 19 (quoting our 25 Oct line "Anything short of 8 episodes ... shows as provisional"). The 25 Oct mail (`docs/rohit_reply_15oct_open_items_draft_20261025.md:25`) had it first. His 29 Oct comments had already asked for the 3 episode view. The draft owns the change ("now removed") without a long apology, in line with the reply framing memory.
- **What the 8 actually affected:** only labels. No level or combo changed from fail to pass, because every one also fails b) or c). On the Runic page, combos with 3 to 7 matured episodes now show "low n (flagged)" instead of "below the 8-episode floor". VALIDATED still needs the 9 Oct rules b to e, which no combo has passed.
- **Kept on purpose:** the 6 Aug "5 matured episodes before a hit rate % is shown" floor. His 29 Oct B comment ("if below the 5 episode floor ... we cant say 75% hit rate ... just draw attention to each incident") supports it, so I left it as is. Under 5 the card lists incidents without a %. If he reads "even 3 ill take it" as wanting a % at 3, that floor would change too. Not asked, to keep this short.
- **Before he looks at 8514:** restart `mindwealth-api-dev.service` so the dev API serves `low_n_flag` and the new `validated_minimum_n` 3. The Nuxt card does not render `low_n_flag` yet (Parth).
- **Fill:** `[DATE]` for the next chatbot-prod merge.
- **His typos** ("ant", "beyonf", "feedbacka") are not quoted in the reply.
- **Numbers source:** `docs/ssi_validation/rohit_12oct/Q16_cot_netoi_episodes.csv` (LX episodes), `docs/ssi_validation/rohit_29oct_runic/cftc/results_29oct_cftc.json` `task2_combo_context` (B and E episodes), re-run 2026-11-07.
