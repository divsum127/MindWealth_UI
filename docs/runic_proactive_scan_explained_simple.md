# The Runic "proactive scan", explained from scratch

For someone who knows nothing about coding or finance. Companion to section 4 of `meeting_brief_rohit_20261125.md`. Numbers are from the 24 Nov 2026 run on our test (dev) site; none of this is on the live site yet.

---

## 1. The 30-second version

Markets move all the time. Most days nothing special happens, but once in a while something happens that is **unusually big compared with its own history**: gold drops further and faster than it has in years, or tech shares fall far behind the rest of the stock market.

When that happens, a good analyst asks one question: **"Has this happened before, and what came next?"**

Until now, someone had to think of each question and tell the computer to check it. Rohit wanted the computer to **go looking by itself**, every night, and say: "Here are the most unusual things in the markets right now, and here is what usually followed them in the past."

That is the proactive scan. "Proactive" just means it speaks up without being asked.

---

## 2. A few words you need

| Word | Plain meaning |
|---|---|
| **Asset / series** | Anything with a price you can follow every day: a share (Nvidia), a fund that holds many shares (a "sector fund"), gold, oil, the Bitcoin price, or an economic number like how much extra interest risky companies pay. We call each one a "series". |
| **S&P 500** | A list of the 500 biggest US companies, treated as one number. People use it as "the stock market". |
| **ETF** | A fund you can buy like a share. It holds a basket of things. For example, the technology fund XLK holds many tech companies. |
| **Pair ratio** | One thing divided by another. "Tech divided by the S&P 500" goes **down** when tech does worse than the market, and **up** when it does better. It measures "who is winning". |
| **Percentile** | Where today ranks against history. The 1st percentile means "lower than 99 out of 100 past days". The 99th means "higher than 99 out of 100". |
| **Episode** | One earlier time when the same unusual thing happened. If gold fell this much in 8 earlier periods, we have 8 episodes. |
| **Forward return** | What happened **after** an episode: how much the price changed over the next month (1M), 3 months (3M) or 6 months (6M). |
| **Baseline** | What happens **on an average day**. We compare the "after an episode" result against it. Without it, "gold rose 6%" means nothing, because gold usually rises a little anyway. |
| **Low n** | "n" is the number of examples. Few examples (we use fewer than 8) means the result may be luck. We show those cards with a warning label instead of hiding them. |

---

## 3. What the computer does every night, step by step

### Step 1: collect a big list of things to watch
About 40 funds and indexes (sectors, regions, bonds, gold, oil, the dollar, Bitcoin, the "fear index" VIX, the 10-year interest rate), 5 economic numbers, 7 giant companies (Nvidia, Apple, Microsoft, Amazon, Google, Meta, Tesla), and **every "who is winning" ratio between them**. In total about **656 things**.

### Step 2: a fast first look (the "cheap filter")
For each thing, the computer measures a few simple facts: how much it changed over the last 5, 10, 21 (about one month of trading days), 63 (about three months) and 252 (about one year) days; how far it sits below its one-year high; how bumpy it has been lately.

It then asks: **is today's reading in the most extreme 1% of everything we have ever seen for this same thing, or the most extreme in 5 years or more?** If not, it moves on. This keeps the list short, so the slow, careful work only runs on a handful of candidates.

### Step 3: the careful check (the "history test")
For each candidate, the computer:
1. Finds **earlier dates when it was just as unusual**, at least about three months apart (so one long crash is not counted as ten separate cases).
2. Looks at what happened over the **next 1, 3 and 6 months**.
3. Compares that with the **baseline** (an average day).
4. Gives it a **t-score**, a standard measure of "how unlikely is this to be luck?". A score near 0 means "could easily be luck". The higher the number (up or down), the less likely it is luck.

### Step 4: only publish if the evidence is strong
A finding is published only if its t-score is **2.4 or more** (in either direction). That is a deliberately high bar. It is higher than the usual 2.0 because the computer tests so many things and three time periods each, so by pure chance some will look special.

### Step 5: rank, merge and limit
- Findings that are really the same story (for example gold falling and gold falling against bonds) are **merged into one card**.
- A card scores higher if the event is **rarer**, the evidence is **stronger**, and the past cases **mostly agreed**.
- Scores are cut a little if there are **few examples** (x0.85) or the examples all come from **one era** (x0.75).
- At most **2 new cards a week**, and the same story does not repeat for **28 days**. Others wait in a queue.

### Step 6: show it on the website
The cards appear on a tab called **RUNIC NOTICED**, and in the nightly briefing. Every card carries honest warnings: "few examples", "only one era", "edge at one horizon only", and always "History is context, not a forecast."

---

## 4. A worked example, in plain words

**Card: "Gold fell 22.2% over 63 days, the biggest drop since July 2013."**

- That is the unusual event. The computer found **8 earlier times** gold fell this hard.
- One month after those 8 times, gold was on average **up 6.2%**. On an ordinary day, the one-month change is only **+0.9%**.
- The t-score is **2.93**, above the 2.4 bar, so it passes.
- But over 3 and 6 months there was **no clear pattern**. The card says so.

How to read it: "After sharp gold falls, gold has tended to bounce within a month. It is a hint worth knowing, not a promise."

**Second card: "India versus Technology: India has risen 40.2% above its one-year low relative to tech, the most since 2013."** Only **3** earlier cases, so the card carries a **LOW-N** warning. Treat it as a curiosity.

---

## 5. Why Rohit wanted this

He pasted a line from a well-known research firm: "Technology trailed the S&P 500 by 11.8% over 21 trading days, its worst since 2001." He wanted our system to **find lines like that on its own**, without a person defining each one. We tested it on that exact date: the scan found tech versus the S&P as its **top finding**, at **-14.5%**, the worst since 2001. It matched 5 of the firm's 10 comparison dates to within about two weeks.

---

## 6. What it can and cannot tell you

**It can:** spot unusual moves across hundreds of things at once, and show what followed the past cases, with the evidence strength.

**It cannot:** predict. It is a history lesson, not a forecast.

Honest weak points (we list them ourselves):
1. **Picking the best of three.** The computer looks at three time periods and shows the best. That flatters the result a little. The 2.4 bar reduces this but does not remove it.
2. **Overlapping windows.** Nearby periods share days, so the t-scores are a bit too confident.
3. **No test on unseen data.** Nothing has been checked against data the computer had not already used.
4. **Few examples.** Some cards rest on only 3 cases (shown with a warning).
5. **Not connected to the chatbot yet**, and live on our test site only (not on the public site).

---

## 7. Where things are

| What | Where |
|---|---|
| Brain of the scan | `src/macro_intelligence/engine/proactive_scan.py` |
| Stored results | table `scan_findings` in `runic.db` |
| Feed for the website | `GET /api/v1/macro/findings` |
| Tab on the website | **RUNIC NOTICED** (test site, port 8514) |
| Full technical write-up | section 4 of `docs/meeting_brief_rohit_20261125.md` |
