# The run report

Write the report at the end of a mission run for the person who ran it. They
review it before they open the pull request, and they may forward it. Write for
a heliophysics curator who has never read these skill files.

## Plain words

- Say what happened, not the pipeline's name for it. Every term below is either
  replaced or explained the first time it appears:

  | Pipeline term | Write instead |
  |---|---|
  | duplicate ruling | "N people looked as if they might already have a SPASE record; the writer decided each case" |
  | low-confidence ruling | "the writer couldn't tell whether X is the same person as the existing record Y" |
  | registrar | "instrument registrar" (it creates records for instruments missing from SPASE) |
  | nothing was missing | "no instrument was missing from SPASE" |
  | report-only record | "an instrument record filed under another naming authority (such as NOAA), listed for its own curators instead of being changed" |
  | mapper | "instrument author mapper" (it gives each instrument record its authors from the Observatory run) |
  | Strong / Medium | "counts by their place in the author list" / "included through the team page, a CMAD or a Contacts listing" |
  | CMAD | "the CMAD (Calibration and Measurement Algorithms Document)" the first time |

- One idea per sentence, under 25 words. Name people, records and papers;
  link each paper by its DOI.
- Commit hashes and branch names go in code format, once each, where the reader
  needs them. They are not the point of any sentence.

## Sections, in this order

1. **Summary.** One sentence: did the run finish, and which branch to open the
   pull request from. Then at most three bullets: anything not pushed, the
   validation result, anything unusual about the clone.

2. **What each step produced.** A table, one row per step, named as
   0. Clone check, 1. Author finder, 2. Affiliation enricher, 3. Writer
   (Observatory), 4. Instrument registrar, 5. Instrument author mapper,
   6. Writer (instruments). A skipped step says why in plain words.

3. **Before you open the pull request.** A task list (`- [ ]`), at most five
   items, most important first. Each item says what to do, why, and how to do
   it, naming the file or page. Typical items:
   - each person the writer couldn't decide about (low confidence): who, which
     existing record, and how to change the ruling in `writer_decisions.json`
   - any source taken from a saved or cached copy: open the live page and
     compare
   - the papers the run is built on, linked, and which databases agreed
   - registrar flags, when the instrument registrar ran
   Then **"Nothing to do for the rest:"** and a bullet for each check that came
   back clean (no instrument missing, no records for other curators, the
   confident rulings), so the reader knows they were looked at.
   If a literature database was skipped for lack of an API key or token (ADS,
   OpenAlex), say so here, whether the paper choice still stands, and point to
   *Before you start* in the README.

4. **Other things to check in the changes.** Smaller items worth a look in the
   diff, as bullets: replaced affiliations, ORCIDs not written, names, roles
   that changed.

5. **Runtime and tokens.** One sentence with the total, then a table: step,
   time, tokens reported, tool calls.

6. **Cost.** One sentence: the usage at API prices (from `/usage`), and what it
   comes to per Contact written. Explain it in a footnote, every time:

   > The dollar figure is what this usage would cost at Anthropic's
   > pay-as-you-go API prices, as Claude Code's `/usage` reports it. On a Pro
   > or Max plan nothing extra is billed: the run uses part of the plan's usage
   > limits instead (give the session and weekly percentages). Input and output
   > are the text sent to Claude and written by it; a cache read is earlier text
   > Claude reused, which costs much less; a cache write is text stored for that
   > reuse.

   Ask the person to type `/usage` and paste it, since Claude can't see these
   figures; until then, leave the section as a one-line note saying so.
