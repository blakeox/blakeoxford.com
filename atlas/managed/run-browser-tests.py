"""Run Atlas Chromium scripts against a private, local Worker preview."""
import argparse
import concurrent.futures
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
TESTS = tuple(sorted(ROOT.glob('test-*-browser.py'))) + tuple(ROOT / name for name in (
    'countries/test-country.py', 'countries/test_reconciled_profiles_browser.py',
    'iberia/test_portugal_browser.py', 'subnational/test-nicaragua-browser.py',
    'subnational/test-uruguay-browser.py', 'test-country-views.py', 'test-cuba-municipal.py',
    'test-drilldown.py', 'test-home.py', 'test-navigation.py', 'test-recent.py',
    'test-reflow.py', 'test-regional.py', 'test-timeline-filter.py', 'test-upcoming.py',
    'test-wayfinding.py',
))


def run_test(path, base):
    try:
        output = subprocess.run(
            [sys.executable, str(path), base], cwd=ROOT, timeout=120,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        return path, output.returncode, output.stdout.decode(errors='replace')
    except subprocess.TimeoutExpired:
        return path, 1, 'Browser check exceeded 120 seconds.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8799)
    parser.add_argument('--jobs', type=int, choices=range(1, 9), default=2)
    parser.add_argument('tests', nargs='*', help='Optional repository-relative test basenames.')
    args = parser.parse_args()
    selected = [test for test in TESTS if not args.tests or test.name in args.tests]
    if args.tests and {test.name for test in selected} != set(args.tests):
        parser.error('Unknown browser test name.')
    base = f'http://127.0.0.1:{args.port}'
    with tempfile.TemporaryDirectory(prefix='atlas-browser-') as temp, tempfile.TemporaryFile() as log:
        worker = subprocess.Popen(
            ['npm', 'run', 'dev', '--', '--host', '127.0.0.1', '--port', str(args.port), '--strictPort'],
            cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
            env={**os.environ, 'XDG_CONFIG_HOME': temp},
        )
        try:
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline and worker.poll() is None:
                try:
                    with urlopen(base, timeout=1) as response:
                        if response.status == 200:
                            break
                except (OSError, URLError):
                    time.sleep(.25)
            else:
                log.seek(0)
                print(log.read().decode(errors='replace'), file=sys.stderr)
                raise SystemExit('Local Atlas Worker did not start.')
            failures = []
            with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
                tasks = [pool.submit(run_test, test, base) for test in selected]
                for task in concurrent.futures.as_completed(tasks):
                    path, code, output = task.result()
                    print(f'{"FAIL" if code else "PASS"} {path.relative_to(ROOT)}', flush=True)
                    if code:
                        failures.append(path)
                        print(output, flush=True)
            print(f'{len(selected)-len(failures)}/{len(selected)} Atlas browser checks passed.')
            return int(bool(failures))
        finally:
            try:
                os.killpg(worker.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            worker.wait(timeout=10)


if __name__ == '__main__':
    sys.exit(main())
