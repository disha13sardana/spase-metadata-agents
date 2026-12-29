---
name: spase-run-mission
description: Run the whole SPASE author pipeline for one Observatory, from finder to the final branch, without stopping between steps.
argument-hint: <Observatory ID> [initials]
disable-model-invocation: true
---

SPASE Observatory ID: $0
Curator initials: $1 (if empty, use the initials of `git config user.name`, and say which you used)

Run the whole pipeline for this Observatory without stopping between steps.
Record the time (date) at the start and at the end of each step.

0. Run:
     python3 .claude/skills/spase-record-writer/scripts/resolve_mission.py $0 --fetch
   Use the record name and the clone it prints for every step below. If it does
   not say READY, stop and show me what it printed. Also check whether
   OPENALEX_API_KEY and ADS_API_TOKEN are set (`[ -n "$OPENALEX_API_KEY" ]`,
   never print their values). If either is missing, say so in one line and go
   on: the finder then makes fewer OpenAlex searches a day and skips ADS.
1. Use the spase-author-finder agent on the SPASE Observatory ID. Save its
   output in spase_records/<record name>/.
2. Use the spase-affiliation-enricher agent on
   spase_records/<record name>/author_candidates.json.
   Then commit and push the spase_records/<record name>/ files in this repo.
3. Use the spase-record-writer agent on
   spase_records/<record name>/author_candidates_enriched.json with the clone.
   Then commit and push writer_decisions.json if one was written.
4. Only if step 1 reported missing instruments: use the
   spase-missing-instrument-registrar agent on the same enriched file with the
   clone. Then commit and push its plan.
5. Use the spase-instrument-author-mapper agent on the same enriched file with
   the clone. For each ENRICH instrument, run the enricher on its input;
   for each FULL RUN, run the finder and then the enricher. Then commit and push
   all the new spase_records/<record name>_*/ files.
6. Use the spase-record-writer agent on every ready instrument input, with the
   command step 5 prints. Then commit and push any new writer_decisions.json.
7. Check out the clone's default branch again (the one step 0 printed), so the
   next run starts from a READY clone. The mission's branches stay as they are.

Stop and ask only if: step 0 is not READY, an agent says it needs a human
decision it cannot make itself, a writer run fails for a reason other than a
duplicate-person ruling, or validation reports new errors. Never open a pull
request.

At the end, write the run report exactly as
`.claude/skills/spase-run-mission/report.md` describes: plain words for a
curator, the pipeline's terms explained, a short task list of what to check
before the pull request, runtime and tokens, and the cost with its footnote.
Remind me to type /usage, and fill in the cost section when I paste it.
