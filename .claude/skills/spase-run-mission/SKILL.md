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
   not say READY, stop and show me what it printed.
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

At the end, give:
- what each step produced, and the branch to open the pull request from
- what to review first: the finder's paper choice and which literature
  sources agreed, any low-confidence duplicate rulings, registrar flags, and
  report-only instruments
- runtime of each step and in total, and the tokens each agent used where
  Claude Code reports them
- a reminder to type /usage for the session's total tokens and cost
