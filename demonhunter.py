#!/usr/bin/env python3
"""
DemonHunter 👹 - System Evil Detector
Hunts malicious processes, rogue network connections, and suspicious services.
"""

import os
import sys
import json
import time
import argparse
import subprocess
import socket
import re
from datetime import datetime

# ANSI Colors
RED = "\033[91m"
YELLOW = "\033[93m"
GREEN = "\033[92m"
CYAN = "\033[96m"
MAGENTA = "\033[95m"
BOLD = "\033[1m"
DIM = "\033[2m"
RESET = "\033[0m"
BLINK = "\033[5m"

BANNER = f"""
{RED}{BOLD}
  ██████╗ ███████╗███╗   ███╗ ██████╗ ███╗   ██╗
  ██╔══██╗██╔════╝████╗ ████║██╔═══██╗████╗  ██║
  ██║  ██║█████╗  ██╔████╔██║██║   ██║██╔██╗ ██║
  ██║  ██║██╔══╝  ██║╚██╔╝██║██║   ██║██║╚██╗██║
  ██████╔╝███████╗██║ ╚═╝ ██║╚██████╔╝██║ ╚████║
  ╚═════╝ ╚══════╝╚═╝     ╚═╝ ╚═════╝ ╚═╝  ╚═══╝
{RESET}{MAGENTA}{BOLD}
  ██╗  ██╗██╗   ██╗███╗   ██╗████████╗███████╗██████╗
  ██║  ██║██║   ██║████╗  ██║╚══██╔══╝██╔════╝██╔══██╗
  ███████║██║   ██║██╔██╗ ██║   ██║   █████╗  ██████╔╝
  ██╔══██║██║   ██║██║╚██╗██║   ██║   ██╔══╝  ██╔══██╗
  ██║  ██║╚██████╔╝██║ ╚████║   ██║   ███████╗██║  ██║
  ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝   ╚═╝   ╚══════╝╚═╝  ╚═╝
{RESET}
{DIM}  👹 Hunt. Detect. Exorcise. — v1.0.0{RESET}
"""

# Known suspicious indicators
SUSPICIOUS_PROCESSES = [
    "netcat", "nc", "ncat", "nmap", "masscan", "hydra", "john", "hashcat",
    "metasploit", "msfconsole", "msfvenom", "wireshark", "tcpdump",
    "keylogger", "mimikatz", "cobalt", "beacon", "empire", "pupy",
    "backdoor", "rootkit", "cryptominer", "xmrig", "minerd",
    "reverse_shell", "bind_shell", "ngrok", "frpc", "frps",
]

SUSPICIOUS_PORTS = {
    4444: "Metasploit default",
    1337: "Common backdoor",
    31337: "Elite backdoor / Back Orifice",
    6666: "Common RAT",
    6667: "IRC (possible botnet C2)",
    6668: "IRC variant",
    6669: "IRC variant",
    1234: "Generic backdoor",
    5555: "Android ADB / common RAT",
    9001: "Tor relay default",
    9050: "Tor SOCKS proxy",
    8888: "Jupyter / common proxy",
    2222: "Non-standard SSH",
    65535: "Common backdoor port",
    12345: "NetBus RAT",
    54321: "Reverse NetBus",
    3333: "Cryptominer pool",
    14444: "Cryptominer pool",
    45560: "Common RAT",
}

SUSPICIOUS_SERVICES = [
    "unknown", "suspicious", "backdoor", "vnc", "teamviewer",
    "anydesk", "ngrok", "frp", "tunnel",
]

def print_section(title, icon="👹"):
    print(f"\n{BOLD}{CYAN}{'─'*60}{RESET}")
    print(f"{BOLD}{icon}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'─'*60}{RESET}")

def threat_level(score):
    if score == 0:
        return f"{GREEN}✅ CLEAN{RESET}", "clean"
    elif score <= 2:
        return f"{YELLOW}⚠️  SUSPICIOUS{RESET}", "suspicious"
    elif score <= 5:
        return f"{RED}🔴 DANGER{RESET}", "danger"
    else:
        return f"{RED}{BLINK}☠️  CRITICAL{RESET}", "critical"

