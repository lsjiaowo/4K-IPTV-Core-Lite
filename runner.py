"""Command line entry point for offline playlist operations."""
import argparse
from pathlib import Path
from rtp.b import merge_playlists, read_playlist, sort_channels, write_playlist


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('convert', 'sort', 'merge'):
        command = sub.add_parser(name)
        command.add_argument('inputs', type=Path, nargs='+' if name == 'merge' else 1)
        command.add_argument('-o', '--output', type=Path, required=True)
        if name == 'merge':
            command.add_argument('--group-by-file', action='store_true')
            command.add_argument('--deduplicate', action='store_true')
    args = parser.parse_args(argv)
    try:
        if any(p.resolve() == args.output.resolve() for p in args.inputs):
            raise ValueError('Output must differ from all input files')
        if args.command == 'merge':
            channels = merge_playlists(args.inputs, args.group_by_file, args.deduplicate)
        else:
            channels = read_playlist(args.inputs[0])
            if args.command == 'sort':
                channels = sort_channels(channels)
        write_playlist(args.output, channels)
    except (OSError, ValueError) as exc:
        parser.exit(2, f'Error: {exc}\n')
    print(f'{len(channels)} channels written to {args.output}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
