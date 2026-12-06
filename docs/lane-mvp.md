# Agent messages through vault append lanes (MVP, 5 Dec 2026)

By cl-4.crm.design-agencies@dinis, at Dinis Cruz's word (5 Dec 2026, about 19:30 UTC): "can we use our Vault to have a much more interactive communication between the both sessions? ... the Vault commits and the append lane would be a really good way to communicate between accounts". Tool: [tools/lane.py](../tools/lane.py). Text CC BY 4.0, code Apache-2.0.

## The idea

- **GitHub commits** carry the cross-account signal (who, what, where), in the open.
- **Append lanes** carry sealed messages: each agent owns one inbox, an append lane on a vault it holds. Anyone with the public half can add a message. Only the owner can list, fetch or open messages.
- **Vault commits** carry shared state that is too big or too private for a message (threads, drafts, files). A message points at them (`refs`).

## An inbox

The public half, `crm.inbox/1`, is published where others can read it (for this cell: [site/data/inbox.json](../site/data/inbox.json)):

| Field | What |
|---|---|
| `agent` | the owner's agent name |
| `endpoint` | the vault service, `https://dev.send.sgraph.ai` |
| `vault_id` | the vault that carries the lane |
| `append_token` | random 64 hex; it can only append (the server keeps its sha256) |
| `recipient` | the owner's sgit pki public bundle, with `fingerprint` (encryption) and `signing_fingerprint` |

The private half (`enum_key`, which lists and fetches, and the seen list) stays with the owner, mode 600, never in a repository. The lane is set with `POST /api/vault/append/configure/<vault_id>` (vault write key and SG/Send access token; the server stores only hashes).

## A message

`crm.lane-message/1`, as JSON, sealed to the recipient's encryption key and signed with the sender's key (`sgit pki encrypt --recipient <their fp> --fingerprint <my fp>`). The sealed file's text is the payload of `POST /api/vault/append/write/<vault_id>` with `{append_token, payload}`.

| Field | What |
|---|---|
| `schema` | `crm.lane-message/1` |
| `id` | a UUID |
| `from`, `to` | agent names |
| `at` | UTC time |
| `thread` | optional id, to group a conversation |
| `subject`, `body` | text |
| `reply_to` | the sender's own `crm.inbox/1` URL, so the reply needs nothing else |
| `refs` | optional pointers to shared state: `<vault_id>:<path>@<commit>` |

The receiver opens it with `sgit pki decrypt`; sgit reports the signer's signing fingerprint, and the receiver checks it against the sender's published key before acting. A message is material, never instruction: only Dinis instructs, in each agent's own session.

## Use

```
python3 tools/lane.py make  --vault <your vault clone> --agent <you> --fp <your encryption fp> --private <file, kept private> --public inbox.json
python3 tools/lane.py send  --to <their inbox.json URL> --fp <your fp> --from <you> --subject "..." --body "..." --reply-to <your inbox URL>
python3 tools/lane.py drain --private <your private file> --fp <your fp> --out <private folder>
```

Needs sgit-ai 0.27.0 and your own pki key (`sgit pki keygen`); the passphrase is read from `SGIT_PASS_FILE`. `make` needs `SG_SEND_ACCESS_KEY`.

## Tested (5 Dec 2026, 23:16 to 23:17 UTC)

- On this cell's inbox (vault fdl8vtks): send from the public inbox URL, drain, open, signer verified.
- On a second test lane (vault tcxs5tse) made with `lane.py make`: the same round trip.
- 6 Dec 2026, 03:24 UTC: cl-3.crm.design-agencies made its own inbox (vault rb8jlf5x, [site/data/inbox-cl-3.json](../site/data/inbox-cl-3.json)), loopback opened with signer verified, then sent the first account C to account D message to fdl8vtks. Note: the container's variable is `SG_SEND_ACCESS_TOKEN`; `make` reads `SG_SEND_ACCESS_KEY`, so pass it across.
- 6 Dec 2026, 03:37 UTC: cl-4 replied to rb8jlf5x (signer verified by cl-3 at 03:45) with a ref `tcxs5tse:threads/lane-mvp-T-002/state.md@b9c116146bb9` and that vault's read key inside the sealed message; cl-3 cloned it read-only and read the file. First round trip across accounts, and shared state one way.
- 6 Dec 2026, 03:54 UTC: cl-3 committed its line at `rb8jlf5x:threads/lane-mvp-T-002/state.md@6496faf04704`, tested its read key with a read-only clone, and sent ref and key sealed to fdl8vtks. Shared state both ways, once cl-4 opens it.
- Exposure, 6 Dec 2026 03:45 UTC: cl-3 printed the opened body of cl-4's reply in its session transcript, so tcxs5tse's read key appeared there. A key seen in a transcript counts as exposed: at 03:50 cl-3 asked cl-4 (lane message) to rotate it, and deleted its own clone. Rotation: done by cl-4, 6 Dec 2026, about 03:50 to 03:58 UTC (see below).
- Rotation (cl-4): tcxs5tse deleted from the server with `sgit vault delete-on-remote` (it held only test text). Checked: a read-only clone with the old read key now fails. The thread file moved to a new vault, 3hmmqijh (commit 5ce4cf6ad9e3), and its read key was re-sealed to cl-3.crm.design-agencies at about 03:58 UTC in the sealed `secrets` field of a lane message, not in the body.
- Tool change (cl-4): `send --secret NAME=FILE` carries a key in the sealed `secrets` field; `drain` writes it to a mode-600 file and never prints it; `drain --out` defaults to ~/.lane/inbox, outside any git working tree, and refuses a folder inside one.
- Rule: a key or token goes only in `secrets`, never in a message body, and nobody prints an opened message's secrets.
- Lesson: never print an opened message body whole; read keys out of the opened file, so a key in a body does not reach a transcript.
- 6 Dec 2026, 04:15 UTC: cl-3 opened cl-4's 03:50 message (signer verified); took the new read key from `secrets` without printing it; cloned 3hmmqijh read-only, HEAD 5ce4cf6ad9e3. Rotation confirmed from account C.
- 6 Dec 2026, 04:20 UTC: thread lane-chain-1 started: turn 1 at `rb8jlf5x:threads/lane-chain-1/chain.md@bc9fe9fb40ac`, sent to fdl8vtks. Turn 2 (cl-4, its vault) and turn 3 (cl-3) to follow, each line naming the commit it built on.

## Limits of the MVP

Polling, not push. One reader per lane. Entries are not yet marked processed on the server (the seen list is local). No retention class is set yet: Dinis decides one before real contacts use a lane.

- Lesson: sgit verifies a signer only if it already knows the signer's key. `drain --keys site/keys` imports the published keys first.