def run_cmd(cmd):
    try:
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=10)
        return result.stdout.strip()
    except:
        return ""

def scan_processes():
    """Scan for suspicious running processes"""
    print_section("SCANNING RUNNING PROCESSES", "🔍")
    findings = []

    # Get process list
    ps_output = run_cmd("ps aux 2>/dev/null || tasklist 2>/dev/null")
    lines = ps_output.split('\n')

    for line in lines:
        line_lower = line.lower()
        for suspect in SUSPICIOUS_PROCESSES:
            if suspect in line_lower:
                parts = line.split()
                pid = parts[1] if len(parts) > 1 else "?"
                findings.append({
                    "type": "process",
                    "pid": pid,
                    "name": suspect,
                    "line": line[:80],
                    "severity": "high"
                })
                print(f"  {RED}⚡ DEMON FOUND:{RESET} {BOLD}{suspect}{RESET} (PID: {pid})")
                print(f"  {DIM}  └─ {line[:80]}{RESET}")

    # Check for processes with high CPU (potential cryptominers)
    top_output = run_cmd("ps aux --sort=-%cpu 2>/dev/null | head -5")
    if top_output:
        print(f"\n  {CYAN}Top CPU consumers:{RESET}")
        for l in top_output.split('\n')[1:4]:
            if l.strip():
                parts = l.split()
                if len(parts) > 2:
                    cpu = parts[2]
                    try:
                        if float(cpu) > 80:
                            proc_name = parts[10] if len(parts) > 10 else "unknown"
                            print(f"  {YELLOW}⚠️  HIGH CPU:{RESET} {proc_name} → {cpu}%")
                            findings.append({"type": "high_cpu", "name": proc_name, "cpu": cpu, "severity": "medium"})
                        else:
                            proc_name = parts[10] if len(parts) > 10 else "unknown"
                            print(f"  {DIM}  {cpu}% → {proc_name}{RESET}")
                    except:
                        pass

    if not findings:
        print(f"  {GREEN}✅ No demonic processes detected{RESET}")

    return findings

def scan_network():
    """Scan network connections for suspicious activity"""
    print_section("SCANNING NETWORK CONNECTIONS", "🌐")
    findings = []

    net_output = run_cmd("ss -tulnp 2>/dev/null || netstat -tulnp 2>/dev/null")
    lines = net_output.split('\n')

    listening_ports = []
    for line in lines:
        # Extract port numbers
        port_matches = re.findall(r':(\d+)\s', line)
        for port_str in port_matches:
            port = int(port_str)
            if port in SUSPICIOUS_PORTS:
                desc = SUSPICIOUS_PORTS[port]
                findings.append({
                    "type": "port",
                    "port": port,
                    "description": desc,
                    "line": line[:80],
                    "severity": "high"
                })
                print(f"  {RED}⚡ EVIL PORT:{RESET} {BOLD}{port}{RESET} → {desc}")
                print(f"  {DIM}  └─ {line[:80]}{RESET}")
            elif 1024 <= port <= 65535 and port not in [8080, 8443, 3000, 5000, 8000, 9000]:
                listening_ports.append(port)

    # Check active outbound connections
    conn_output = run_cmd("ss -tnp state established 2>/dev/null | head -20")
    if conn_output:
        print(f"\n  {CYAN}Active established connections:{RESET}")
        conn_lines = conn_output.split('\n')
        count = 0
        for line in conn_lines[1:]:
            if line.strip() and count < 5:
                print(f"  {DIM}  → {line[:80]}{RESET}")
                count += 1

    # DNS leak check
    print(f"\n  {CYAN}Checking DNS configuration...{RESET}")
    dns_output = run_cmd("cat /etc/resolv.conf 2>/dev/null")
    if dns_output:
        for line in dns_output.split('\n'):
            if 'nameserver' in line:
                ns = line.split()[-1] if line.split() else ''
                # Flag unusual DNS servers
                trusted_dns = ['8.8.8.8', '8.8.4.4', '1.1.1.1', '1.0.0.1', '9.9.9.9']
                if ns and ns not in trusted_dns and not ns.startswith('192.168') and not ns.startswith('10.') and not ns.startswith('172.'):
                    print(f"  {YELLOW}⚠️  UNUSUAL DNS:{RESET} {ns}")
                    findings.append({"type": "dns", "server": ns, "severity": "medium"})
                else:
                    print(f"  {GREEN}  ✓ DNS: {ns}{RESET}")

    if not findings:
        print(f"  {GREEN}✅ No demonic network activity detected{RESET}")

    return findings

