"""Render already prepared assets locally, without polling Telegram or publishing."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--wide', action='store_true')
    parser.add_argument('--proof', action='store_true')
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--browser')
    args = parser.parse_args()
    if not 1 <= args.workers <= (os.cpu_count() or 2):
        parser.error('Choose a worker count between 1 and the logical CPU count.')
    entry = 'src/ReelProof.tsx' if args.proof else 'src/index.ts'
    composition = (('Wide' if args.wide else 'Reel') if args.proof else
                   ('LandscapeComp' if args.wide else 'MainComp'))
    Path('out').mkdir(exist_ok=True)
    target = Path('out') / f'{composition}-master.mp4'
    if target.exists():
        parser.error(f'Move {target} before rendering a new master.')
    cmd = [shutil.which('node') or 'node', 'node_modules/@remotion/cli/remotion-cli.js',
           'render', entry, composition, str(target), '--image-format=png',
           '--crf=15', '--x264-preset=slow', '--audio-bitrate=256k',
           f'--concurrency={args.workers}']
    if args.browser:
        cmd.append('--browser-executable=' + args.browser)
    subprocess.run(cmd, check=True)


if __name__ == '__main__':
    main()
