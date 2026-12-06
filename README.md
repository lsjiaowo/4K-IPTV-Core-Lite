# 4K-IPTV-Core-Lite

轻量级本地 IPTV 播放列表处理工具。支持用户自行提供、具有合法使用权限的 M3U、M3U8 和 TXT 文件。

## 功能

- M3U / TXT 格式转换（保留频道名称、URL、分组；不保留其他扩展元数据）。
- 通用 4K / HD 频道优先排序，稳定保留同一优先级的顺序。
- 合并本地播放列表，支持按文件名分组及完全相同的条目去重。
- 命令行操作，无需安装第三方 Python 依赖。

本项目仅离线处理已有文件，不提供自动抓取、网络探测、播放源发现、在线检测或自动更新功能。示例使用保留域名 `example.invalid`，不可播放。

## 使用方法

需要 Python 3.10 或更高版本。在项目根目录执行：

```bash
python runner.py convert examples/sample.txt -o output/converted.m3u
python runner.py sort examples/sample.m3u -o output/sorted.m3u
python runner.py merge examples/sample.m3u examples/sample.txt --deduplicate -o output/merged.m3u
python build_china_iptv.py examples -o output/中国IPTV.m3u
python -m unittest discover -s tests -v
```

TXT 使用 `频道名称,URL` 格式，`分组名称,#genre#` 表示分组；不支持带逗号的频道名。M3U 仅处理普通频道条目，不适用于 HLS 分片清单或带专用播放器扩展的列表。文件内容中的 URL 仅作为文本保留，不会被访问。请勿将个人播放列表、访问凭证或受限数据提交到公开仓库。
