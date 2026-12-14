"""Run a command and keep a bounded, token-redacted log of it (no shell)."""
import argparse
import hashlib
import json
import re
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'cad/generated/current-model/logs'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('label')
    p.add_argument('command', nargs=argparse.REMAINDER)
    a = p.parse_args()
    if not re.fullmatch(r'[a-zA-Z0-9_-]+', a.label) or not a.command:
        p.error('safe label and command required')
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    log = EVIDENCE / (a.label + '.log')
    if log.exists():
        raise FileExistsError('Use a new evidence label: ' + a.label)
    start = time.time()
    result = subprocess.run(a.command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    text = result.stdout.decode(errors='replace')
    text = re.sub(r'https?://(?:localhost|127\.0\.0\.1)[^\s]*', '[local URL redacted]', text)
    text = re.sub(r'(?i)(token[\s\"=:]+)[a-zA-Z0-9_-]{16,}', r'\1[redacted]', text)
    text = text[-24000:]
    log.write_text(text)
    receipt = dict(command=a.command, cwd=str(ROOT), exit=result.returncode,
                   seconds=round(time.time()-start, 3), log=log.name,
                   log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),
                   output_truncated=len(result.stdout) > 24000)
    (EVIDENCE / (a.label + '.command.json')).write_text(json.dumps(receipt, indent=2)+'\n')
    print(text, end='')
    raise SystemExit(result.returncode)


if __name__ == '__main__':
    main()
