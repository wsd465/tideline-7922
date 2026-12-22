# 潮汐三击　TIDELINE

BB-2730/2730 · 海蚀柱连续三道浪叠加冲高 · V2 · Blender 4.5.3 LTS

[20 秒审片小样](BB-2730/08_preview/SH010_review.mp4)　·　[第三次冲高同帧对照](BB-2730/08_preview/V2/V1-V2_F325-F372.mp4)　·　[有柱与撤柱](BB-2730/08_preview/AB_runup.mp4)　·　[返修核对](BB-2730/08_preview/V2/返修核对.md)

![第三道浪对照，左侧 V1，右侧 V2](BB-2730/08_preview/V2/V1-V2.jpg)

## 下载与恢复

下载并解压 [V2 仓库源码](https://github.com/wsd465/tideline-7922/archive/refs/tags/v2.0.zip)，在解压后的仓库根目录运行下方命令。也可使用 [V2 发布页](https://github.com/wsd465/tideline-7922/releases/tag/v2.0) 的 TIDELINE-V2-Tools.zip 小型工具包。需要 Python 3.11 或更高版本，只使用标准库。Windows 可将 python 替换为 py。

**已有完整 v1.1**　把下方 restored/BB-2730 换成已有工程目录。程序只下载 2.51 GB 的增量文件，保留原工程，另建 V2/BB-2730。请为增量包与新工程预留 25 GB。

~~~text
python restore.py V2 --base restored/BB-2730
~~~

**首次下载**　运行下面这一条即可。程序先获取 [v1.1 底包](https://github.com/wsd465/tideline-7922/releases/tag/v1.1) 的十卷，再获取 V2 的三卷。只提取一套最终 V2 工程，预留 45 GB。仅下载仓库源码无法播放完整仿真。

~~~text
python restore.py V2
~~~

**仅需要三个 V2 ZIP**　运行 python restore.py V2 --zip-only。若所有分片都已下载到同一目录，可在命令后追加 --parts-dir 路径。网络中断后可重新执行相同命令续传。若已开始解压且中断，请保留下载的 ZIP，并给未完成的 BB-2730 文件夹改名后再运行。

| 文件 | 内容 | 分片 |
|---|---|---:|
| V2-01-Project.zip | 主工程、成片、预览、授权附件和核验资料 | 9 |
| V2-02-Whitewater.zip | 水雾、泡沫、碎浪 PC2 与输运统计 | 18 |
| V2-03-Frames.zip | 更新的 F287–480 共 194 张 PNG | 74 |

原始分片须按序合并后才可解压。程序核验每段、每卷和最终文件。手动安装请在完整 v1.1 工程的副本上合并三卷，同名文件使用新版。请勿覆盖原版。具体位置见[缓存定位](BB-2730/08_preview/V2/缓存定位.md)和[分片索引](V2-parts.json)。

## 复核

主工程为 V2/BB-2730/01_project/TIDELINE.blend。成片位于 V2/BB-2730/07_output/TIDELINE_20s_1080p24.mp4。20 秒，1920 × 1080，24 fps，F1–480。两组 FLIP 缓存保持原样，第三次冲高调整了高处液面与远海的衔接、飞沫回落及柱侧泡沫。F100、F214、F334 撤柱后原迎浪面高度分别降低 1.3500、2.0999、4.3500 米。

~~~text
python verify_tide.py V2/BB-2730
blender -b --factory-startup --python-exit-code 1 -P portable_check.py -- V2/BB-2730
~~~

[复开实测](恢复实测.md)　·　[交付与重建说明](BB-2730/交付说明.md)　·　[清单](BB-2730/manifest.json)　·　[授权附件](BB-2730/02_assets/权属与授权附件.md)　·　[需另行确认事项](BB-2730/02_assets/需另行确认事项.md)

本版授权以 V2 附件为准。公开取件用于核验，授权对象为本单委托客户。第三方素材见[清单](BB-2730/02_assets/素材清单.csv)与[许可记录](BB-2730/02_assets/license_evidence.json)。[原版工程与文件记录](https://github.com/wsd465/tideline-7922/tree/e5168bc7f165e489a893e2cda7b10d6087ca5cab)保留供比对。
