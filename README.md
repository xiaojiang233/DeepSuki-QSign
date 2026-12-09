<div align="center">
  <h1>DeepSuki-QSign</h1>
  <p>独立的 QQNT 签名与安全通道服务 · 为 <strong>DeepSukiQQNT</strong> 提供跨平台签名协同</p>

  <p>
    <a href="LICENSE"><img src="https://img.shields.io/badge/License-AGPL--3.0-blue?style=flat-square" alt="License" /></a>
    <img src="https://img.shields.io/badge/Linux%20x64-3.2.36--55173-green?style=flat-square" alt="Linux Runtime" />
    <img src="https://img.shields.io/badge/Windows%20x64-9.9.38--55398-0078D6?style=flat-square" alt="Windows Runtime" />
    <img src="https://img.shields.io/badge/QQ%E7%BE%A4-1138937540-12B7F5?style=flat-square" alt="QQ 交流群 1138937540" />
  </p>

  <p>
    <a href="#linux-x86-64">Linux 部署</a> ·
    <a href="#windows-x64">Windows 部署</a> ·
    <a href="#http-接口">HTTP 接口</a> ·
    <a href="https://github.com/xiaojiang233/DeepSukiQQNT">DeepSukiQQNT 主项目</a> ·
    QQ 交流群：<code>1138937540</code>
  </p>
</div>

---

DeepSuki-QSign 封装了独立工作进程 `qsign_worker` 与 HTTP 网关，提供常规包签名（`/sign`）、安全通道协同（`/channel/*`）与运维管理接口（`/management/v1/*`）。

仓库本身**不包含**任何外部专有安装包或运行时动态库；初次运行由程序拉取对应版本安装包并按固定 SHA-256 校验后提取所需组件。

> 签名接口会收到账号标识、设备标识与待签名协议内容；`DEEPSUKI_QSIGN_API_TOKEN` 只负责鉴权，不加密传输载荷。建议监听本地回环或仅在私有可信网络中使用。

## 匹配版本

| 平台 | 对应 QQ 版本 | 主程序 `qq.platform` 配置 |
| --- | --- | --- |
| Linux x86-64 | `3.2.36-55173` | `linux-latest` / `linux` |
| Windows x64 | `9.9.38-55398` | `windows-latest` |

---

## Linux x86-64

### Docker（推荐）

配合 DeepSukiQQNT 根目录 `compose.yaml` 使用，或在本仓库单独启动：

```sh
docker compose up -d --build
docker compose logs -f qsign
```

首次启动会自动拉取 Linux `3.2.36-55173` 运行时包并校验 SHA-256，健康检查初始等待时间为 5 分钟。若主下载源返回 403 或超时，下载器会记录提醒并自动切换至备用镜像并完成 SHA-256 校验。

常用环境变量：
- `DEEPSUKI_QQ_RUNTIME_MIRROR=1`：跳过直连直接使用备用镜像拉取
- `DEEPSUKI_SIGNER_DEB=/path/to/runtime.deb`：使用本地已有 DEB 安装包

### 预编译压缩包 / 源码运行

需要 Python 3、`dpkg-deb`（源码编译需 `gcc`/`g++`）：

```sh
bash start.sh --test                          # 拉取校验运行时并完成自检
bash start.sh --host 127.0.0.1 --port 18080   # 启动服务
```

提取的运行时位于 `app/3.2.36-55173/`，worker 运行状态位于 `data/runtime/3.2.36-55173/`（可用 `DEEPSUKI_QSIGN_DATA_DIR` / `DEEPSUKI_QSIGN_WORKER_DATA_DIR` 自定义）。

---

## Windows x64

### 预编译程序

下载适配 `9.9.38-55398` 的发行包并核对 `SHA256SUMS.txt` 后运行 `DeepSuki-QSign.exe`（内置工作进程与 7-Zip，无需安装 Python 或编译器）：

```powershell
.\DeepSuki-QSign.exe --test
.\DeepSuki-QSign.exe --installer 'D:\Downloads\installer.exe'  # 可选：指定本地安装包
```

首次启动会下载并校验对应版本安装包，数据目录默认在 `%LOCALAPPDATA%\DeepSuki-QSign`（可通过 `DEEPSUKI_QSIGN_HOME` 调整），监听 `http://127.0.0.1:18080/sign`。

### 从源码编译

在安装了 Python 3.10+、MSVC x64（x64 Native Tools Command Prompt）与 7-Zip 的终端中运行：

```bat
build_windows.bat
python launcher.py --test
python launcher.py
```

在 `DeepSukiQQNT` 配置的 `qq` 段中保留原 `guid` 与凭据，合并如下字段即可：

```json
{
  "qq": {
    "sign_url": "http://127.0.0.1:18080/sign",
    "platform": "windows-latest"
  }
}
```

---

## HTTP 接口

| 路径 | 方法 | 鉴权 | 说明 |
| --- | --- | --- | --- |
| `/healthz` | `GET` | 无 | 运行时与服务健康探针 |
| `/sign` | `POST` | 可选 `API Token` | 常规包签名 |
| `/channel/session` | `POST` | 可选 `API Token` | 重建或切换签名会话上下文并拉取初始通道请求 |
| `/channel/poll` | `POST` | 可选 `API Token` | 拉取待发送安全通道请求 |
| `/channel/complete` | `POST` | 可选 `API Token` | 回传服务端通道响应并推进安全通道建链 |
| `/channel/close` | `POST` | 可选 `API Token` | 释放设备对应的安全通道会话 |
| `/management/v1/*` | `GET` / `POST` | 必填 `Management Token` | 查询运行状态与动态更新 `max_workers` 等配置（保存至 `management.json`，重启生效） |

- `DEEPSUKI_QSIGN_API_TOKEN`：可选，最多 512 个不含空格的可见 ASCII 字符；开启后主程序需配置相同的环境变量或 `qq.sign_api_key`。
- `DEEPSUKI_QSIGN_MANAGEMENT_TOKEN`：至少 16 个不含空格的可见 ASCII 字符，与 API Token 独立。

---

## 日志与开发测试

- **统一日志输出**：通过 `qsign_log.py` 统一输出 `HH:MM:SS [标签]`（覆盖 `qsign`、`qsign_worker`、`qsign-http` 状态码分级、`setup` 与 `launcher`），Docker 镜像默认开启 `CLICOLOR_FORCE=1`，Windows 控制台自动启用 UTF-8 与彩色转义，设置 `NO_COLOR=1` 自动切换纯文本。
- **运行单元测试**：

```sh
python -m unittest discover -s tests
```

## License

本项目自有代码按 [GNU AGPL v3.0 only](LICENSE) 开源授权；官方运行时及第三方组件遵循各自原有的许可协议。
