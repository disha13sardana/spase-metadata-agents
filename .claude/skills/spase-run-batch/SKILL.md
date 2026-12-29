---
name: spase-run-batch
description: Run the whole SPASE author pipeline for every Observatory listed in a CSV file, one mission after another, recording each result so a later run picks up where this one stopped.
argument-hint: <missions.csv> [initials]
disable-model-invocation: true
---

Missions CSV: $0
Curator initials: $1 (if empty, use the initials of `git config user.name`, and
say which you used; an `initials` column in the CSV overrides this for its row)

Run every mission in the CSV, one after another, without stopping between them.
The missions run in order, never at the same time: they share the clone.

1. Check the CSV:
     python3 .claude/skills/spase-run-batch/scripts/batch_plan.py plan $0
   If it reports any ERROR, stop and show me what it printed. Otherwise show me
   its table (missions to run, to retry, to skip as already done) and go on.
   Record the time (date) now; it is the batch's start.

2. Read `.claude/skills/spase-run-mission/SKILL.md` once. For each mission the
   plan marks `run` or `retry`, in the CSV's order:
   a. Run steps 0 to 7 of that file for this mission, with its Observatory ID
      in place of `$0` and its initials in place of `$1`. Record the time at the
      start and end of each step, as it says.
   b. Where that file says to stop and ask, do not ask. Record the mission as
      stopped, with the reason, and go on to the next mission.
   c. Record the result as soon as the mission ends:
        python3 .claude/skills/spase-run-batch/scripts/batch_plan.py record $0 <Observatory ID> done --branch <branch to open the pull request from> --note "<what to review first, in one line>"
      or
        python3 .claude/skills/spase-run-batch/scripts/batch_plan.py record $0 <Observatory ID> stopped --note "<step and reason>"
   d. Keep what you carry forward short: the results file and each mission's
      own files hold the details.

   If step 0 finds a clone NOT READY, record the mission as stopped and skip
   the rest of the batch's missions that use the same clone (record each as
   stopped, "clone not READY"): the same problem would stop every one of them.

   Stop the whole batch, rather than one mission, only when the problem would
   stop every mission after it too: a push is refused (sign-in or permission),
   the network or GitHub cannot be reached, or the clone has local changes that
   no step of this batch made. Record the current mission as stopped first, and
   tell me which missions are left.

3. At the end, give me the following, in the plain words that
   `.claude/skills/spase-run-mission/report.md` asks for (its term table
   applies here too):
   - one line per mission: record name, done or stopped, the branch to open the
     pull request from (or the step and reason it stopped), and its runtime
   - for the missions that finished, what to review first: the finder's paper
     choice and which literature sources agreed, low-confidence duplicate
     rulings, registrar flags, report-only instruments
   - the batch's total runtime, and the tokens each agent used where Claude
     Code reports them
   - where the results file is, and that running the same command again skips
     the missions already done and retries the stopped ones
   - a reminder to type /usage for the session's total tokens and cost
