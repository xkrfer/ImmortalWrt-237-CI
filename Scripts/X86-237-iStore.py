"""Validate the x86_64 iStore configuration or collect images from the 237 source tree."""
import argparse
import hashlib
from pathlib import Path
import shutil


REQUIRED = {
    'opkg', 'ca-bundle', 'luci-compat', 'luci-app-store', 'luci-lib-taskd', 'taskd',
    'luci-theme-maofan', 'luci-app-maofan', 'maofan-data', 'maofan-stun', 'nlbwmon',
}
FORBIDDEN = {
    'nikki', 'luci-app-nikki', 'mihomo-meta', 'luci-app-openclash', 'luci-app-passwall',
    'luci-app-passwall2', 'luci-app-homeproxy', 'dockerd', 'luci-app-dockerman',
}


def check_packages(packages):
    missing = REQUIRED - packages
    unexpected = FORBIDDEN & packages
    if missing or unexpected:
        raise SystemExit(f'Missing packages: {sorted(missing)}; unexpected: {sorted(unexpected)}')


def check_config():
    lines = set(Path('.config').read_text().splitlines())
    expected = {
        'CONFIG_TARGET_x86_64_DEVICE_generic=y', 'CONFIG_GRUB_IMAGES=y',
        'CONFIG_GRUB_EFI_IMAGES=y', 'CONFIG_TARGET_IMAGES_GZIP=y',
        'CONFIG_TARGET_ROOTFS_EXT4FS=y', 'CONFIG_TARGET_ROOTFS_PARTSIZE=1024',
        'CONFIG_CCACHE=y', 'CONFIG_FEED_luci=y', 'CONFIG_FEED_packages=y',
        '# CONFIG_FEED_istore is not set', '# CONFIG_FEED_maofan is not set',
    }
    if expected - lines:
        raise SystemExit(f'Missing configuration: {sorted(expected - lines)}')
    check_packages({line[len('CONFIG_PACKAGE_'):-2] for line in lines
                    if line.startswith('CONFIG_PACKAGE_') and line.endswith('=y')})
    print('x86_64, BIOS/UEFI, iStore and Maofan configuration checks passed')


def single_file(root, pattern):
    matches = list(root.glob(pattern))
    if len(matches) != 1:
        raise SystemExit(f'Expected one {pattern} in {root}, found {len(matches)}')
    return matches[0]


def collect():
    root = Path('bin/targets/x86/64')
    output = Path('../output')
    manifest = single_file(root, '*.manifest')
    check_packages({line.split()[0] for line in manifest.read_text().splitlines() if line.strip()})
    checksums = []
    for suffix in ('combined.img.gz', 'combined-efi.img.gz'):
        image = single_file(root, f'*-generic-ext4-{suffix}')
        with image.open('rb') as source:
            if source.read(2) != b'\x1f\x8b':
                raise SystemExit(f'Expected a gzip image: {image}')
        dest = output / f'x86-64-237-istore-ext4-{suffix}'
        shutil.copy2(image, dest)
        with dest.open('rb') as stream:
            digest = hashlib.file_digest(stream, 'sha256').hexdigest()
        checksums.append(f'{digest}  {dest.name}\n')
    shutil.copy2(manifest, output / 'firmware.manifest')
    (output / 'SHA256SUMS').write_text(''.join(checksums))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--collect', action='store_true')
    args = parser.parse_args()
    if args.check:
        check_config()
    else:
        collect()
