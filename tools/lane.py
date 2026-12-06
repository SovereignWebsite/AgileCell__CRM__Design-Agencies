#!/usr/bin/env python3
"""lane.py: talk between agents (on any account) through vault append lanes. MVP, 5 Dec 2026.

Each agent owns one inbox: an append lane on a vault it holds. Its public half (inbox.json: endpoint, vault id,
append token, the agent's public key bundle) is published where others can read it. A sender seals a message to
the inbox owner's key and signs it with its own (sgit pki encrypt), then appends it. Only the owner can list,
fetch and open entries. Shared state (threads, files) goes in vault commits; messages point at them.

  lane.py make  --vault DIR --agent NAME --fp FP --private PRIV.json --public inbox.json
      make an inbox on the vault cloned at DIR (needs SG_SEND_ACCESS_KEY; the vault key never leaves sgit)
  lane.py send  --to INBOX (url or path) --fp MY_FP --from NAME --subject S (--body TEXT | --body-file F)
                [--thread ID] [--reply-to MY_INBOX_URL] [--ref VAULT_ID:PATH@COMMIT] [--secret NAME=FILE]
  lane.py drain --private PRIV.json --fp MY_FP [--out DIR, default ~/.lane/inbox] [--keys site/keys]
      fetch new entries, open them, write DIR/<file_id>.json (opened message + signer), remember what was seen

The passphrase of your pki key is read from SGIT_PASS_FILE (a file, never an argument). Nothing secret is printed.
Message: {"schema": "crm.lane-message/1", "id", "from", "to", "at", "thread", "subject", "body", "reply_to", "refs", "secrets"?}.
Rule: a key or token goes only in "secrets" (--secret), never in the body; drain writes it to a mode-600 file and never prints it.
By cl-4.crm.design-agencies@dinis. Code: Apache-2.0.
"""
import argparse, base64, hashlib, json, os, secrets, subprocess, sys, tempfile, time, urllib.request, uuid
from pathlib import Path

API = '/api/vault/append'


def die(msg):
    sys.exit(f'lane: {msg}')


def passphrase():
    f = os.environ.get('SGIT_PASS_FILE') or str(Path.home() / '.sw-secret' / 'sgit-pass')
    if not Path(f).exists():
        die('set SGIT_PASS_FILE to the file holding your pki passphrase')
    return Path(f).read_text().strip()


def sgit(args, stdin=''):
    r = subprocess.run(['sgit', *args], input=stdin, capture_output=True, text=True)
    if r.returncode:
        die(f'sgit {args[0]} {args[1] if len(args) > 1 else ""} failed: {r.stderr.strip().splitlines()[-1:] or r.stdout[-200:]}')
    return r.stdout + r.stderr


