# ProxyGo

[English](#english) | [简体中文](#简体中文)

---

## <a name="english"></a>English

ProxyGo is a lightweight, zero-dependency, open-source **Proxifier alternative** designed specifically for macOS. It allows you to selectively route network traffic of individual applications through a local SOCKS5 or HTTP proxy (such as v2ray, Clash, shadowsocks, etc.) without having to enable global system-wide proxy settings.

### Features

- **Application-Specific Routing**: Route only selected applications through your proxy.
- **Zero Dependencies**: Built entirely using macOS's built-in Python 3 and Tkinter library. No `pip install` required.
- **Modern Dark UI**: A clean, Tokyo Night inspired dark mode GUI.
- **Tailored Injection Mechanisms**:
  - **Chromium / Electron apps** (e.g., Chrome, VS Code, Cursor, Discord, Slack): Automatic proxy-server argument injection, capturing all render and network traffic.
  - **CLI / General apps** (e.g., terminal tools, git, node): Seamless environment variables injection (`ALL_PROXY`, `HTTP_PROXY`, etc.).
- **Smooth Scrolling**: Engineered with a robust macOS-optimized scrollable container to handle inertial touch scrolling seamlessly.
- **App Status Tracking**: Visual status indicators show which apps are currently running under proxy rule.

### Getting Started

#### Prerequisites

- macOS
- Python 3 (system Python at `/usr/bin/python3` or Homebrew Python)

#### Running ProxyGo

Simply execute the startup script in your terminal:

```bash
chmod +x run.sh
./run.sh
```

Or run the python script directly:

```bash
python3 proxygo.py
```

### How It Works

1. **Scan**: On startup, it scans typical macOS application directories (`/Applications`, `/System/Applications`, etc.) to build a searchable list.
2. **Select & Start**: Select the apps you want to proxy. Click **Start Selected with Proxy**.
3. **Environment/Flag Injection**: ProxyGo shuts down any existing instance of the selected applications and starts them anew, injecting the SOCKS5 proxy configurations directly.

### License

MIT License

---

## <a name="简体中文"></a>简体中文

ProxyGo 是一款专为 macOS 设计的轻量级、零依赖、开源的 **Proxifier 替代工具**。它允许您选择性地让单个应用程序的网络流量通过本地 SOCKS5 或 HTTP 代理（如 v2ray、Clash、shadowsocks 等）进行路由，而无需开启全局系统级代理。

### 特性

- **指定应用路由**：仅让您选择的应用程序通过代理访问网络。
- **零依赖**：完全使用 macOS 系统自带的 Python 3 和 Tkinter 标准库构建，无需执行 `pip install` 安装任何第三方依赖。
- **现代深色界面**：采用基于 Tokyo Night 配色的现代暗黑主题 GUI。
- **定制化注入机制**：
  - **Chromium / Electron 架构应用**（如 Chrome、VS Code、Cursor、Discord、Slack）：自动注入 `--proxy-server` 启动参数，捕获其所有的渲染和网络流量。
  - **命令行与常规应用**（如终端工具、git、node 等）：无缝注入环境变量（`ALL_PROXY`、`HTTP_PROXY` 等）。
- **平滑滚动**：专门针对 macOS 触控板进行了平滑滚动优化，完美适配惯性滑动。
- **应用状态跟踪**：直观显示哪些应用程序当前正处于代理启动状态。

### 快速开始

#### 前提条件

- macOS 系统
- Python 3（系统自带的 `/usr/bin/python3` 或通过 Homebrew 安装的 Python）

#### 运行 ProxyGo

在终端中执行启动脚本即可：

```bash
chmod +x run.sh
./run.sh
```

或者直接使用 Python 运行：

```bash
python3 proxygo.py
```

### 工作原理

1. **扫描应用**：启动时自动扫描 macOS 标准应用目录（如 `/Applications`、`/System/Applications` 等），生成可搜索的应用列表。
2. **选择并启动**：勾选想要代理的应用程序，点击 **Start Selected with Proxy**。
3. **环境/参数注入**：ProxyGo 会安全关闭目标应用已运行的实例并重新启动它，同时将代理配置直接注入其中。

### 开源协议

MIT License
