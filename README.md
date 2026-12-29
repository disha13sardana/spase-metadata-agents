# SPASE Metadata Agents

[Claude Code](https://docs.claude.com/en/docs/claude-code/overview) agents that fill in missing authorship metadata in [SPASE](https://spase-group.org/) records. They find the people who belong on a record, look up their ORCID, affiliation and ROR, write them into the record as Contacts and Person records, and register any instruments missing from SPASE. Every value cites its source, and the results go on a branch for you to review.

## The agents

| Agent | What it does | Output |
|---|---|---|
| `spase-author-finder` | Finds candidate authors for a record, with evidence for each | `author_candidates.json` |
| `spase-affiliation-enricher` | Adds ORCID, affiliation and ROR for each candidate | `author_candidates_enriched.json` |
| `spase-record-writer` | Writes Contacts and Person records into your SPASE clone | a branch |
| `spase-missing-instrument-registrar` | Creates skeleton records for an Observatory's missing instruments | a branch |
| `spase-instrument-author-mapper` | Builds the writer's input for every instrument of the Observatory, reusing the authors the Observatory run found | one input per instrument |

Each agent's full procedure is in `.claude/skills/<agent>/SKILL.md`. To run them all for one mission with a single command, see [Running a whole mission in one go](#running-a-whole-mission-in-one-go); for a list of missions, see [Running several missions from a CSV file](#running-several-missions-from-a-csv-file).

## Before you start

- Claude Code, run from the root of this repository
- Python 3 and `curl`
- A local clone of your fork of the SPASE repository for the Observatory's naming authority, e.g. [hpde/SMWG](https://github.com/hpde/SMWG) or [hpde/NASA](https://github.com/hpde/NASA), up to date and clean. It can live anywhere in your home folder (up to three levels down); the pipeline finds it. If yours are elsewhere, add `export SPASE_CLONES=<folder that holds them>` to `~/.zshrc`.
- Two free API keys for the literature searches. Both are optional, but without them a run searches less: OpenAlex allows only about 100 searches a day without a key (a mission or two), and ADS isn't searched at all without a token.
    1. **OpenAlex:** sign in at [openalex.org](https://openalex.org) and copy your key from [openalex.org/settings/api](https://openalex.org/settings/api).
    2. **ADS:** sign in at [ui.adsabs.harvard.edu](https://ui.adsabs.harvard.edu) (a free account) and generate a token at [ui.adsabs.harvard.edu/user/settings/token](https://ui.adsabs.harvard.edu/user/settings/token). It allows 5,000 requests a day.
    3. Add both to `~/.zshrc`, then open a new Terminal:

        ```bash
        export OPENALEX_API_KEY=<your OpenAlex key>
        export ADS_API_TOKEN=<your ADS token>
        ```

    Each run checks for them at the start and says if one is missing. The keys are only ever sent to OpenAlex and ADS, and never written into any file.

## Running one mission

```mermaid
flowchart TD
    R["Observatory record<br/>spase://&lt;Authority&gt;/Observatory/&lt;Name&gt;"] --> F["1. spase-author-finder"]
    F -->|author_candidates.json| E["2. spase-affiliation-enricher"]
    E -->|author_candidates_enriched.json| W["3. spase-record-writer"]
    W -->|"branch: author-enrichment-&lt;slug&gt;"| Q{"Missing<br/>instruments?"}
    Q -->|yes| M["4. spase-missing-instrument-registrar<br/>skeleton records"]
    M -->|"branch: instrument-registration-&lt;slug&gt;"| B
    Q -->|no| B["5. spase-instrument-author-mapper<br/>an input for every instrument,<br/>from the Observatory run"]
    B --> W2["6. spase-record-writer<br/>on all the instruments"]
    W2 -->|"branch: author-enrichment-&lt;slug&gt;-instruments"| PR["One pull request from<br/>author-enrichment-&lt;slug&gt;-instruments"]
```

First, let the pipeline work out the names and the clone from the Observatory ID:

```bash
python3 .claude/skills/spase-record-writer/scripts/resolve_mission.py spase://SMWG/Observatory/GOES/16 --fetch
```

It prints the **record name**, the mission's folder under `spase_records/` (the naming authority and the rest of the ID, so `SMWG_GOES_16`, or `NASA_TRACERS_1` for `spase://NASA/Observatory/TRACERS/1`); the **slug** in its branch names (`smwg-goes-16`); the **clone** of that authority's repository; and whether the clone is **READY**.

Then ask Claude Code to run each agent in turn. Review each output before the next step.

```text
1. Use the spase-author-finder agent on spase://<Authority>/Observatory/<Name>
2. Use the spase-affiliation-enricher agent on spase_records/<record name>/author_candidates.json
3. Use the spase-record-writer agent on spase_records/<record name>/author_candidates_enriched.json with my clone at <clone>
4. Use the spase-missing-instrument-registrar agent on spase_records/<record name>/author_candidates_enriched.json with my clone at <clone>
5. Use the spase-instrument-author-mapper agent on spase_records/<record name>/author_candidates_enriched.json with my clone at <clone>
6. Use the spase-record-writer agent on the instrument inputs, with the command step 5 prints
```

- Save the finder's output in `spase_records/<record name>/`, exactly as `resolve_mission.py` prints it. Each instrument gets its own folder beside it, such as `SMWG_GOES_16_ABI`.
- Commit and push the JSON files before step 3; the writer links to them by commit.
- Step 4 is only needed when step 1 reports missing instruments.
- Step 5 tells you if an instrument needs the enricher or the finder run on it before step 6. Instruments filed under another authority (NOAA, say) are listed in its report for that authority's curators, not written.

When it's done, open **one pull request**, from `author-enrichment-<slug>-instruments`. Each branch builds on the one before, so the last one holds everything. If you re-run a step, re-run every step after it.

### Running a whole mission in one go

To run all six steps without checking in between, type one command in Claude Code:

```text
/spase-run-mission spase://SMWG/Observatory/<Name>
```

It works out the record name and the clone from the ID, runs every step above, commits and pushes the JSON files at each stage, and stops only if something needs you. Add your initials after the ID (`... <Name> DS`), or it takes them from your git name. The full prompt it runs is in `.claude/skills/spase-run-mission/SKILL.md`.

- Your review moves to the end. The run's summary lists what to check first: the finder's paper choice, low-confidence duplicate rulings, registrar flags and report-only instruments.
- Claude Code may still ask before running commands such as `git push`. Choose the option that stops it asking again for that command, and the rest of the run goes through.
- Claude can't see the session's token count or cost. Type `/usage` when the run finishes. On a Pro or Max plan, the dollar figure there is the list-price equivalent, not what you're billed.

### Running several missions from a CSV file

List the Observatories in a CSV file with an `observatory_id` column. An `initials` column is optional, and `#` at the start of a row skips it:

```csv
observatory_id,initials
spase://SMWG/Observatory/GOLD,DS
spase://SMWG/Observatory/ACE,
# spase://SMWG/Observatory/IMAP
```

Then type one command in Claude Code:

```text
/spase-run-batch missions.csv DS
```

- It checks every row before anything runs (each ID is an Observatory, listed once, and no two share a folder), then runs the missions one after another, exactly as `/spase-run-mission` does.
- If a mission stops, it records why and goes on to the next. It stops the whole batch only for a problem that would stop every mission after it, such as a refused push.
- Results go to `missions.results.csv`, next to your file: each mission's status, the branch to open its pull request from, and what to review first. Run the same command again to skip the missions already done and retry the stopped ones.
- Each mission still ends in its own pull request.

## Running the scripts directly

```bash
# record name, branches and clone for an Observatory
python3 .claude/skills/spase-record-writer/scripts/resolve_mission.py spase://SMWG/Observatory/<Name> --fetch

# write records from an enriched file
python3 .claude/skills/spase-record-writer/scripts/run_pipeline.py \
    --repo <clone> --input spase_records/<record name>/author_candidates_enriched.json --initials <you>

# see which Instrument records already exist for an Observatory, under any authority
python3 .claude/skills/spase-missing-instrument-registrar/scripts/registry.py \
    lookup --observatory spase://SMWG/Observatory/<Name>

# check records locally
python3 .claude/skills/spase-record-writer/scripts/spase-localcheck.py \
    --repo-root <clone> Observatory/<Name>.xml Person/
```

Add `--dry-run` (registrar, author mapper) or `--no-push` (writer) to try a run without changing anything remote.

### When a person may already have a record

Before writing, the writer agent checks each person against the existing SPASE Person records. When a candidate might be someone who already has a record ("B. K. Dichter" from a paper, and an existing `Bronislaw.K.Dichter`), it doesn't stop to ask you. It weighs the evidence (ORCID, initials, affiliation, email, field and era), decides, and goes ahead. When the evidence is evenly balanced, it treats them as different people, because linking to the wrong record credits the wrong person, while a duplicate record can be merged later.

Each ruling is written to `writer_decisions.json` next to its input, with the reason and a confidence of `high` or `low`:

- `links`: same person as an existing record, so it uses that record
- `creates`: a different person, so it makes a new record

```json
{
  "links": { "B. K. Dichter": "Bronislaw.K.Dichter" },
  "creates": ["David C. Slater"],
  "_rationale": { "David C. Slater": "DIFFERENT PEOPLE (agent decision, 2026-11-11) - ..." },
  "_confidence": { "B. K. Dichter": "high", "David C. Slater": "high" }
}
```

The writer agent lists its rulings in its report, the `low` ones first, so check those before you open the pull request. To change a ruling, edit the file and run the writer agent again. Each person is ruled on once per mission: the author mapper copies the rulings to the mission's instrument inputs. Commit `writer_decisions.json` with the mission's other JSON files.

## Review and undo

The agents never change the official SPASE repository. They put their changes on a branch in your own fork and stop there, so you can review them and decide whether to open a pull request.

To throw a branch away, delete it on GitHub and on your computer:

```bash
git push -d origin <branch>
git branch -D <branch>
```

A mission can have up to three branches; delete all of them to discard the whole mission.

## License

Licensed under the [Apache License 2.0](LICENSE).
