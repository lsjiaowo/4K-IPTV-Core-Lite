import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from rtp.b import Channel, parse_m3u, parse_txt, to_m3u, to_txt, sort_channels, sort_priority_channels, merge_playlists, write_playlist, read_playlist, txt_to_m3u_format
from build_china_iptv import build_china_iptv_playlist
from runner import main

URL = 'https://example.invalid/demo'

class PlaylistTests(unittest.TestCase):
    def test_roundtrip(self):
        channels = [Channel('测试', URL, '示例')]
        self.assertEqual(parse_m3u(to_m3u(channels)), channels)
        self.assertEqual(parse_txt(to_txt(channels)), channels)
        self.assertEqual(parse_m3u(txt_to_m3u_format('测试,' + URL, '示例')), channels)

    def test_sort_stable(self):
        names = ['普通A', '4K SD', '4K SDR', '普通B', '高清', '4K HDR']
        self.assertEqual([c.name for c in sort_channels([Channel(n, URL) for n in names])], ['4K SDR', '4K HDR', '高清', '普通A', '4K SD', '普通B'])
        self.assertEqual([s.split(',')[0] for s in sort_priority_channels([n+','+URL for n in names])], ['4K SDR', '4K HDR', '高清', '普通A', '4K SD', '普通B'])

    def test_invalid_input(self):
        for value in ['', '#EXTM3U\n#EXTINF:-1,x\n', '#EXTM3U\n'+URL]:
            with self.assertRaises(ValueError): parse_m3u(value)
        with self.assertRaises(ValueError): parse_txt('invalid')

    def test_metadata_comma(self):
        self.assertEqual(parse_m3u('#EXTM3U\n#EXTINF:-1 group-title="a,b",c,d\n'+URL)[0], Channel('c,d', URL, 'a,b'))

    def test_merge(self):
        with tempfile.TemporaryDirectory() as temp:
            p = Path(temp)/'a.m3u'; q = Path(temp)/'b.m3u'
            ch = [Channel('示例', URL)]
            write_playlist(p, ch); write_playlist(q, ch)
            self.assertEqual(len(merge_playlists([p,q], deduplicate=True)), 1)
            self.assertEqual([x.group for x in merge_playlists([p,q], True)], ['a','b'])
            out, files, count = build_china_iptv_playlist(Path(temp))
            self.assertEqual((files,count), (2,2))
            self.assertEqual(len(read_playlist(out)), 2)
            self.assertEqual(build_china_iptv_playlist(Path(temp))[1:], (2,2))

    def test_cli_offline(self):
        with tempfile.TemporaryDirectory() as temp, patch('socket.socket', side_effect=AssertionError('network prohibited')):
            p = Path(temp)/'a.txt'; q = Path(temp)/'b.m3u'
            p.write_text('示例,'+URL, encoding='utf-8')
            self.assertEqual(main(['convert',str(p),'-o',str(q)]), 0)
            self.assertEqual(read_playlist(q), [Channel('示例',URL)])

    def test_no_empty_output(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError): write_playlist(Path(temp)/'a.m3u', [])

if __name__ == '__main__':
    unittest.main()