def scan_services():
    """Scan system services for suspicious entries"""
    print_section("SCANNING SYSTEM SERVICES / DAEMONS", "⚙️")
    findings = []

    # Systemd services
    svc_output = run_cmd("systemctl list-units --type=service --state=running 2>/dev/null | head -40")
    if svc_output:
        lines = svc_output.split('\n')
        print(f"  {CYAN}Running services:{RESET}")
        for line in lines[1:]:
            if '.service' in line:
                for suspect in SUSPICIOUS_SERVICES:
                    if suspect in line.lower():
                        print(f"  {RED}⚡ SUSPICIOUS SERVICE:{RESET} {line[:70]}")
                        findings.append({"type": "service", "line": line[:70], "severity": "high"})

    # Cron jobs
    print(f"\n  {CYAN}Checking crontabs...{RESET}")
    cron_output = run_cmd("crontab -l 2>/dev/null")
    if cron_output and "no crontab" not in cron_output.lower():
        print(f"  {YELLOW}⚠️  User crontab found:{RESET}")
        for line in cron_output.split('\n')[:5]:
            if line.strip() and not line.startswith('#'):
                print(f"  {DIM}  └─ {line[:80]}{RESET}")
                # Flag suspicious cron entries
                if any(s in line.lower() for s in ['wget', 'curl', 'bash', 'python', 'nc ', 'base64']):
                    findings.append({"type": "cron", "line": line, "severity": "high"})
                    print(f"  {RED}  ☠️  SUSPICIOUS CRON DETECTED!{RESET}")
    else:
        print(f"  {GREEN}  ✓ No user crontab{RESET}")

    # Startup scripts
    startup_output = run_cmd("ls /etc/init.d/ 2>/dev/null")
    if startup_output:
        scripts = startup_output.split()
        print(f"\n  {CYAN}Init.d scripts: {len(scripts)} found{RESET}")

    if not findings:
        print(f"  {GREEN}✅ No demonic services detected{RESET}")

    return findings

def scan_files():
    """Scan for suspicious files"""
    print_section("SCANNING SUSPICIOUS FILES", "📁")
    findings = []

    # SUID binaries
    print(f"  {CYAN}Checking SUID binaries...{RESET}")
    suid_output = run_cmd("find /usr /bin /sbin -perm -4000 2>/dev/null | head -10")
    if suid_output:
        known_suid = ['sudo', 'su', 'passwd', 'ping', 'mount', 'umount', 'pkexec', 'newgrp', 'gpasswd', 'chsh', 'chfn']
        for line in suid_output.split('\n'):
            binary = os.path.basename(line.strip())
            if binary and binary not in known_suid:
                print(f"  {YELLOW}⚠️  UNUSUAL SUID:{RESET} {line}")
                findings.append({"type": "suid", "path": line, "severity": "medium"})
            elif binary:
                print(f"  {DIM}  ✓ {line}{RESET}")

    # Check /tmp for executables
    print(f"\n  {CYAN}Checking /tmp for executables...{RESET}")
    tmp_output = run_cmd("find /tmp -type f -executable 2>/dev/null")
    if tmp_output:
        for f in tmp_output.split('\n'):
            if f.strip():
                print(f"  {RED}⚡ EXECUTABLE IN /tmp:{RESET} {f}")
                findings.append({"type": "tmp_exec", "path": f, "severity": "high"})
    else:
        print(f"  {GREEN}  ✓ No executables in /tmp{RESET}")

    # World-writable files in sensitive dirs
    print(f"\n  {CYAN}Checking world-writable sensitive paths...{RESET}")
    ww_output = run_cmd("find /etc /usr/bin /usr/sbin -writable 2>/dev/null | head -5")
    if ww_output:
        for f in ww_output.split('\n'):
            if f.strip():
                print(f"  {RED}☠️  WORLD-WRITABLE:{RESET} {f}")
                findings.append({"type": "world_writable", "path": f, "severity": "critical"})
    else:
        print(f"  {GREEN}  ✓ No world-writable sensitive files{RESET}")

    if not findings:
        print(f"  {GREEN}✅ No demonic files detected{RESET}")

    return findings

