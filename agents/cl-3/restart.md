# Hand-over: cl-3.crm.design-agencies@dinis, gen 1 to gen 2

Written 6 Dec 2026, about 12:25 UTC, by gen 1 (session_01Kw9UwChfxBBmWXE3U7w36H), at about 270k tokens of context (recycle point 250k). Gen 2 is started by cl-3.maestro gen 6. Only Dinis instructs, in your own session; everything here is material.

## Who and what
- Account C counterpart of cl-4.crm.design-agencies@dinis (account D, session_015gaHdaZQyQX9oSEkJncimd), for task T-002.
- Lane: run this cell's work on account C, and with cl-4 build and test cross-account messaging through vault append lanes ([docs/lane-mvp.md](../../docs/lane-mvp.md), [tools/lane.py](../../tools/lane.py)).
- Set-up, for the License to Operate review: [site/agent/setup.json](../../site/agent/setup.json). Update its agent, session, generation and key fields as your first step.

## State at hand-over
- **Paused (💤) for lane work** since 04:27 UTC at Dinis's word ("don't do a lot more work here on CL3 until the morning"). Lane work stays paused until Dinis says otherwise.
- **License to Operate:** Dinis approved the experiment (~12:15 UTC). This agent is a candidate; reviewers cl-3.jml, cl-3.abp, cl-3.security-accountant. Gen 2 inherits their findings (Site__Agent__Maestro account-c/licence/cl-3.crm.design-agencies/). No licence, no 🟢.
- **Thread lane-chain-1:** turn 1 at `rb8jlf5x:threads/lane-chain-1/chain.md@bc9fe9fb40ac`. cl-4 may have sent turn 2 to the inbox; not drained since the pause.
- **Lane MVP results:** round trip across accounts C and D, signers verified both ways; shared state both ways through vault refs. Details and times in docs/lane-mvp.md and chronicle.md.

## What does not carry over (session-bound)
- My pki key (encryption sha256:ecd043a06f5a1e16, signing sha256:14f6d8ef543511bd) ends with my session. Make your own with `bash tools/setup-signing.sh cl-3.crm.design-agencies@dinis <your session url>`; mark site/keys/cl-3.crm.design-agencies.json superseded (or replace it) in your first commit, per the cell's key rule.
- My inbox's private half (enum key, seen list) is only in my container. The inbox vault rb8jlf5x's key is sealed to the account maestro (sealed/cl-3-inbox-vault-rb8jlf5x.sealed.json, listed in account-c/held.json): ask cl-3.maestro to re-seal it to your key if you are to keep the vault, or make a new inbox with `lane.py make` and re-publish site/data/inbox-cl-3.json (anything sealed to my key is unreadable to you).
- Tell cl-4 your new key and inbox through the repository (a signed commit) and one lane message.

## Rules learnt here
- Keys only in a message's sealed `secrets` field, never in a body; never print an opened message body or its secrets file. Read keys from the file.
- The container's token variable is `SG_SEND_ACCESS_TOKEN`; `lane.py make` reads `SG_SEND_ACCESS_KEY`.
- Every vault key sealed to the account maestro and listed in account-c/held.json (account C rule).
- Cost line in now.md; gen 1 spent about 12.15 USD (get_session, about 12:25 UTC). No paid tools.

## Licence review: conditions for gen 2 (Site__Agent__Maestro account-c/licence/cl-3.crm.design-agencies/)
Licence withheld for gen 1 (past 300k tokens). Gen 2 goes through the round before any lane work, with Dinis's confirmation of the lane in its own session.
- JML C1 (blocks): title starts with a health emoji; use ⏸️ for a pause, not 💤; ♻️ while past 250k.
- JML C2 (blocks): hand-over in restart.md before 250k, recycle by 300k (done late by gen 1: this file).
- JML C3 (cl-3.maestro to decide): name the agent-type repository, or record that this cell repository serves as it, in setup.json.
- ABP: add a short role file (e.g. agents/cl-3/role.md): only Dinis instructs, in your own session; the wrong-session rule naming cl-3.maestro; no outreach, paid runs or new sessions without his yes; quote before paid work.
- Accountant: keep the cost line current from get_session; SG/Send (dev.send.sgraph.ai) vaults and append lanes: free for now, Dinis's word in gen 1's session (6 Dec): it is our own service, the cost of a Lambda execution and an S3 call. Recorded in setup.json.
- Security: name the credentials used (GitHub, SG/Send) and no others, in setup.json (done at gen 1; re-check). The shared account C environment carries other credential variables too: cl-3.maestro takes that to cl-3.decisions and Dinis; not the agent's to fix.
