"""Did the last finished runs on GitHub pass? github_runs.py [--wait] [BRANCH]: for this branch (the one that is checked out if none is given) and for master.
--wait: first waits until those of the commit that was pushed last are done (5 to 10 minutes: run it in the background).
Prints one line per workflow; for a failed one also the step that failed and since when it fails. Exit code 1 if one failed. No login needed.
`.githooks/pre-push` calls it at every push (on once per clone: git config core.hooksPath .githooks)."""
import json, re, subprocess, sys, time, urllib.request

git = lambda *a: subprocess.run(['git', *a], capture_output=True, text=True).stdout.strip()


def ask(path):
    repository = re.sub(r'^.*github\.com[:/]|\.git$', '', git('remote', 'get-url', 'origin'))
    request = urllib.request.Request(f'https://api.github.com/repos/{repository}/{path}', headers={'User-Agent': 'python'})
    with urllib.request.urlopen(request, timeout=8) as answer:
        return json.load(answer)


def main():
    names = [a for a in sys.argv[1:] if a != '--wait']
    here, failed = (names or [git('branch', '--show-current')])[0], False
    if '--wait' in sys.argv:
        pushed = git('rev-parse', f'origin/{here}')
        while not (runs := ask(f'actions/runs?head_sha={pushed}')['workflow_runs']) or any(r['status'] != 'completed' for r in runs):
            time.sleep(60)  # without a login GitHub answers 60 times an hour
    for branch in dict.fromkeys([here, 'master']):
        runs = [r for r in ask(f'actions/runs?branch={branch}&per_page=50')['workflow_runs'] if r['conclusion'] in ('success', 'failure', 'timed_out', 'startup_failure')]
        for name in sorted({r['name'] for r in runs}):
            own = [r for r in runs if r['name'] == name]  # the newest first
            if own[0]['conclusion'] == 'success':
                print(f'GitHub, {branch}, {name}: passed ({own[0]["head_sha"][:8]})')
                continue
            failed = True
            bad = next((k for k, r in enumerate(own) if r['conclusion'] == 'success'), len(own))
            steps = {s['name'] for j in ask(f'actions/runs/{own[0]["id"]}/jobs')['jobs'] for s in j['steps'] if s['conclusion'] == 'failure'}
            print(f'GitHub, {branch}, {name}: FAILED in {", ".join(steps) or own[0]["conclusion"]}. {bad} failed in a row, the first with {own[bad - 1]["head_sha"][:8]} ({own[bad - 1]["created_at"][:10]}). Repair that before anything else: {own[0]["html_url"]}')
    return failed


if __name__ == '__main__':
    try:
        sys.exit(main())
    except OSError as error:  # no network, or asked too often: say so, but be in nobody's way
        print('GitHub was not asked how the last runs ended:', error)
