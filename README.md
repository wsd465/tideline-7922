# 潮汐三击　TIDELINE

BB-2730/2730 · 海蚀柱｜连续三道浪叠加冲高

[20 秒试片](BB-2730/08_preview/SH010_review.mp4) · [有柱与撤柱的同步剖面](BB-2730/08_preview/AB_runup.mp4) · [逐秒联系表](BB-2730/08_preview/Timeline_1fps.jpg) · [交付说明](BB-2730/交付说明.md)

![三次冲高](BB-2730/08_preview/Peaks_SH010.jpg)

## 打开工程

本仓库包含可编辑主场景、两组独立求解工程、后期工程、重建源码、低码率小样、检测数据和权属材料。全套压缩分卷共 18.84 GB，请预留 45 GB 空间。请下载仓库源码并解压，在仓库根目录运行下列命令。源码包只含工程、预览和核验材料，完整缓存、逐帧图和成片通过发布页分片恢复。

~~~text
python restore.py ./restored
~~~

使用 Python 3.11 或以上版本。脚本逐段校验 SHA-256，重组并解压十个 ZIP，然后采用本仓库的授权附件、交付说明、manifest.json 和 SHA256SUMS.txt，核验 5,325 项文件摘要。首次运行请使用空目录。中途断网后在原目录重新执行即可续传。Windows 如有系统 curl，将使用其受信任证书。完整工程位于 `restored/BB-2730`。

在 Blender 4.5.3 LTS 中打开 restored/BB-2730/01_project/TIDELINE.blend。无 OptiX 可切 CPU 与 OpenImageDenoise。镜头共 480 帧，1920 × 1080，24 fps，20.00 秒。按每秒 25 元计 500 元。第 1、240、480 帧重渲核对图随分包交付。

## 物理验证

对照两个仅相差岩柱碰撞体的独立求解。在固定迎浪区域读取网格顶点世界高度的第 99 百分位，结果见 [同帧测量表](BB-2730/08_preview/tests/comparison.csv)。

| 帧 | 有柱（米） | 撤柱（米） | 差值（米） |
|---:|---:|---:|---:|
| 100 | 2.225 | 0.875 | 1.350 |
| 214 | 2.925 | 0.8251 | 2.0999 |
| 334 | 5.675 | 1.325 | 4.350 |

恢复后可在仓库根目录使用 Python 3.11 以上版本和 Blender 4.5.3 LTS 复核。

~~~text
python verify_tide.py restored/BB-2730
blender -b --factory-startup --python-exit-code 1 -P portable_check.py -- restored/BB-2730
~~~

[原始核验结果](audit/expected.json) · [四工程重开记录](audit/checks.txt) · [同帧重渲平均误差](audit/rerender.json) · [分卷摘要](Volumes.sha256)

实测环境为 Windows、Python 3.12、Blender 4.5.3 LTS。同机新目录重开验证，收件端仍需在目标设备核验。PC2 轨迹按连续点索引抽样，点槽可回收。移动岩柱后需要重新烘焙流体和计算白水，具体步骤见交付说明。

## 完整文件

[20 秒成片](https://github.com/wsd465/tideline-7922/releases/download/v1.1/TIDELINE_20s_1080p24.mp4) · [v1.1 发布页](https://github.com/wsd465/tideline-7922/releases/tag/v1.1) · [229 个分片的大小与摘要](parts.json) · [恢复工具](restore.py) · [本地分片重组与重开记录](audit/restore.txt)

229 个分片已全部通过摘要核验和匿名下载抽查。原始 ZIP 打包早于授权确认，请使用本版恢复工具取得更新后的文件。已有全部分片时，把它们放在同一目录，可离线重组。

~~~text
python restore.py ./restored --parts-dir ./transfer
~~~

每个 ZIP 独立解压到同一父目录。成片在 `07_output`，缓存位于 `03_cache`，逐帧图位于 `04_render/SH010`。请保留 `SHA256SUMS.txt` 和各目录的相对位置。

## 创作与授权

项目以 AI 辅助编程制作。环境贴图来源、署名与 CC0 依据详见 [素材清单](BB-2730/02_assets/素材清单.csv) 和 [许可记录](BB-2730/02_assets/license_evidence.json)。交付方于 2026 年 12 月 16 日确认授权本订单客户按双方约定用途使用本次制作的 Blender 工程及成片。详见[权属与授权附件](BB-2730/02_assets/权属与授权附件.md)。
