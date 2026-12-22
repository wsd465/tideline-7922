# 潮汐三击　TIDELINE

BB-2730/2730 · 海蚀柱连续三道浪叠加冲高 · v2.1 · Blender 4.5.3 LTS

[下载 v2.1 恢复工具](https://github.com/wsd465/tideline-7922/releases/download/v2.1/TIDELINE-v2.1-Tools.zip)　·　[20 秒审片](BB-2730/08_preview/SH010_review.mp4)　·　[第三道浪同帧对照](BB-2730/08_preview/V2/V1-V2_F325-F372.mp4)　·　[撤柱对照](BB-2730/08_preview/AB_runup.mp4)　·　[返修核对](BB-2730/08_preview/V2/返修核对.md)

v2.1 是本次正式返修版本。工程、成片及缓存沿用 v2.0。请使用本版工具和[权属与授权附件](BB-2730/02_assets/权属与授权附件.md)。已有工程的客户无需重复下载未改动的缓存。

[主文件与校验值](BB-2730/02_assets/交付附件.csv)　·　[素材清单](BB-2730/02_assets/素材清单.csv)　·　[许可证据](BB-2730/02_assets/license_evidence.json)　·　[工程清单](BB-2730/manifest.json)　·　[客户配合事项](BB-2730/02_assets/需另行确认事项.md)

## 恢复工程

解压 v2.1 工具包或[本版仓库源码](https://github.com/wsd465/tideline-7922/archive/refs/tags/v2.1.zip)，在含有 restore.py 的目录打开终端。使用 Python 3.11 或以上版本，按实际情况选择一条命令。Windows 可将 python 换成 py。恢复结果写入新目录 V21/BB-2730。

| 已有文件 | 命令 | 下载内容 |
|---|---|---|
| 已有 v1.1 完整工程 | `python restore.py V21 --base restored/BB-2730` | 仅 2.51 GB 增量，预留 25 GB |
| 已有 v2.0 完整工程 | `python restore.py V21 --base V2/BB-2730 --v2` | 直接使用工具包所附更新文件，预留 22 GB |
| 从零开始 | `python restore.py V21` | 自动拉取底包和增量，预留 45 GB |

将 --base 后的示例目录换成实际工程根目录。工具自动合并分片，逐项校验并保留原件。网络中断可重新执行原命令。如果已开始解压，请先给不完整的 BB-2730 目录改名。下载源码本身不包含大型缓存和逐帧图。

## 手动安装

在完整的 [v1.1 底包](https://github.com/wsd465/tideline-7922/releases/tag/v1.1) 副本上依次解压以下四个 ZIP，合并同名目录并覆盖副本中的旧文件。使用 `python restore.py V21 --zip-only` 可获得四个 ZIP。已有完整 v2.0 时只需最后一个 ZIP。v2.1 授权和清单替代先前版本。

| 分卷 | 交付内容 | 位置 |
|---|---|---|
| V2-01-Project.zip | 主工程、成片、声音、重建脚本与同帧对照 | v2.0，9 段 |
| V2-02-Whitewater.zip | 水雾、泡沫和碎浪飞滴缓存 | v2.0，18 段 |
| V2-03-Frames.zip | F287–480 更新帧 | v2.0，74 段 |
| V2.1-04-Rights.zip | 权属附件、客户配合事项、素材和文件清单、说明及校验值 | v2.1 工具包内 |

[原始增量三卷](https://github.com/wsd465/tideline-7922/releases/tag/v2.0)　·　[缓存恢复路径](BB-2730/08_preview/V2/缓存定位.md)　·　[分片索引](V2-parts.json)　·　[本版补充分卷校验值](V2.1-Rights.sha256)

## 复核

主工程为 V21/BB-2730/01_project/TIDELINE.blend。成片为 V21/BB-2730/07_output/TIDELINE_20s_1080p24.mp4。全片 20 秒，1920 × 1080，24 fps，F1–480。两组 FLIP 缓存不变。修正了第三次冲高时的水体拉伸，调整飞沫回落与柱侧泡沫。F100、F214、F334 撤柱后原迎浪面高度分别降低 1.3500、2.0999、4.3500 米。

~~~text
python verify_tide.py V21/BB-2730
blender -b --factory-startup --python-exit-code 1 -P portable_check.py -- V21/BB-2730
~~~

[复开实测](恢复实测.md)　·　[交付与重建说明](BB-2730/交付说明.md)

![原版与返修版同帧对照](BB-2730/08_preview/V2/V1-V2.jpg)
