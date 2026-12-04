# DeepSuki-QSign

独立的 QQNT 签名与安全通道服务，提供 `/sign`、`/channel/*` 和 `/healthz`，可与 [DeepSukiQQNT](https://github.com/xiaojiang233/DeepSukiQQNT) 等兼容客户端配合使用。仓库不包含腾讯 QQ 的运行时二进制；启动程序从腾讯官方下载固定版本、校验后在用户本机提取。

签名请求包括 QQ 号、设备标识和待签名的协议内容。发送到他人的服务时，这些数据会到达对方机器；API Key 只控制访问，不能加密数据。默认只在本机回环监听，跨机器使用时请使用可信的加密隧道并自行保护访问凭据。

## Windows x64：下载后双击

从本项目 Releases 下载 Windows x64 ZIP，核对 `SHA256SUMS.txt` 后解压，双击 `DeepSuki-QSign.exe`。首次启动会下载腾讯官方 QQ `9.9.37-54395` 安装包、核对 SHA-256 并在 `%LOCALAPPDATA%\DeepSuki-QSign\runtime` 提取运行时；不会安装或修改现有 QQ。下载约 319 MiB，提取需要额外磁盘空间。服务地址为 `http://127.0.0.1:18080/sign`；关闭控制台窗口或按 Ctrl+C 停止。

ZIP 包含独立工作进程及 7-Zip，用户无需安装 Python、编译器或 7-Zip。服务不包含 QQ 安装包、`wrapper.node` 或其他 QQ 运行时文件。7-Zip 的许可文件随发布包一并提供。

可在 PowerShell 中执行自测，或复用已下载的同版本官方安装包：

```powershell
.\DeepSuki-QSign.exe --test
.\DeepSuki-QSign.exe --installer 'D:\Downloads\QQ_9.9.37_261103_x64_01.exe'
```

安装包和 `wrapper.node` 等关键文件均校验固定 SHA-256。版本不同或校验失败时程序停止；固定偏移只适用于该版本，不要替换为其他版本的模块。工作数据保存在 `%LOCALAPPDATA%\DeepSuki-QSign\data`，可设置 `DEEPSUKI_QSIGN_HOME` 更改目录。

从源码运行时，需要 Python 3.10+、MSVC x64 和 7-Zip。在 x64 Visual Studio Developer Command Prompt 中运行 `build_windows.bat`，再运行 `python launcher.py`。从源码制作可执行程序还需 PyInstaller，执行 `build_release.ps1`。

## 与 DeepSukiQQNT 联动

签名服务与 QQNT 在同一台 Windows 电脑上时，QQNT 配置中设置：

```json
{"qq": {"sign_url": "http://127.0.0.1:18080/sign", "platform": "windows-latest"}}
```

请把字段合并到已有的 `qq` 对象，保留原配置和设备标识。Windows 运行时使用 Windows QQ 的 QUA；切换平台配置可能影响已有登录会话，修改前请备份配置和登录凭据。服务启动或 `/healthz` 返回成功不代表 QQ 已登录，须由用户扫码并确认 QQNT 出现 `[session] Online!`。Windows 工作进程的初始化、模拟签名和安全通道回调已在本机验证；真实账号的完整登录仍需实机验证。

如需启用 API Key，在启动服务前设置 `DEEPSUKI_QSIGN_API_TOKEN`，并在 QQNT 中设置相同的环境变量或 `qq.sign_api_key`。环境变量非空时优先。Key 最多 512 个不含空格的可打印 ASCII 字符。`/sign` 和 `/channel/*` 需要 Bearer 认证，`/healthz` 不需要。

## Linux x86-64

从 Releases 下载 `DeepSuki-QSign-linux-x64.tar.gz`，核对 `SHA256SUMS.txt`，解压后运行：

```sh
tar -xzf DeepSuki-QSign-linux-x64.tar.gz
cd DeepSuki-QSign
bash start.sh --test
bash start.sh --host 127.0.0.1 --port 18080
```

发布包包含 x86-64 工作进程和所需的备用库，仍需 Python 3 和 `dpkg-deb`。若系统的 glibc 与发布包不兼容，启动脚本会提示并尝试用本机 gcc/g++ 重编译。从源码运行也需要 gcc 和 g++：

```sh
bash start.sh --test
bash start.sh --host 127.0.0.1 --port 18080
```

启动脚本从腾讯官方下载并校验 Linux QQ `3.2.35-54395` 运行时，提取到 `app/`；也可设置 `DEEPSUKI_SIGNER_DEB` 指向相同版本的现有 DEB。Linux 使用 Linux QUA，QQNT 使用对应的 `linux-latest` 配置。

Docker 部署：

```sh
docker compose up -d --build
docker compose logs -f qsign
```

容器在首次启动时下载运行时，健康检查初始等待期为 5 分钟。容器端口默认只发布到宿主机回环；QQNT 如果运行在另一个容器中，需要加入受信任的同一 Docker 网络并使用签名服务的容器地址，不能把容器内的 `127.0.0.1` 当成宿主机。

## 管理接口与测试

设置独立的 `DEEPSUKI_QSIGN_MANAGEMENT_TOKEN`（至少 16 个不含空格的可打印 ASCII 字符）后，可使用 `/management/v1/capabilities`、`/status`、`/config`、`/validate` 和 `/save` 管理 worker 限额与空闲回收时间；修改后重启生效。管理令牌与签名 API Key 不同。

`python -m unittest discover -s tests` 运行不需要 QQ 账号的测试。设置 `QSIGN_TEST_WRAPPER` 和 `QSIGN_TEST_WORKER` 后，Windows 集成测试会使用固定测试数据验证原生模块、HTTP 签名和安全通道，不会登录账号。

本项目按 [AGPL-3.0-only](LICENSE) 授权；腾讯 QQ 及其运行时文件适用各自的许可条款，不包含在本项目发行物中。