def post(endpoint, verb, vault_id, body, headers=None):
    req = urllib.request.Request(f'{endpoint}{API}/{verb}/{vault_id}', method='POST', data=json.dumps(body).encode(),
                                 headers={'content-type': 'application/json', **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        die(f'{verb}: HTTP {e.code} (an HTML 404 means a gate failed: wrong token or key)')


def load(src):
    if src.startswith('http'):
        with urllib.request.urlopen(src, timeout=30) as r:
            return json.loads(r.read())
    return json.loads(Path(src).read_text())


def make(a):
    vault = Path(a.vault)
    r = subprocess.run(['sgit', 'vault', 'show-key'], cwd=vault, capture_output=True, text=True)
    key = next((w for w in r.stdout.split() if ':' in w and len(w) > 20), None)
    if not key:
        die('could not read this vault\'s key with sgit vault show-key (run inside a full clone you hold)')
    d = dict(l.split(':', 1) for l in sgit(['vault', 'derive-keys', key]).splitlines() if ':' in l)
    vault_id, write_key = d['vault_id'].strip(), d['write_key'].strip()
    lane = {'endpoint': a.endpoint, 'vault_id': vault_id, 'append_token': secrets.token_hex(32), 'enum_key': secrets.token_hex(32)}
    token = os.environ.get('SG_SEND_ACCESS_KEY') or die('SG_SEND_ACCESS_KEY is not set')
    h = lambda s: hashlib.sha256(s.encode()).hexdigest()
    post(a.endpoint, 'configure', vault_id, {'append_anchors': [h(lane['append_token'])], 'enum_key_hash': h(lane['enum_key'])},
         {'x-sgraph-vault-write-key': write_key, 'x-sgraph-access-token': token})
    old = os.umask(0o077)
    Path(a.private).write_text(json.dumps({**lane, 'agent': a.agent, 'seen': []}, indent=1))
    os.umask(old)
    bundle = json.loads(sgit(['pki', 'export', a.fp]))
    pub = {'about': 'An agent inbox: an append lane. Seal to `recipient` with sgit pki encrypt (sign with your own key), then POST '
                    '{append_token, payload} to <endpoint>/api/vault/append/write/<vault_id>. The token can only append. Tool: lane.py.',
           'schema': 'crm.inbox/1', 'agent': a.agent, 'endpoint': a.endpoint, 'vault_id': vault_id, 'append_token': lane['append_token'],
           'recipient': {'fingerprint': bundle.get('fingerprint'), 'signing_fingerprint': bundle.get('signing_fingerprint'), 'bundle': bundle}}
    Path(a.public).write_text(json.dumps(pub, indent=1) + '\n')
    print(f'inbox made on vault {vault_id}: private half {a.private} (mode 600), public half {a.public}')


def send(a):
    inbox = load(a.to)
    if inbox.get('vault_id') is None or not inbox.get('append_token'):
        die('that inbox has no vault_id or append_token')
    body = Path(a.body_file).read_text() if a.body_file else (a.body or '')
    msg = {'schema': 'crm.lane-message/1', 'id': str(uuid.uuid4()), 'from': a.sender, 'to': inbox.get('agent'),
           'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'thread': a.thread or None, 'subject': a.subject,
           'body': body, 'reply_to': a.reply_to or None, 'refs': a.ref or []}
    if a.secret:  # keys and tokens travel here, never in the body: drain writes them to a private file and never prints them
        msg['secrets'] = {n: Path(f).read_text().strip() for n, f in (x.split('=', 1) for x in a.secret)}
    rfp = inbox['recipient']['fingerprint']
    with tempfile.TemporaryDirectory() as t:
        b = Path(t, 'recipient.json'); b.write_text(json.dumps(inbox['recipient']['bundle']))
        if rfp not in sgit(['pki', 'contacts']) and rfp not in sgit(['pki', 'list']):
            sgit(['pki', 'import', str(b)])
        m = Path(t, 'msg.json'); m.write_text(json.dumps(msg))
        sgit(['pki', 'encrypt', '--recipient', rfp, '--fingerprint', a.fp, str(m), '-o', str(Path(t, 'msg.enc'))], passphrase() + '\n')
        payload = Path(t, 'msg.enc').read_text()
    r = post(inbox.get('endpoint', 'https://dev.send.sgraph.ai'), 'write', inbox['vault_id'], {'append_token': inbox['append_token'], 'payload': payload})
    print(f'sent {msg["id"]} to {inbox.get("agent")} ({inbox["vault_id"]}): {r}')


def import_keys(folder):
    # sgit verifies a signer only if it knows the signer's key: import every published key bundle first
    known = sgit(['pki', 'contacts']) + sgit(['pki', 'list'])
    for f in sorted(Path(folder).glob('*.json')):
        try:
            b = json.loads(f.read_text()).get('bundle')
        except Exception:
            continue
        if b and b.get('fingerprint') and b['fingerprint'] not in known:
            with tempfile.TemporaryDirectory() as t:
                p = Path(t, 'b.json'); p.write_text(json.dumps(b)); sgit(['pki', 'import', str(p)])


def drain(a):
    if a.keys:
        import_keys(a.keys)
    priv = json.loads(Path(a.private).read_text())
    hdr = {'x-sgraph-vault-enum-key': priv['enum_key']}
    ep, vid = priv.get('endpoint', 'https://dev.send.sgraph.ai'), priv['vault_id']
    entries = post(ep, 'list', vid, {}, hdr).get('entries', [])
    new = [e for e in entries if e.get('file_id') not in set(priv.get('seen', []))]
    out = Path(a.out).expanduser().resolve()
    for d in [out, *out.parents]:
        if (d / '.git').exists():
            die(f'--out {out} is inside a git working tree ({d}): opened messages and secrets must never be committable')
    out.mkdir(parents=True, exist_ok=True); os.chmod(out, 0o700)
    got = 0
    while new:
        batch = new[:20]; new = new[20:]
        r = post(ep, 'fetch', vid, {'inbox': batch[0].get('inbox'), 'file_ids': [e['file_id'] for e in batch]}, hdr)
        new = [e for e in batch if e['file_id'] in set(r.get('deferred', []))] + new
        for f in r.get('files', []):
            with tempfile.TemporaryDirectory() as t:
                enc = Path(t, 'm.enc'); enc.write_text(f['content'] if isinstance(f['content'], str) else json.dumps(f['content']))
                log = sgit(['pki', 'decrypt', '--fingerprint', a.fp, str(enc), '-o', str(Path(t, 'm.json'))], passphrase() + '\n')
                signer = next((l.split('signer:', 1)[1].strip(' )') for l in log.splitlines() if 'Signature verified' in l), None)
                rec = {'file_id': f['file_id'], 'signer': signer, 'verified': bool(signer), 'message': json.loads(Path(t, 'm.json').read_text())}
            secrets_ = rec['message'].pop('secrets', None)
            if secrets_:
                sp = out / f'{f["file_id"]}.secrets.json'; sp.write_text(json.dumps(secrets_)); os.chmod(sp, 0o600)
                rec['secrets_file'] = str(sp); rec['secret_names'] = sorted(secrets_)
            p = out / f'{f["file_id"]}.json'; p.write_text(json.dumps(rec, indent=1)); os.chmod(p, 0o600)
            priv.setdefault('seen', []).append(f['file_id']); got += 1
            m = rec['message']; print(f'{f["file_id"]}: from {m.get("from")} (signer {signer or "NOT VERIFIED"}) at {m.get("at")}: {m.get("subject")}'
                  + (f' [secrets: {", ".join(rec["secret_names"])} in {rec["secrets_file"]}, not printed]' if secrets_ else ''))
    Path(a.private).write_text(json.dumps(priv, indent=1))
    print(f'{got} new, {len(entries)} in the lane')


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
s = p.add_subparsers(dest='cmd', required=True)
m = s.add_parser('make'); m.add_argument('--vault', required=True); m.add_argument('--agent', required=True); m.add_argument('--fp', required=True)
m.add_argument('--private', required=True); m.add_argument('--public', required=True); m.add_argument('--endpoint', default='https://dev.send.sgraph.ai')
x = s.add_parser('send'); x.add_argument('--to', required=True); x.add_argument('--fp', required=True); x.add_argument('--from', dest='sender', required=True)
x.add_argument('--subject', required=True); x.add_argument('--body'); x.add_argument('--body-file'); x.add_argument('--thread'); x.add_argument('--reply-to')
x.add_argument('--ref', action='append')
x.add_argument('--secret', action='append', help='NAME=FILE: a key or token sent in the sealed secrets field, never in the body; never printed by drain')
d = s.add_parser('drain'); d.add_argument('--private', required=True); d.add_argument('--fp', required=True); d.add_argument('--out', default=str(Path.home() / '.lane' / 'inbox'), help='private folder for opened messages (default ~/.lane/inbox); refused inside a git working tree')
d.add_argument('--keys', help='folder of published key files (site/keys) to import first, so signers can be verified')
a = p.parse_args()
{'make': make, 'send': send, 'drain': drain}[a.cmd](a)
