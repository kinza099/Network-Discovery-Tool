"""
Network Discovery Tool - Core Scanner Module
Handles host discovery (ping sweep), port scanning, hostname resolution,
and MAC/vendor lookup for devices on a local network.
"""

import ipaddress
import platform
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue

try:
    from scapy.all import ARP, Ether, srp
    SCAPY_AVAILABLE = True
except Exception:
    SCAPY_AVAILABLE = False


COMMON_PORTS = {
    21: "FTP", 22: "SSH", 23: "Telnet", 25: "SMTP", 53: "DNS",
    80: "HTTP", 110: "POP3", 135: "MSRPC", 139: "NetBIOS",
    143: "IMAP", 443: "HTTPS", 445: "SMB", 3306: "MySQL",
    3389: "RDP", 5432: "PostgreSQL", 5900: "VNC", 8080: "HTTP-Alt",
    8443: "HTTPS-Alt", 6379: "Redis", 27017: "MongoDB",
}


def get_local_subnet():
    """Best-effort guess of the local /24 subnet based on the primary interface."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        network = ipaddress.ip_network(f"{local_ip}/24", strict=False)
        return str(network), local_ip
    except Exception:
        return "192.168.1.0/24", "unknown"


def ping_host(ip, timeout=1):
    """Cross-platform single ping check."""
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout * 1000), str(ip)]
    else:
        cmd = ["ping", "-c", "1", "-W", str(timeout), str(ip)]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout + 1
        )
        return result.returncode == 0
    except Exception:
        return False


def resolve_hostname(ip):
    try:
        return socket.gethostbyaddr(str(ip))[0]
    except Exception:
        return None


def scan_port(ip, port, timeout=0.5):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(timeout)
            result = sock.connect_ex((str(ip), port))
            return result == 0
    except Exception:
        return False


def scan_ports(ip, ports=None, timeout=0.5, max_workers=50):
    if ports is None:
        ports = list(COMMON_PORTS.keys())
    open_ports = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {executor.submit(scan_port, ip, p, timeout): p for p in ports}
        for future in as_completed(future_map):
            port = future_map[future]
            try:
                if future.result():
                    open_ports.append({"port": port, "service": COMMON_PORTS.get(port, "Unknown")})
            except Exception:
                pass
    return sorted(open_ports, key=lambda x: x["port"])


def arp_scan(subnet, timeout=2):
    """Fast ARP-based discovery. Requires scapy + admin/root privileges."""
    if not SCAPY_AVAILABLE:
        return []
    devices = []
    try:
        arp_request = ARP(pdst=subnet)
        broadcast = Ether(dst="ff:ff:ff:ff:ff:ff")
        packet = broadcast / arp_request
        answered, _ = srp(packet, timeout=timeout, verbose=False)
        for _, received in answered:
            devices.append({"ip": received.psrc, "mac": received.hwsrc})
    except PermissionError:
        return []
    except Exception:
        return []
    return devices


def ping_sweep(subnet, max_workers=100, progress_callback=None):
    """Discover live hosts in a subnet via concurrent ping."""
    network = ipaddress.ip_network(subnet, strict=False)
    hosts = list(network.hosts())
    live_hosts = []
    completed = 0
    lock = threading.Lock()

    def worker(ip):
        nonlocal completed
        alive = ping_host(ip)
        with lock:
            completed += 1
            if progress_callback:
                progress_callback(completed, len(hosts))
        return ip, alive

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(worker, ip) for ip in hosts]
        for future in as_completed(futures):
            ip, alive = future.result()
            if alive:
                live_hosts.append(str(ip))

    return sorted(live_hosts, key=lambda x: ipaddress.ip_address(x))


def full_discovery(subnet, scan_ports_flag=True, progress_callback=None):
    """Run ARP scan (if available) + ping sweep, merge results, resolve hostnames."""
    results = {}

    arp_devices = arp_scan(subnet)
    for dev in arp_devices:
        results[dev["ip"]] = {"ip": dev["ip"], "mac": dev["mac"], "hostname": None, "open_ports": []}

    live_hosts = ping_sweep(subnet, progress_callback=progress_callback)
    for ip in live_hosts:
        if ip not in results:
            results[ip] = {"ip": ip, "mac": None, "hostname": None, "open_ports": []}

    def enrich(ip):
        results[ip]["hostname"] = resolve_hostname(ip)
        if scan_ports_flag:
            results[ip]["open_ports"] = scan_ports(ip)

    with ThreadPoolExecutor(max_workers=20) as executor:
        list(executor.map(enrich, results.keys()))

    devices = list(results.values())
    devices.sort(key=lambda d: ipaddress.ip_address(d["ip"]))
    return devices
