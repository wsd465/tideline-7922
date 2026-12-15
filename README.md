# 潮汐三击　TIDELINE

BB-2730/2730 · 海蚀柱｜连续三道浪叠加冲高

[20 秒试片](BB-2730/08_preview/SH010_review.mp4) · [有柱与撤柱的同步剖面](BB-2730/08_preview/AB_runup.mp4) · [逐秒联系表](BB-2730/08_preview/Timeline_1fps.jpg) · [交付说明](BB-2730/交付说明.md)

![三次冲高](BB-2730/08_preview/Peaks_SH010.jpg)

## 打开工程

本仓库包含可编辑主场景、两组独立求解工程、后期工程、重建源码、低码率小样、检测数据和权属材料。完整工程约 18.84 GB。解压全部十个独立 ZIP 到同一父目录，合并 BB-2730 文件夹，每卷用 Volumes.sha256 校验。请留出 45 GB 空间。GitHub 自动生成的 Source code 压缩包不含完整缓存、母版和逐帧图。

在 Blender 4.5.3 LTS 中打开 BB-2730/01_project/TIDELINE.blend。无 OptiX 可切 CPU 与 OpenImageDenoise。镜头共 480 帧，1920 × 1080，24 fps，20.00 秒。按每秒 25 元计 500 元。第 1、240、480 帧重渲核对图随分包交付。

## 物理验证

对照两个仅相差岩柱碰撞体的独立求解。在固定迎浪区域读取网格顶点世界高度的第 99 百分位，结果见 [同帧测量表](BB-2730/08_preview/tests/comparison.csv)。

| 帧 | 有柱（米） | 撤柱（米） | 差值（米） |
|---:|---:|---:|---:|
| 100 | 2.225 | 0.875 | 1.350 |
| 214 | 2.925 | 0.8251 | 2.0999 |
| 334 | 5.675 | 1.325 | 4.350 |

将仓库根目录下的检查脚本放在解压出的 BB-2730 文件夹旁。使用 Python 3.11 以上标准库及 Blender 4.5.3 LTS，在该父目录执行以下命令。

~~~text
python verify_tide.py BB-2730
blender -b --factory-startup --python-exit-code 1 -P portable_check.py -- BB-2730
~~~

[原始核验结果](audit/expected.json) · [四工程重开记录](audit/checks.txt) · [同帧重渲平均误差](audit/rerender.json) · [分卷摘要](Volumes.sha256)

实测环境为 Windows、Python 3.12、Blender 4.5.3 LTS。同机新目录重开验证，收件端仍需在目标设备核验。PC2 轨迹按连续点索引抽样，点槽可回收。移动岩柱后需要重新烘焙流体和计算白水，具体步骤见交付说明。

## 完整文件

分卷全部可用且校验通过后再合并解压。完整母版位于 07_output，缓存位于 03_cache，逐帧图位于 04_render。

- [BB-2730_01_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_01_of_10.zip)
- [BB-2730_02_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_02_of_10.zip)
- [BB-2730_03_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_03_of_10.zip)
- [BB-2730_04_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_04_of_10.zip)
- [BB-2730_05_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_05_of_10.zip)
- [BB-2730_06_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_06_of_10.zip)
- [BB-2730_07_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_07_of_10.zip)
- [BB-2730_08_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_08_of_10.zip)
- [BB-2730_09_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_09_of_10.zip)
- [BB-2730_10_of_10.zip](https://github.com/wsd465/tideline-7922/releases/download/v1.1/BB-2730_10_of_10.zip)

## 创作与授权

项目以 AI 辅助编程制作。环境贴图来源、署名与 CC0 依据详见 [素材清单](BB-2730/02_assets/素材清单.csv) 和 [许可记录](BB-2730/02_assets/license_evidence.json)。[权属与授权附件](BB-2730/02_assets/权属与授权附件.md) 为待签版本。公开供核验不代表已签署授权、已转让权利或客户已验收。