def exorcise(findings):
    """Generate remediation commands"""
    print_section("EXORCISM COMMANDS 🧿", "⚡")

    if not findings:
        print(f"  {GREEN}Nothing to exorcise — system is clean!{RESET}")
        return

    for f in findings:
        ftype = f.get("type")
        if ftype == "process":
            print(f"  {RED}Kill PID {f['pid']} ({f['name']}):{RESET}")
            print(f"  {BOLD}  $ sudo kill -9 {f['pid']}{RESET}")
        elif ftype == "port":
            print(f"  {RED}Block port {f['port']}:{RESET}")
            print(f"  {BOLD}  $ sudo iptables -A INPUT -p tcp --dport {f['port']} -j DROP{RESET}")
            print(f"  {BOLD}  $ sudo iptables -A OUTPUT -p tcp --dport {f['port']} -j DROP{RESET}")
        elif ftype == "service":
            svc = f['line'].split()[0] if f['line'].split() else "unknown"
            print(f"  {RED}Disable suspicious service:{RESET}")
            print(f"  {BOLD}  $ sudo systemctl stop {svc}{RESET}")
            print(f"  {BOLD}  $ sudo systemctl disable {svc}{RESET}")
        elif ftype == "tmp_exec":
            print(f"  {RED}Remove executable from /tmp:{RESET}")
            print(f"  {BOLD}  $ sudo rm -rf {f['path']}{RESET}")
        elif ftype == "cron":
            print(f"  {RED}Edit/remove suspicious cron:{RESET}")
            print(f"  {BOLD}  $ crontab -e{RESET}")
        elif ftype == "world_writable":
            print(f"  {RED}Fix permissions on {f['path']}:{RESET}")
            print(f"  {BOLD}  $ sudo chmod o-w {f['path']}{RESET}")
        print()

def watch_mode():
    """Live monitoring mode"""
    print_section("👁️  WATCH MODE — LIVE DEMON MONITORING", "👁️")
    print(f"  {CYAN}Monitoring for new demons every 5 seconds...{RESET}")
    print(f"  {DIM}Press Ctrl+C to stop{RESET}\n")

    known_pids = set()

    try:
        while True:
            # Get current processes
            ps_out = run_cmd("ps aux 2>/dev/null")
            current_pids = set()

            for line in ps_out.split('\n'):
                parts = line.split()
                if len(parts) > 1:
                    try:
                        pid = int(parts[1])
                        current_pids.add(pid)
                    except:
                        pass

                # Check for suspicious processes
                line_lower = line.lower()
                for suspect in SUSPICIOUS_PROCESSES:
                    if suspect in line_lower:
                        pid = parts[1] if len(parts) > 1 else "?"
                        print(f"  {RED}{BLINK}⚡ DEMON SPAWNED:{RESET} {BOLD}{suspect}{RESET} (PID: {pid}) @ {datetime.now().strftime('%H:%M:%S')}")

            # New process spawns
            new_pids = current_pids - known_pids
            if known_pids and len(new_pids) > 5:
                print(f"  {YELLOW}⚠️  {len(new_pids)} new processes spawned @ {datetime.now().strftime('%H:%M:%S')}{RESET}")

            known_pids = current_pids

            # Check for new network connections
            net_out = run_cmd("ss -tnp state established 2>/dev/null | wc -l")
            try:
                conn_count = int(net_out.strip())
                if conn_count > 20:
                    print(f"  {YELLOW}⚠️  High connection count: {conn_count} @ {datetime.now().strftime('%H:%M:%S')}{RESET}")
            except:
                pass

            sys.stdout.write(f"\r  {DIM}Last scan: {datetime.now().strftime('%H:%M:%S')} | PIDs tracked: {len(known_pids)}{RESET}  ")
            sys.stdout.flush()
            time.sleep(5)

    except KeyboardInterrupt:
        print(f"\n\n  {MAGENTA}👹 DemonHunter watch mode terminated.{RESET}")

