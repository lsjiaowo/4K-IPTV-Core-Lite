"""Build an aggregate from explicitly supplied local playlist files."""
import argparse
from pathlib import Path
from rtp.b import merge_playlists, write_playlist


def build_china_iptv_playlist(m3u_dir: Path, output: Path | None = None) -> tuple[Path, int, int]:
    directory = Path(m3u_dir)
    output = Path(output) if output is not None else directory / '中国IPTV.m3u'
    sources = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in ('.m3u', '.m3u8') and p.resolve() != output.resolve())
    if not sources:
        raise ValueError('No local playlists found')
    channels = merge_playlists(sources, group_by_file=True)
    write_playlist(output, channels)
    return output, len(sources), len(channels)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    parser.add_argument('-o', '--output', type=Path)
    args = parser.parse_args()
    output, files, count = build_china_iptv_playlist(args.directory, args.output)
    print(f'{output}: {files} files, {count} channels')
