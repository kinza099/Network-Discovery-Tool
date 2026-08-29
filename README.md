<div align="center">

# 🛰️ Network Discovery Tool

**A web-based LAN scanner that finds devices, resolves hostnames, and detects open ports — in real time.**

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=flat-square&logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.0.3-000000?style=flat-square&logo=flask&logoColor=white)
![Scapy](https://img.shields.io/badge/Scapy-2.5.0-red?style=flat-square)
![Status](https://img.shields.io/badge/status-active-brightgreen?style=flat-square)

</div>

---

## 🔎 Overview

Network Discovery Tool finds every live device on your LAN, tells you its
hostname, MAC address (when possible), and which common ports are open —
all through a dark-themed dashboard with a live progress bar. No CLI output
to squint at; just enter a subnet and watch the device cards populate.

<div align="center">

| Enter subnet | Watch it scan | Browse devices |
|:---:|:---:|:---:|
| `192.168.1.0/24` | 🔄 live progress bar | 📇 IP · hostname · MAC · ports |

</div>

---

## ✨ Features

| | Feature | Details |
|---|---|---|
| 📡 | **Host discovery** | Concurrent ICMP ping sweep across the whole subnet |
| 🔗 | **ARP scanning** *(optional)* | Instant MAC address discovery via `scapy` — needs admin/root; auto-falls back to ping-sweep mode if unavailable |
| 🏷️ | **Hostname resolution** | Reverse DNS lookup per live host |
| 🚪 | **Port scanning** | ~19 common services, threaded TCP connect scan |
| 📊 | **Live progress** | Real-time progress bar via background jobs + polling |
| 🗂️ | **Device cards** | IP, hostname, MAC, and open ports at a glance |
| 🧭 | **Auto subnet detection** | Pre-fills your current network on page load |

---

## ⚙️ Requirements

- Python 3.8+
- Flask
- scapy *(optional — only needed for ARP/MAC discovery, requires root/admin
  to send raw packets)*

---

## 🚀 Setup

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

> **Windows users:** `scapy` needs a packet-capture driver. Install
> [Npcap](https://npcap.com/#download) if you want ARP/MAC discovery to
> work — the tool runs fine without it, just in ping-sweep-only mode.

---

## ▶️ Running

```bash
python app.py
```

Then open **http://localhost:5000** in your browser.

<details>
<summary><strong>🔓 Want MAC addresses too? Run with elevated privileges</strong></summary>

```bash
# Linux / macOS
sudo python app.py

# Windows — open your terminal "as Administrator", then:
python app.py
```

Without elevated privileges, the tool still works fully — it just falls
back to ping-sweep-only discovery (no MAC addresses).

</details>

---

## 🧠 How It Works

```mermaid
flowchart LR
    A[Enter subnet] --> B[POST /api/scan]
    B --> C{scapy + admin?}
    C -->|yes| D[ARP broadcast<br/>instant IP/MAC pairs]
    C -->|no| E[skip]
    D --> F[Concurrent ping sweep]
    E --> F
    F --> G[Per host: resolve hostname<br/>+ scan common ports]
    G --> H[Frontend polls job status<br/>every ~700ms]
    H --> I[Render device cards]
```

1. You enter a subnet in CIDR notation (e.g. `192.168.1.0/24`) — auto-filled
   with your current network on page load.
2. The backend starts a background thread that ARP-broadcasts (if available),
   then runs a concurrent ping sweep across every host in the subnet.
3. For each live host, it resolves the hostname and scans common TCP ports.
4. The frontend polls `/api/scan/<job_id>` every ~700ms to update the
   progress bar and renders results as device cards once complete.

---

## 🚪 Ports Scanned

<details>
<summary>Click to expand the full list of ~19 common ports checked per host</summary>

| Port | Service | | Port | Service |
|---|---|---|---|---|
| 21 | FTP | | 445 | SMB |
| 22 | SSH | | 3306 | MySQL |
| 23 | Telnet | | 3389 | RDP |
| 25 | SMTP | | 5432 | PostgreSQL |
| 53 | DNS | | 5900 | VNC |
| 80 | HTTP | | 6379 | Redis |
| 110 | POP3 | | 8080 | HTTP-Alt |
| 135 | MSRPC | | 8443 | HTTPS-Alt |
| 139 | NetBIOS | | 27017 | MongoDB |
| 143 | IMAP | | | |
| 443 | HTTPS | | | |

Want to scan a different set? Edit the `COMMON_PORTS` dictionary at the top
of `scanner.py`.

</details>

---

## 🗂️ Project Structure

```
network-discovery-tool/
├── app.py              # Flask routes & background job handling
├── scanner.py          # Core scanning logic (ping, ports, ARP, hostname)
├── requirements.txt
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```

> ⚠️ **Folder structure matters.** `templates/` and `static/` must sit
> directly next to `app.py` — Flask looks for them by convention. If you
> downloaded the files individually, make sure they land in these exact
> subfolders, not all flattened into one directory.

---

## 🛠️ Troubleshooting

<details>
<summary><code>jinja2.exceptions.TemplateNotFound: index.html</code></summary>

`index.html` isn't inside a `templates/` folder next to `app.py`. Create a
`templates/` folder and a `static/` folder alongside `app.py`, then move
`index.html` into `templates/` and `style.css` + `script.js` into `static/`.

</details>

<details>
<summary><code>WARNING: WinPcap is now deprecated</code></summary>

Harmless — scapy still works. For best results (and to silence the
warning), install [Npcap](https://npcap.com/#download) in
WinPcap-compatible mode.

</details>

<details>
<summary>No devices found / very few results</summary>

- Some devices/firewalls silently drop ICMP ping — they may still be
  online but won't show up in a ping sweep.
- Double-check the subnet is correct for your active network
  (`ipconfig` on Windows, `ifconfig`/`ip a` on Linux/macOS).
- Run with `sudo`/Administrator for ARP scanning, which catches devices
  that ignore ping.

</details>

---

## ⚠️ Limitations & Safe Use

- Ping sweep relies on the system `ping` command and may be blocked by
  firewalls that drop ICMP — some live hosts might not respond even though
  they're online.
- Port scanning uses TCP connect scans (not raw SYN scans), so it doesn't
  require root — but it's slightly more visible to the target than a SYN
  scan.
- Scanning large subnets (e.g. `/16`) is not recommended — this tool is
  built for typical home/lab `/24` networks.
- **Use only on networks you own or have explicit permission to scan.**
  Unauthorized network scanning may violate local laws or acceptable-use
  policies.

---

<div align="center">

Built with Flask + Scapy

</div>
