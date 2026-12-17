# tools/：外部工具

本仓库**不附带**任何游戏文件或第三方二进制。

`build_config.py` 需要 `alice.exe`（alice-tools 0.13.0，开源：<https://github.com/nunuhara/alice-tools> 或其社区 fork）放到本仓库文件夹根目录，
文件名保持 `alice.exe`。版本号可用 `alice.exe --version` 确认，输出应为 `alice-tools version 0.13.0`。

> 说明：alice-tools 采用 GPL 类许可证，上游源码/发布页有对应二进制。把 alice.exe 再分发进本仓库前，
> 请自行确认其许可证与署名要求；最省事的做法是让使用者从发布页自取，本仓库只留链接。
> 仓库的 .gitignore 默认忽略 `*.exe`，所以直接 `git add .` 也不会把它提交进去。

首次运行（没有 `rance7.jam`）时，脚本会用 alice 把你的原版 `rance7.orig.ain` 反汇编成 `rance7.jam`（约 17 MB，本地产物，不要提交）。
