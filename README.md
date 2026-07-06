# ProxyGo

ProxyGo is a lightweight, zero-dependency, open-source **Proxifier alternative** designed specifically for macOS. It allows you to selectively route network traffic of individual applications through a local SOCKS5 or HTTP proxy (such as v2ray, Clash, shadowsocks, etc.) without having to enable global system-wide proxy settings.

## Features

- **Application-Specific Routing**: Route only selected applications through your proxy.
- **Zero Dependencies**: Built entirely using macOS's built-in Python 3 and Tkinter library. No `pip install` required.
- **Modern Dark UI**: A clean, Tokyo Night inspired dark mode GUI.
- **Tailored Injection Mechanisms**:
  - **Chromium / Electron apps** (e.g., Chrome, VS Code, Cursor, Discord, Slack): Automatic proxy-server argument injection, capturing all render and network traffic.
  - **CLI / General apps** (e.g., terminal tools, git, node): Seamless environment variables injection (`ALL_PROXY`, `HTTP_PROXY`, etc.).
- **Smooth Scrolling**: Engineered with a robust macOS-optimized scrollable container to handle inertial touch scrolling seamlessly.
- **App Status Tracking**: Visual status indicators show which apps are currently running under proxy rule.

## Getting Started

### Prerequisites

- macOS
- Python 3 (system Python at `/usr/bin/python3` or Homebrew Python)

### Running ProxyGo

Simply execute the startup script in your terminal:

```bash
chmod +x run.sh
./run.sh
```

Or run the python script directly:

```bash
python3 proxygo.py
```

## How It Works

1. **Scan**: On startup, it scans typical macOS application directories (`/Applications`, `/System/Applications`, etc.) to build a searchable list.
2. **Select & Start**: Select the apps you want to proxy. Click **Start Selected with Proxy**.
3. **Environment/Flag Injection**: ProxyGo shuts down any existing instance of the selected applications and starts them anew, injecting the SOCKS5 proxy configurations directly.

## License

MIT License
