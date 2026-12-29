# 237 固件 · x86_64 与 Netcore N60 Pro

两个工作流独立构建，均使用 [237 源码](https://github.com/padavanonly/immortalwrt-mt798x-mtwifi/tree/openwrt-24.10-6.6) 的 `openwrt-24.10-6.6` 分支，以及 [Maofan 官方仓库](https://github.com/huladabang/luci-theme-maofan) 的 `main` 分支。首次启动默认启用 Maofan 主题、仪表盘和流量统计组件。网络沿用上游默认设置，建议先通过有线连接设置管理密码。

| 工作流 | 适用设备 | 预装应用 |
| --- | --- | --- |
| [X86-237-iStore](.github/workflows/X86-237-iStore.yml) | x86_64 Generic，UEFI 或传统 BIOS | iStore 应用商店，按需安装插件 |
| [N60-PRO-237-NIKKI](.github/workflows/N60-PRO-237-NIKKI.yml) | 磊科 N60 Pro 原版，512 MB RAM / 128 MB NAND | Nikki、Mihomo，高功率无线，不含 iStore |

## 自动与手动构建

每周二、四、六北京时间 **05:15**，两个工作流分别从默认分支启动完整构建，成功后各自发布 Release。GitHub Actions 的实际启动时间可能因排队延后。

需要单独构建时，在 GitHub Actions 中选择对应工作流，点击 **Run workflow**。

- 勾选 `TEST`：运行 `make defconfig` 并校验配置，上传配置和源码提交记录，跳过固件编译与 Release 发布。
- 不勾选 `TEST`（默认）：完成配置校验后编译固件，检查镜像与软件包清单，上传构建产物并发布 Release。正式构建会缓存下载包和 ccache 编译结果。

## x86_64 · iStore

[x86 配置](Config/X86-237-iStore.txt) 使用 1 GiB 的 ext4 根分区，集成 [iStore 官方软件源](https://github.com/linkease/istore)、`luci-compat` 和 opkg，不预装代理或 Docker。联网后在 LuCI 打开 **iStore**，按需安装插件。需要额外内核模块的插件受固件内核版本及软件源限制。

- UEFI：`x86-64-237-istore-ext4-combined-efi.img.gz`
- 传统 BIOS：`x86-64-237-istore-ext4-combined.img.gz`

**请先备份目标磁盘。** 按启动方式选择一个镜像，校验后解压，将 `.img` 写入整块目标磁盘。写入会覆盖原分区和数据。[校验脚本](Scripts/X86-237-iStore.py) 检查构建配置、软件包清单和两类镜像。

## Netcore N60 Pro · Nikki

[配置脚本](Scripts/N60-Pro-237.py) 从上游 `defconfig/mt7975-ipailna-high-power.config` 提取无线参数，再合并[本地配置](Config/N60-PRO-237-NIKKI.txt)。使用 N60 Pro 原有设备树与分区定义，保留闭源无线驱动依赖的 HNAT 和 WARP 模块。[Nikki](https://github.com/nikkinikki-org/OpenWrt-nikki) 跟随 `main` 分支。

升级镜像：`netcore-n60-pro-237-nikki-squashfs-sysupgrade.bin`。**刷写前请核对设备型号、U-Boot 和分区布局。** 请勿与 `.itb` 镜像互换使用。镜像超过 96 MiB 时构建失败，实际可用容量取决于设备分区布局。

## 下载与校验

正式构建成功后，可从 Actions 的 `<工作流名>-firmware-*` 构建产物或 `<工作流名>-运行ID-尝试次数` Release 下载镜像及以下文件：

- `SHA256SUMS`：镜像的 SHA256 校验和。
- `firmware.manifest`：实际安装的软件包清单。
- `full.config`、`diff.config`：完整配置和差异配置。
- `source-revisions.txt`：本次构建使用的源码及 feeds 提交。上游分支会更新，未锁定全部版本。

工作流在配置生成后检查目标和软件包，编译后再次核对 `firmware.manifest`。编译与镜像检查不能替代实机验证。

## 自动清理

每周日按北京时间清理，N60 Pro 和 x86_64 **各保留最新一份正式固件**。x86_64 的 UEFI 和 BIOS 镜像属于同一份固件。

- **05:00** [`Auto-Clean`](.github/workflows/Auto-Clean.yml)：按发布时间保留每款设备最新的完整正式 Release，删除更早的固件 Release 和对应标签（包括已停用的 N60 Pro DAED、DAE-DOONA 版本）。跳过草稿、预发布和无关标签。
- **05:05** [`Logs-Clean`](.github/workflows/Logs-Clean.yml)：每个构建工作流保留最近一次成功上传且未过期的正式固件及其运行记录，清理旧记录和关联附件，包括测试配置和失败诊断。正在构建的任务不受影响。Actions 附件仍受 GitHub 保留期限限制。

两个清理工作流都支持手动运行，默认勾选 `dry_run`，只预览清单。取消勾选后才会执行删除。定时任务自动执行删除。

## 许可证

[MIT](LICENSE)