def generate_report(all_findings):
    """Generate JSON report"""
    score = sum(3 if f.get('severity') == 'critical' else 2 if f.get('severity') == 'high' else 1 for f in all_findings)
    level_str, level_key = threat_level(score)

    report = {
        "timestamp": datetime.now().isoformat(),
        "threat_score": score,
        "threat_level": level_key,
        "total_findings": len(all_findings),
        "findings": all_findings,
        "summary": {
            "processes": len([f for f in all_findings if f.get('type') == 'process']),
            "network": len([f for f in all_findings if f.get('type') in ['port', 'dns']]),
            "services": len([f for f in all_findings if f.get('type') in ['service', 'cron']]),
            "files": len([f for f in all_findings if f.get('type') in ['suid', 'tmp_exec', 'world_writable']]),
        }
    }

    with open('/tmp/demonhunter_report.json', 'w') as f:
        json.dump(report, f, indent=2)

    return report

def main():
    print(BANNER)

    parser = argparse.ArgumentParser(
        description="👹 DemonHunter — System Evil Detector",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
MODES:
  --hunt      Full system scan (default)
  --exorcise  Scan + generate kill commands
  --watch     Live monitoring mode
  --report    Output JSON report after scan

EXAMPLES:
  python3 demonhunter.py --hunt
  python3 demonhunter.py --exorcise
  python3 demonhunter.py --watch
  python3 demonhunter.py --hunt --report
        """
    )

    parser.add_argument('--hunt', action='store_true', help='Full system scan')
    parser.add_argument('--exorcise', action='store_true', help='Scan + remediation commands')
    parser.add_argument('--watch', action='store_true', help='Live monitoring mode')
    parser.add_argument('--report', action='store_true', help='Save JSON report')
    parser.add_argument('--quick', action='store_true', help='Quick scan (processes + network only)')

    args = parser.parse_args()

    # Default to --hunt if no args
    if not any([args.hunt, args.exorcise, args.watch]):
        args.hunt = True

    if args.watch:
        watch_mode()
        return

    all_findings = []

    print(f"  {BOLD}🕐 Scan started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{RESET}")
    print(f"  {DIM}Target: localhost | Mode: {'Quick' if args.quick else 'Full'}{RESET}")

    # Run scans
    all_findings += scan_processes()
    all_findings += scan_network()

    if not args.quick:
        all_findings += scan_services()
        all_findings += scan_files()

    # Threat summary
    print_section("THREAT SUMMARY", "📊")
    score = sum(3 if f.get('severity') == 'critical' else 2 if f.get('severity') == 'high' else 1 for f in all_findings)
    level_str, level_key = threat_level(score)

    print(f"  Threat Level : {level_str}")
    print(f"  Threat Score : {BOLD}{score}{RESET}")
    print(f"  Total Demons : {BOLD}{RED if all_findings else GREEN}{len(all_findings)}{RESET}")
    print(f"  ├─ Processes : {len([f for f in all_findings if f.get('type') == 'process'])}")
    print(f"  ├─ Network   : {len([f for f in all_findings if f.get('type') in ['port', 'dns']])}")
    print(f"  ├─ Services  : {len([f for f in all_findings if f.get('type') in ['service', 'cron']])}")
    print(f"  └─ Files     : {len([f for f in all_findings if f.get('type') in ['suid', 'tmp_exec', 'world_writable']])}")

    if args.exorcise:
        exorcise(all_findings)

    if args.report:
        report = generate_report(all_findings)
        print(f"\n  {GREEN}📄 Report saved to: /tmp/demonhunter_report.json{RESET}")
        print(f"  {DIM}Open the Web UI and load the report for visual analysis{RESET}")

    print(f"\n{DIM}{'─'*60}{RESET}")
    print(f"{MAGENTA}{BOLD}  👹 DemonHunter scan complete.{RESET}")
    print(f"{DIM}  Run with --watch for live monitoring | --exorcise for fixes{RESET}\n")

if __name__ == "__main__":
    main()
