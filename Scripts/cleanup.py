"""Preview or apply weekly firmware retention, independently for each device."""
import argparse
import json
import re
import subprocess


N60 = 'N60-PRO-237-NIKKI'
X86 = 'X86-237-iStore'
IMAGES = {
    N60: {'netcore-n60-pro-237-nikki-squashfs-sysupgrade.bin'},
    X86: {'x86-64-237-istore-ext4-combined.img.gz', 'x86-64-237-istore-ext4-combined-efi.img.gz'},
}
RETIRED = ('N60-PRO-237-DAED', 'N60-PRO-237-DAE-DOONA')


def list_all(endpoint, key=None):
    pages = json.loads(subprocess.check_output([
        'gh', 'api', '--paginate', '--slurp', 'repos/{owner}/{repo}/' + endpoint + '?per_page=100',
    ]))
    return [item for page in pages for item in (page[key] if key else page)]


def old_releases(releases):
    for workflow, images in IMAGES.items():
        names = (workflow, *RETIRED) if workflow == N60 else (workflow,)
        pattern = re.compile(rf"({'|'.join(names)})-[0-9]+-[0-9]+")
        candidates = [r for r in releases if pattern.fullmatch(r['tag_name'])
                      and not r['draft'] and not r['prerelease'] and r['published_at']]
        # Never replace a usable release with a partially uploaded one.
        candidates.sort(key=lambda r: (r['published_at'], r['id']), reverse=True)
        for index, release in enumerate(candidates):
            tag = release['tag_name']
            uploaded = {a['name'] for a in release['assets'] if a['state'] == 'uploaded' and a['size'] > 0}
            if tag.startswith(workflow + '-') and images <= uploaded:
                print('Keep release:', tag)
                yield from (r['tag_name'] for r in candidates[index + 1:])
                break


def old_runs(runs, artifacts):
    # Deleting an Actions run also deletes its artifacts. Only consider completed
    # runs from these two workflows, and never let a TEST run displace firmware.
    for workflow in IMAGES:
        completed = {r['id']: r for r in runs if r['status'] == 'completed'
                     and r['path'] == f'.github/workflows/{workflow}.yml'}
        firmware = []
        temporary = set()
        for artifact in artifacts:
            match = re.fullmatch(rf'{workflow}-(firmware|config|diagnostics)-[0-9]+', artifact['name'])
            if not match:
                continue
            run = completed.get(artifact['workflow_run']['id'])
            if not run:
                continue
            if match[1] != 'firmware':
                temporary.add(run['id'])
            elif run['conclusion'] == 'success' and not artifact['expired'] and artifact['size_in_bytes']:
                firmware.append((artifact['created_at'], artifact['id'], run['id']))
        if not firmware:
            # A missing artifact listing must not wipe out a device's history.
            yield from sorted(temporary)
            continue
        keep = max(firmware)[2]
        print(f'Keep {workflow} firmware run: {keep}')
        yield from (run_id for run_id in completed if run_id != keep)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('kind', choices=['releases', 'runs'])
    parser.add_argument('--apply', action='store_true', help='Delete listed items (default: preview only)')
    args = parser.parse_args()
    if args.kind == 'releases':
        targets = list(old_releases(list_all('releases')))
    else:
        runs = list_all('actions/runs', 'workflow_runs')
        targets = list(old_runs(runs, list_all('actions/artifacts', 'artifacts')))

    for target in targets:
        print('Delete:' if args.apply else 'Would delete:', target, flush=True)
        if not args.apply:
            continue
        if args.kind == 'releases':
            subprocess.run(['gh', 'release', 'delete', target, '--cleanup-tag', '--yes'], check=True)
        else:
            subprocess.run(['gh', 'api', '-X', 'DELETE', f'repos/{{owner}}/{{repo}}/actions/runs/{target}'], check=True)


if __name__ == '__main__':
    main()
