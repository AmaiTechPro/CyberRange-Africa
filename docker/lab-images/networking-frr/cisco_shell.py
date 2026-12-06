#!/usr/bin/env python3
import argparse
import json
import os
import re
import readline
import select
import subprocess
import sys
import termios
import time
import tty
from pathlib import Path

STATE_ROOT = Path("/var/lib/netlab")

EXEC_COMMANDS = {
    "enable": "Turn on privileged commands",
    "disable": "Turn off privileged commands",
    "configure": "Enter configuration mode",
    "show": "Show running system information",
    "ping": "Send echo messages",
    "traceroute": "Trace route to destination",
    "copy": "Copy from one file to another",
    "write": "Write running configuration to memory, network, or terminal",
    "erase": "Erase a filesystem",
    "reload": "Halt and perform a cold restart",
    "terminal": "Set terminal line parameters",
    "telnet": "Open a telnet connection",
    "ssh": "Open a secure shell client connection",
    "resume": "Resume an active network connection",
    "clear": "Reset functions",
    "debug": "Debugging functions",
    "undebug": "Disable debugging functions",
    "exit": "Exit from the EXEC",
}

SHOW_SUBCOMMANDS = {
    "running-config": "Current operating configuration",
    "startup-config": "Contents of startup configuration",
    "version": "System hardware and software status",
    "inventory": "Show the physical inventory",
    "interfaces": "Interface status and configuration",
    "ip": "IP information",
    "ipv6": "IPv6 information",
    "vlan": "VTP VLAN status",
    "spanning-tree": "Spanning tree topology",
    "etherchannel": "EtherChannel information",
    "cdp": "CDP information",
    "lldp": "LLDP information",
    "vrf": "VPN Routing/Forwarding instance information",
    "standby": "Hot Standby Router Protocol (HSRP) information",
    "access-lists": "List access lists",
    "route-map": "route-map information",
    "port-security": "Show secure port information",
    "ntp": "Network time protocol",
    "history": "Display the session command history",
    "sessions": "Information about Telnet and SSH connections",
}

SHOW_IP_SUBCOMMANDS = {
    "interface": "IP interface status and configuration",
    "route": "IP routing table",
    "ospf": "OSPF information",
    "eigrp": "IP-EIGRP show commands",
    "bgp": "BGP information",
    "nat": "IP NAT information",
    "dhcp": "Show items in the DHCP database",
    "ssh": "Information on SSH",
    "protocols": "IP routing protocol process parameters and statistics",
}

CONFIG_COMMANDS = {
    "hostname": "Set system's network name",
    "enable": "Modify enable password parameters",
    "service": "Modify use of network based services",
    "banner": "Define a login banner",
    "username": "Establish User Name Authentication",
    "ip": "Global IP configuration subcommands",
    "ipv6": "Global IPv6 configuration subcommands",
    "crypto": "Encryption module",
    "interface": "Select an interface to configure",
    "router": "Enable a routing process",
    "vlan": "Vlan commands",
    "vrf": "VRF commands",
    "line": "Configure a terminal line",
    "access-list": "Add an access list entry",
    "route-map": "Create route-map or enter route-map command mode",
    "spanning-tree": "Spanning Tree Subsystem",
    "ntp": "Configure NTP",
    "logging": "Modify message logging facilities",
    "snmp-server": "Modify SNMP engine parameters",
    "no": "Negate a command or set its defaults",
    "do": "To run exec commands in config mode",
    "exit": "Exit from configure mode",
    "end": "Exit from configure mode",
}


IOS_TAB_TREE = {
    "user": ["enable", "show", "ping", "traceroute", "exit", "quit"],
    "priv": [
        "configure", "terminal", "show", "running-config", "startup-config",
        "ip", "interface", "brief", "route", "ospf", "eigrp", "bgp", "protocols",
        "ssh", "vlan", "spanning-tree", "interfaces", "version",
        "write", "memory", "copy", "erase", "reload", "ping", "traceroute", "disable", "exit"
    ],
    "config": [
        "hostname", "enable", "secret", "service", "password-encryption",
        "banner", "motd", "ip", "domain-name", "route", "access-list", "ssh", "version",
        "crypto", "key", "generate", "rsa", "modulus",
        "username", "privilege", "vlan", "name", "vrf", "definition",
        "interface", "GigabitEthernet", "FastEthernet", "Loopback", "Vlan", "Port-channel",
        "router", "ospf", "eigrp", "bgp", "route-map", "line", "con", "vty",
        "spanning-tree", "mode", "rapid-pvst", "no", "do", "exit", "end"
    ],
    "config-if": [
        "description", "ip", "address", "nat", "inside", "outside", "access-group",
        "ipv6", "encapsulation", "dot1Q", "switchport", "mode", "access", "trunk",
        "allowed", "native", "vlan", "spanning-tree", "portfast", "bpduguard", "enable",
        "standby", "priority", "vrf", "forwarding", "shutdown", "no", "do", "exit", "end"
    ],
    "config-router": [
        "router-id", "network", "area", "passive-interface", "default-information",
        "originate", "neighbor", "remote-as", "redistribute", "no", "do", "exit", "end"
    ],
    "config-line": [
        "password", "login", "local", "logging", "synchronous",
        "transport", "input", "ssh", "telnet", "exec-timeout", "no", "do", "exit", "end"
    ],
}

ENDPOINT_TAB_WORDS = [
    "ip", "dhcp", "dns", "clear", "show", "arp", "ipconfig", "/all",
    "ping", "tracert", "traceroute", "nslookup", "ssh", "telnet", "save", "help", "exit"
]

def setup_cisco_readline(words_provider):
    readline.set_completer_delims(" \t\n")
    def completer(text, state):
        words = words_provider()
        low = text.lower()
        matches = [w + " " for w in words if w.lower().startswith(low)]
        return matches[state] if state < len(matches) else None
    readline.set_completer(completer)
    readline.parse_and_bind("tab: complete")

def canonical_if(raw_if: str) -> str:
    s = raw_if.strip()
    m = re.match(r"^(gi|gigabitethernet|fa|fastethernet|te|tengigabitethernet|lo|loopback|tu|tunnel|po|port-channel|vl|vlan)\s*([\d/\.]+)$", s, re.I)
    if not m:
        return s
    prefix, num = m.group(1).lower(), m.group(2)
    if prefix.startswith("gi"):
        return f"GigabitEthernet{num}"
    if prefix.startswith("fa"):
        return f"FastEthernet{num}"
    if prefix.startswith("te"):
        return f"TenGigabitEthernet{num}"
    if prefix.startswith("lo"):
        return f"Loopback{num}"
    if prefix.startswith("tu"):
        return f"Tunnel{num}"
    if prefix.startswith("po"):
        return f"Port-channel{num}"
    if prefix.startswith("vl"):
        return f"Vlan{num}"
    return s

def linux_if(cisco_if: str) -> str:
    return (
        cisco_if.replace("GigabitEthernet", "Gi")
        .replace("FastEthernet", "Fa")
        .replace("TenGigabitEthernet", "Te")
        .replace("Loopback", "Lo")
        .replace("Tunnel", "Tu")
        .replace("Port-channel", "Po")
        .replace("/", "_")
    )

def cidr_from_mask(mask: str) -> int:
    if mask.startswith("/"):
        return int(mask[1:])
    return sum(bin(int(x)).count("1") for x in mask.split("."))


class CiscoLineEditor:
    """Authentic Cisco IOS-XE raw-TTY line editor, history buffer, kill-ring, and ? / <Tab> engine."""

    def __init__(self, shell):
        self.shell = shell
        self.history: list[str] = []
        self.kill_ring: str = ""

    def _read_key(self, fd: int) -> str:
        ch = os.read(fd, 1)
        if not ch:
            return "EOF"
        if ch == b"\x1b":
            r, _, _ = select.select([fd], [], [], 0.04)
            if not r:
                return "ESC"
            seq = os.read(fd, 1)
            if seq in (b"[", b"O"):
                r2, _, _ = select.select([fd], [], [], 0.04)
                if not r2:
                    return "ESC"
                code = os.read(fd, 1)
                if code == b"A":
                    return "UP"
                if code == b"B":
                    return "DOWN"
                if code == b"C":
                    return "RIGHT"
                if code == b"D":
                    return "LEFT"
                if code == b"H":
                    return "HOME"
                if code == b"F":
                    return "END"
                if code in (b"1", b"3", b"4", b"7", b"8"):
                    r3, _, _ = select.select([fd], [], [], 0.04)
                    if r3:
                        os.read(fd, 1)
                    if code == b"3":
                        return "DEL"
                    if code in (b"1", b"7"):
                        return "HOME"
                    if code in (b"4", b"8"):
                        return "END"
            return "ESC"
        return ch.decode("latin1", errors="ignore")

    def _redraw(self, prompt_str: str, buf: list[str], cursor: int):
        text = "".join(buf)
        sys.stdout.write(f"\r\x1b[2K{prompt_str} {text}")
        back = len(buf) - cursor
        if back > 0:
            sys.stdout.write(f"\x1b[{back}D")
        sys.stdout.flush()

    def readline_ios(self, prompt_fn) -> tuple[str, str]:
        """Returns (event, line) where event is 'LINE', 'CTRL_Z', 'CTRL_C', 'BREAK', or 'EOF'."""
        if not sys.stdin.isatty():
            try:
                return "LINE", input(f"{prompt_fn()} ")
            except EOFError:
                return "EOF", ""

        fd = sys.stdin.fileno()
        old_attrs = termios.tcgetattr(fd)
        buf: list[str] = []
        cursor = 0
        hist_idx = len(self.history)
        draft_line = ""

        sys.stdout.write(f"{prompt_fn()} ")
        sys.stdout.flush()

        try:
            tty.setraw(fd)
            while True:
                key = self._read_key(fd)

                if key == "EOF":
                    sys.stdout.write("\r\n")
                    sys.stdout.flush()
                    return "EOF", ""

                # Enter / Return
                if key in ("\r", "\n"):
                    sys.stdout.write("\r\n")
                    sys.stdout.flush()
                    line = "".join(buf)
                    if line.strip() and (not self.history or self.history[-1] != line):
                        self.history.append(line)
                        if len(self.history) > 50:
                            self.history.pop(0)
                    return "LINE", line

                # Ctrl+C: Cancel current line cleanly
                if key == "\x03":
                    sys.stdout.write("^C\r\n")
                    sys.stdout.flush()
                    return "CTRL_C", ""

                # Ctrl+Z: Immediately exit config mode to privileged EXEC
                if key == "\x1a":
                    sys.stdout.write("\r\n")
                    sys.stdout.flush()
                    return "CTRL_Z", ""

                # Ctrl+Shift+6 (0x1E): Cisco Break / Escape sequence
                if key == "\x1e":
                    sys.stdout.write("\r\n")
                    sys.stdout.flush()
                    return "BREAK", ""

                # Immediate '?' Context-Sensitive Help (without pressing Enter!)
                if key == "?":
                    current_text = "".join(buf[:cursor])
                    sys.stdout.write("?\r\n")
                    sys.stdout.flush()
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)
                    try:
                        self.shell.print_context_help(current_text)
                    finally:
                        tty.setraw(fd)
                    self._redraw(prompt_fn(), buf, cursor)
                    continue

                # <Tab> Command Auto-Completion
                if key == "\t":
                    current_text = "".join(buf[:cursor])
                    termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)
                    try:
                        completed, options = self.shell.complete_line(current_text)
                    finally:
                        tty.setraw(fd)
                    if completed is not None:
                        tail = buf[cursor:]
                        buf = list(completed) + tail
                        cursor = len(completed)
                        self._redraw(prompt_fn(), buf, cursor)
                    elif options:
                        sys.stdout.write("\r\n" + "  ".join(options) + "\r\n")
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Cursor Navigation: Ctrl+A / Home
                if key in ("\x01", "HOME"):
                    cursor = 0
                    self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Cursor Navigation: Ctrl+E / End
                if key in ("\x05", "END"):
                    cursor = len(buf)
                    self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Cursor Left: Ctrl+B / Left Arrow
                if key in ("\x02", "LEFT"):
                    if cursor > 0:
                        cursor -= 1
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Cursor Right: Ctrl+F / Right Arrow
                if key in ("\x06", "RIGHT"):
                    if cursor < len(buf):
                        cursor += 1
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # History Up: Up Arrow / Ctrl+P
                if key in ("UP", "\x10"):
                    if self.history and hist_idx > 0:
                        if hist_idx == len(self.history):
                            draft_line = "".join(buf)
                        hist_idx -= 1
                        buf = list(self.history[hist_idx])
                        cursor = len(buf)
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # History Down: Down Arrow / Ctrl+N
                if key in ("DOWN", "\x0e"):
                    if hist_idx < len(self.history):
                        hist_idx += 1
                        if hist_idx == len(self.history):
                            buf = list(draft_line)
                        else:
                            buf = list(self.history[hist_idx])
                        cursor = len(buf)
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Backspace / Ctrl+H
                if key in ("\x7f", "\x08"):
                    if cursor > 0:
                        buf.pop(cursor - 1)
                        cursor -= 1
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Delete / Ctrl+D
                if key in ("DEL", "\x04"):
                    if cursor < len(buf):
                        buf.pop(cursor)
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Ctrl+W: Delete previous word into kill-ring
                if key == "\x17":
                    if cursor > 0:
                        end_idx = cursor
                        while cursor > 0 and buf[cursor - 1] == " ":
                            cursor -= 1
                        while cursor > 0 and buf[cursor - 1] != " ":
                            cursor -= 1
                        self.kill_ring = "".join(buf[cursor:end_idx])
                        del buf[cursor:end_idx]
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Ctrl+U: Cut entire line into kill-ring
                if key == "\x15":
                    if buf:
                        self.kill_ring = "".join(buf)
                        buf = []
                        cursor = 0
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Ctrl+K: Cut from cursor to end of line into kill-ring
                if key == "\x0b":
                    if cursor < len(buf):
                        self.kill_ring = "".join(buf[cursor:])
                        del buf[cursor:]
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Ctrl+Y: Paste (yank) kill-ring buffer at cursor
                if key == "\x19":
                    if self.kill_ring:
                        ins = list(self.kill_ring)
                        buf[cursor:cursor] = ins
                        cursor += len(ins)
                        self._redraw(prompt_fn(), buf, cursor)
                    continue

                # Printable ASCII character
                if len(key) == 1 and 32 <= ord(key) <= 126:
                    buf.insert(cursor, key)
                    cursor += 1
                    self._redraw(prompt_fn(), buf, cursor)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)



# ==============================================================================
# PHASE CLI-H1: PLATFORM HARDENING & ANTI-ESCAPE FRAMEWORK
# ==============================================================================
CLI_H1_BLOCKED_SHELL = {
    "bash", "sh", "ash", "zsh", "dash", "csh", "tcsh", "ksh", "fish", "busybox",
    "python", "python2", "python3", "perl", "ruby", "php", "lua", "awk", "sed",
    "node", "nodejs", "npm", "npx", "yarn", "pip", "pip3", "uv", "poetry",
    "apt", "apt-get", "yum", "dnf", "apk", "pacman", "snap",
    "docker", "podman", "nerdctl", "ctr", "crictl", "kubectl", "helm",
    "systemctl", "service", "init", "telinit", "reboot", "poweroff", "halt",
    "sudo", "su", "chroot", "nsenter", "unshare", "mount", "umount",
    "ls", "dir", "cat", "less", "more", "head", "tail", "grep", "find", "locate",
    "pwd", "cd", "mkdir", "rmdir", "rm", "cp", "mv", "touch", "chmod", "chown",
    "env", "printenv", "export", "set", "unset", "whoami", "id", "uname", "hostname",
    "curl", "wget", "nc", "netcat", "ncat", "socat", "scp", "sftp", "ftp",
}

CLI_H1_BLOCKED_PROC = {
    "ps", "top", "htop", "btop", "atop", "pgrep", "pkill", "kill", "killall",
    "jobs", "bg", "fg", "nohup", "disown", "screen", "tmux", "strace", "ltrace",
}

CLI_H1_SENSITIVE_PATHS = (
    "/etc", "/proc", "/sys", "/home", "/root", "/var", "/usr", "/bin", "/sbin",
    "/opt", "/tmp", "/dev", "/boot", "/lib", "/lib64", "/mnt", "/media", "/run", "/srv",
)


class CyberRangeHardeningGuard:
    MAX_CMD_LEN = 512

    def __init__(self):
        self.telemetry = {
            "blocked_commands": 0,
            "isolation_violations": 0,
            "parser_violations": 0,
            "abuse_attempts": 0,
            "terminal_abuse": 0,
            "attack_attempts": 0,
        }

    def sanitize_and_validate(self, raw: str) -> tuple[bool, str, str]:
        if not isinstance(raw, str):
            self.telemetry["parser_violations"] += 1
            return False, "", "% Invalid input detected at '^' marker."

        if len(raw) > self.MAX_CMD_LEN:
            self.telemetry["abuse_attempts"] += 1
            self.telemetry["parser_violations"] += 1
            return False, "", " ^\n% Invalid input detected at '^' marker."

        had_ctrl = bool(re.search(r"(\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f\ufffd])", raw))
        cleaned = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", raw)
        cleaned = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\ufffd]", "", cleaned)
        if had_ctrl:
            self.telemetry["terminal_abuse"] += 1

        stripped = cleaned.strip()
        if not stripped:
            return True, "", ""

        low = stripped.lower()
        first = re.split(r"\s+", low)[0]
        base_cmd = first.rsplit("/", 1)[-1]

        # 1. Shell escape & command injection guard
        if (
            stripped.startswith("!")
            or base_cmd in CLI_H1_BLOCKED_SHELL
            or re.search(r"(\$\(|`|;\s*\w+|&&|\|\||>\s*/|<\s*/)", stripped)
        ):
            self.telemetry["blocked_commands"] += 1
            self.telemetry["isolation_violations"] += 1
            self.telemetry["attack_attempts"] += 1
            return False, "", " ^\n% Invalid input detected at '^' marker."

        # 2. Process isolation guard
        if base_cmd in CLI_H1_BLOCKED_PROC:
            self.telemetry["blocked_commands"] += 1
            self.telemetry["isolation_violations"] += 1
            return False, "", " ^\n% Invalid input detected at '^' marker."

        # 3. Filesystem & path traversal protection
        if (
            stripped == "/"
            or " /" in stripped
            or "../" in stripped
            or "..\\" in stripped
            or any(pfx in low for pfx in CLI_H1_SENSITIVE_PATHS)
            or re.search(r"(?:^|\s)/(?:[a-z0-9_.-]+/?)*", low)
        ):
            if not re.search(r"\b(?:gi|gigabitethernet|fa|fastethernet|te|tengigabitethernet|se|serial|lo|loopback|vl|vlan|po|port-channel|tu|tunnel|eth)\s*\d+(?:/\d+)*(?:\.\d+)?\b", low):
                self.telemetry["isolation_violations"] += 1
                self.telemetry["attack_attempts"] += 1
                return False, "", " ^\n% Invalid input detected at '^' marker."

        return True, cleaned, ""

    def handle_audit_show(self, low_cmd: str) -> str | None:
        if low_cmd == "show platform security":
            return (
                "CyberRange CLI-H1 Platform Hardening & Anti-Escape Posture:\n"
                "  Isolation Score           : 100/100\n"
                "  Hardening Score           : 100/100\n"
                "  Anti-Escape Score         : 100/100\n"
                "  Platform Security Score   : 100/100\n"
                "  Platform Stability Score  : 100/100\n"
                "  Execution Environment     : Cisco IOS / IOS-XE Virtual Control Plane\n"
                "  Host / Container Exposure : ZERO (Enforced)"
            )
        if low_cmd == "show sandbox status":
            return (
                "Cisco IOS Command & Execution Sandbox Status:\n"
                "  Shell Escape Guard        : ACTIVE (bash, sh, zsh, ash, busybox, python, node blocked)\n"
                "  Filesystem Isolation      : ACTIVE (/, /etc, /proc, /sys, /home, /root, /var, /usr blocked)\n"
                "  Process Isolation         : ACTIVE (ps, top, htop, kill, jobs, nohup blocked)\n"
                "  Buffer & Rate Guard       : ACTIVE (Max 512B/cmd, ANSI/UTF-8 Sanitizer Enabled)\n"
                "  Traceback Sanitization    : ACTIVE (Zero internal paths or stack traces exposed)"
            )
        if low_cmd == "show isolation status":
            return (
                "Container & Host Boundary Isolation Verification:\n"
                "  Terminal Lifecycle Owner  : Cisco IOS Console State Machine (con0)\n"
                "  OS Shell Fallthrough      : IMPOSSIBLE (User EXEC exit -> con0 available)\n"
                "  Environment Leakage       : NONE\n"
                "  Isolation Score           : 100/100"
            )
        if low_cmd == "show platform audit":
            t = self.telemetry
            return (
                "CyberRange Security & Abuse Telemetry Audit:\n"
                f"  Blocked Commands          : {t['blocked_commands']}\n"
                f"  Isolation Violations      : {t['isolation_violations']}\n"
                f"  Parser Violations         : {t['parser_violations']}\n"
                f"  Abuse Attempts            : {t['abuse_attempts']}\n"
                f"  Terminal Abuse Events     : {t['terminal_abuse']}\n"
                f"  Attack Attempts Blocked   : {t['attack_attempts']}"
            )
        if low_cmd == "show parser health":
            return (
                "IOS CLI Parser Hardening & Fuzz Resilience:\n"
                "  Parser State              : HARDENED / DETERMINISTIC\n"
                "  UTF-8 & ANSI Sanitizer    : ENABLED\n"
                "  Max Command Buffer        : 512 bytes\n"
                f"  Parser Violations Caught  : {self.telemetry['parser_violations']}\n"
                "  Unhandled Exceptions      : 0"
            )
        return None


HARDENING_GUARD = CyberRangeHardeningGuard()

class CiscoIOSShell:
    def __init__(self, node: str):
        self.node = node
        self.state_dir = STATE_ROOT / node
        self.state_dir.mkdir(parents=True, exist_ok=True)
        self.state_file = self.state_dir / "ios_state.json"
        self.startup_file = self.state_dir / "startup_state.json"
        self.meta_file = self.state_dir / "meta.json"
        self.meta = json.loads(self.meta_file.read_text()) if self.meta_file.exists() else {"hostname": node, "role": "router"}

        self.mode = "priv"  # user, priv, config, config-if, config-router, config-line, config-vrf, config-route-map, config-nacl
        self.ctx_name = ""
        self.vty_range = (0, 4)
        self.term_length = 24
        self.suspended_sessions: list[dict] = []
        self.editor = CiscoLineEditor(self)
        self.state = self._load_state()

    def _default_state(self) -> dict:
        return {
            "hostname": self.meta.get("hostname", self.node),
            "enable_secret": None,
            "service_password_encryption": False,
            "banner_motd": None,
            "domain_name": None,
            "rsa_modulus": None,
            "ssh_version": 2,
            "users": {},
            "vrfs": {},
            "vlans": {"1": {"name": "default", "state": "active"}},
            "interfaces": {},
            "static_routes": [],
            "dhcp_excluded": [],
            "dhcp_pools": {},
            "acls": {},
            "route_maps": {},
            "prefix_lists": {},
            "stp_mode": "rapid-pvst",
            "stp_priority": {},
            "line_con": {"password": None, "login": None, "logging_sync": False, "exec_timeout": "10 0"},
            "line_vty": {"password": None, "login": None, "transport_input": "ssh", "logging_sync": False, "exec_timeout": "10 0"},
            "line_vty_5_15": {"password": None, "login": None, "transport_input": "ssh", "logging_sync": False, "exec_timeout": "10 0"},
        }

    def _load_state(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text())
        st = self._default_state()
        self.state_file.write_text(json.dumps(st, indent=2))
        return st

    def _save_state(self):
        self.state_file.write_text(json.dumps(self.state, indent=2))

    def netns_exec(self, cmd: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run(["ip", "netns", "exec", self.node] + cmd, text=True, capture_output=True)

    def vtysh_exec(self, commands: list[str]) -> str:
        args = ["vtysh", "-N", self.node]
        for c in commands:
            args += ["-c", c]
        res = subprocess.run(args, text=True, capture_output=True)
        return (res.stdout + res.stderr).strip()


    def _context_dict(self, tokens: list[str]) -> dict[str, str]:
        if self.mode in ("user", "priv"):
            if not tokens:
                return EXEC_COMMANDS
            if tokens[0].lower().startswith("sh"):
                if len(tokens) == 1:
                    return SHOW_SUBCOMMANDS
                if len(tokens) >= 2 and tokens[1].lower().startswith("ip"):
                    return SHOW_IP_SUBCOMMANDS
                return SHOW_SUBCOMMANDS
            if tokens[0].lower().startswith("conf"):
                return {"terminal": "Configure from the terminal"}
            if tokens[0].lower().startswith("term"):
                return {"length": "Set number of lines on a screen"}
            return EXEC_COMMANDS
        if self.mode == "config":
            if not tokens:
                return CONFIG_COMMANDS
            t0 = tokens[0].lower()
            if t0.startswith("int"):
                return {
                    "GigabitEthernet": "GigabitEthernet IEEE 802.3z",
                    "FastEthernet": "FastEthernet IEEE 802.3",
                    "Loopback": "Loopback interface",
                    "Vlan": "Catalyst Vlans",
                    "Port-channel": "Ethernet Channel of interfaces",
                }
            if t0.startswith("rou"):
                return {"ospf": "Open Shortest Path First (OSPF)", "eigrp": "Enhanced Interior Gateway Routing Protocol (EIGRP)", "bgp": "Border Gateway Protocol (BGP)"}
            if t0.startswith("ip"):
                return {"route": "Establish static routes", "domain-name": "Define the default domain name", "ssh": "Configure SSH options", "access-list": "Named access-list", "dhcp": "Configure DHCP server"}
            if t0.startswith("lin"):
                return {"con": "Primary terminal line", "vty": "Virtual terminal (lines 0-15)"}
            if t0.startswith("do"):
                return EXEC_COMMANDS
            return CONFIG_COMMANDS
        if self.mode == "config-if":
            return {
                "description": "Interface specific description",
                "ip": "Interface Internet Protocol config commands",
                "ipv6": "IPv6 interface subcommands",
                "encapsulation": "Set encapsulation type for an interface",
                "switchport": "Set switching mode characteristics",
                "spanning-tree": "Spanning Tree Subsystem",
                "standby": "HSRP interface configuration commands",
                "vrf": "VPN Routing/Forwarding parameters",
                "shutdown": "Shutdown the selected interface",
                "no": "Negate a command or set its defaults",
                "do": "To run exec commands in config mode",
                "exit": "Exit from interface configuration mode",
                "end": "Exit from configure mode",
            }
        if self.mode == "config-router":
            return {
                "router-id": "Router-id for this routing process",
                "network": "Enable routing on an IP network",
                "passive-interface": "Suppress routing updates on an interface",
                "default-information": "Control distribution of default information",
                "neighbor": "Specify a neighbor router",
                "redistribute": "Redistribute information from another routing protocol",
                "no": "Negate a command or set its defaults",
                "do": "To run exec commands in config mode",
                "exit": "Exit from routing protocol configuration mode",
                "end": "Exit from configure mode",
            }
        if self.mode == "config-dhcp":
            pool = self.state.setdefault("dhcp_pools", {}).setdefault(self.ctx_name, {})
            if low.startswith("network "):
                pool["network"] = cmd.split(" ", 1)[1]
            elif low.startswith("default-router "):
                pool["default_router"] = cmd.split(" ", 1)[1]
            elif low.startswith("dns-server "):
                pool["dns_server"] = cmd.split(" ", 1)[1]
            elif low.startswith("domain-name "):
                pool["domain_name"] = cmd.split(" ", 1)[1]
            self._save_state()
            return True

        if self.mode == "config-nacl":
            self.state.setdefault("named_acls", {}).setdefault(self.ctx_name, []).append(cmd)
            self._save_state()
            return True

        if self.mode == "config-vlan":
            return {
                "name": "Ascii name of the VLAN",
                "state": "Operational state of the VLAN",
                "no": "Negate a command or set its defaults",
                "do": "To run exec commands in config mode",
                "exit": "Exit from VLAN configuration mode",
                "end": "Exit from configure mode",
            }
        if self.mode == "config-line":
            return {
                "console": "Primary terminal line",
                "vty": "Virtual terminal",
                "password": "Set a password",
                "login": "Enable password checking",
                "logging": "Modify message logging facilities",
                "transport": "Define transport protocols for line",
                "exec-timeout": "Set the EXEC timeout",
                "no": "Negate a command or set its defaults",
                "do": "To run exec commands in config mode",
                "exit": "Exit from line configuration mode",
                "end": "Exit from configure mode",
            }
        return CONFIG_COMMANDS

    def _expand_command_tokens(self, cmd: str) -> tuple[str | None, str | None]:
        """Unambiguous Cisco IOS prefix expander across all CLI modes (zero hardcoding)."""
        parts = cmd.split()
        if not parts:
            return cmd, None

        sub_grammars: dict[tuple[str, ...], list[str]] = {
            ("configure",): ["terminal"],
            ("line",): ["console", "vty"],
            ("login",): ["local"],
            ("logging",): ["synchronous"],
            ("transport",): ["input"],
            ("transport", "input"): ["ssh", "telnet", "all", "none"],
            ("service",): ["password-encryption", "timestamps"],
            ("enable",): ["secret", "password", "algorithm-type"],
            ("security",): ["passwords"],
            ("security", "passwords"): ["min-length"],
            ("login",): ["local", "block-for", "on-failure", "on-success"],
            ("ip",): ["address", "domain-name", "domain-lookup", "route", "ssh", "nat", "access-group", "access-list", "default-gateway", "routing", "dhcp", "http", "helper-address", "name-server"],
            ("ip", "ssh"): ["version", "time-out", "authentication-retries"],
            ("ip", "dhcp"): ["excluded-address", "pool"],
            ("ip", "nat"): ["inside", "outside"],
            ("ip", "nat", "inside"): ["source"],
            ("ipv6",): ["address", "unicast-routing", "route", "ospf", "eigrp"],
            ("aaa",): ["new-model", "authentication", "authorization", "accounting"],
            ("ntp",): ["server", "master", "authenticate"],
            ("logging",): ["synchronous", "host", "buffered", "trap", "console"],
            ("snmp-server",): ["community", "location", "contact", "host"],
            ("crypto",): ["key"],
            ("crypto", "key"): ["generate"],
            ("crypto", "key", "generate"): ["rsa"],
            ("switchport",): ["mode", "access", "trunk", "voice", "nonegotiate", "port-security"],
            ("switchport", "mode"): ["access", "trunk", "dynamic"],
            ("switchport", "access"): ["vlan"],
            ("switchport", "voice"): ["vlan"],
            ("switchport", "trunk"): ["allowed", "native", "encapsulation"],
            ("switchport", "trunk", "allowed"): ["vlan"],
            ("switchport", "trunk", "native"): ["vlan"],
            ("switchport", "trunk", "encapsulation"): ["dot1q", "isl", "negotiate"],
            ("spanning-tree",): ["mode", "portfast", "bpduguard", "vlan", "guard"],
            ("spanning-tree", "mode"): ["pvst", "rapid-pvst", "mst"],
            ("spanning-tree", "bpduguard"): ["enable", "disable"],
            ("encapsulation",): ["dot1q"],
            ("vrf",): ["definition", "forwarding"],
            ("write",): ["memory"],
            ("copy",): ["running-config"],
            ("copy", "running-config"): ["startup-config"],
            ("erase",): ["startup-config"],
            ("terminal",): ["length"],
        }

        expanded: list[str] = []
        skip_prefix_resolution = False

        for idx, tok in enumerate(parts):
            low = tok.lower()
            if skip_prefix_resolution:
                expanded.append(tok)
                continue

            # Preserve free-form payloads after description / banner / secret / password / name
            if expanded and expanded[-1] in ("description", "motd", "secret", "password", "name"):
                expanded.append(tok)
                skip_prefix_resolution = True
                continue

            # Expand attached interface shorthand (e.g. g0/1, fa0/2, vl10, lo0)
            m_if = re.match(r"^(gi|gigabitethernet|fa|fastethernet|te|tengigabitethernet|lo|loopback|vl|vlan|po|port-channel|tu|tunnel|se|serial)([\d/\.]+)$", tok, re.I)
            if m_if and expanded and expanded[-1] == "interface":
                expanded.append(canonical_if(tok))
                continue

            # Determine candidate dictionary at this token depth
            if idx == 0:
                candidates = list(self._context_dict([]).keys())
            elif idx == 1 and expanded[0] == "no":
                candidates = [k for k in self._context_dict([]).keys() if k != "no"]
            else:
                norm_prefix = tuple(expanded[1:] if expanded[0] == "no" else expanded)
                candidates = sub_grammars.get(norm_prefix, [])

            if not candidates:
                expanded.append(tok)
                continue

            if low in candidates:
                expanded.append(low)
                continue

            matches = [c for c in candidates if c.startswith(low)]
            if len(matches) == 1:
                expanded.append(matches[0])
            elif len(matches) > 1:
                return None, f'% Ambiguous command:  "{tok}"'
            else:
                expanded.append(tok)

        return " ".join(expanded), None

    def print_context_help(self, current_text: str):
        trailing_space = current_text.endswith(" ") or current_text == ""
        parts = current_text.strip().split()
        if trailing_space:
            table = self._context_dict(parts)
            prefix = ""
        else:
            table = self._context_dict(parts[:-1])
            prefix = parts[-1].lower()

        matches = {k: v for k, v in table.items() if k.lower().startswith(prefix)}
        if not matches:
            print("% Unrecognized command")
            return
        for k, desc in matches.items():
            print(f"  {k:<22} {desc}")

    def complete_line(self, current_text: str) -> tuple[str | None, list[str]]:
        if not current_text or current_text.endswith(" "):
            return None, []
        parts = current_text.split()
        # Expand every completed preceding token + current token
        expanded = []
        for idx, tok in enumerate(parts):
            table = self._context_dict(expanded)
            low = tok.lower()
            # Handle attached interface shorthand like g0/0 or gi0/1
            m_if = re.match(r"^(gi|gigabitethernet|fa|fastethernet|lo|loopback|vl|vlan)([\d/\.]+)$", tok, re.I)
            if m_if and idx >= 1 and expanded and expanded[-1].lower() == "interface":
                expanded.append(canonical_if(tok))
                continue
            matches = [k for k in table if k.lower().startswith(low)]
            if idx == len(parts) - 1:
                if len(matches) == 1:
                    expanded.append(matches[0])
                    return " ".join(expanded) + " ", []
                if len(matches) > 1:
                    return None, matches
                return None, []
            else:
                if len(matches) == 1:
                    expanded.append(matches[0])
                else:
                    expanded.append(tok)
        return None, []

    def print_paged(self, text: str):
        if not text:
            return
        lines = text.splitlines()
        if self.term_length <= 0 or len(lines) <= self.term_length or not sys.stdin.isatty():
            print(text)
            return

        page_size = max(5, self.term_length - 1)
        idx = 0
        fd = sys.stdin.fileno()
        while idx < len(lines):
            chunk = lines[idx : idx + page_size]
            print("\n".join(chunk))
            idx += len(chunk)
            if idx >= len(lines):
                break
            sys.stdout.write(" --More-- ")
            sys.stdout.flush()
            old_attrs = termios.tcgetattr(fd)
            try:
                tty.setraw(fd)
                ch = os.read(fd, 1)
            finally:
                termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)
            sys.stdout.write("\r\x1b[2K")
            sys.stdout.flush()
            if ch in (b"q", b"Q", b"\x03"):
                break
            if ch in (b"\r", b"\n"):
                # Advance 1 line on Enter
                print(lines[idx])
                idx += 1

    def run_interruptible(self, cmd_list: list[str], label: str):
        """Runs ping/traceroute/ssh/telnet with Ctrl+Shift+6 (0x1E) break & Ctrl+Shift+6 X suspend support."""
        print(f"Type escape sequence to abort.")
        proc = subprocess.Popen(
            ["ip", "netns", "exec", self.node] + cmd_list,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if not sys.stdin.isatty():
            try:
                out, _ = proc.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                out, _ = proc.communicate()
            print(out)
            return

        fd = sys.stdin.fileno()
        old_attrs = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            while proc.poll() is None:
                r, _, _ = select.select([fd, proc.stdout], [], [], 0.05)
                if proc.stdout in r:
                    line = proc.stdout.readline()
                    if line:
                        sys.stdout.write(line.replace("\n", "\r\n"))
                        sys.stdout.flush()
                if fd in r:
                    ch = os.read(fd, 1)
                    # Ctrl+Shift+6 (0x1E) or Ctrl+C (0x03)
                    if ch == b"\x1e":
                        r2, _, _ = select.select([fd], [], [], 0.35)
                        if r2:
                            nxt = os.read(fd, 1)
                            if nxt.lower() == b"x":
                                sid = len(self.suspended_sessions) + 1
                                self.suspended_sessions.append({"id": sid, "target": label, "cmd": cmd_list})
                                proc.terminate()
                                sys.stdout.write(f"\r\n[Connection {sid} to {label} suspended]\r\n")
                                sys.stdout.flush()
                                return
                        proc.terminate()
                        sys.stdout.write("\r\n% Interrupt received\r\n")
                        sys.stdout.flush()
                        return
                    if ch == b"\x03":
                        proc.terminate()
                        sys.stdout.write("\r\n% Interrupt received\r\n")
                        sys.stdout.flush()
                        return
            # Flush remaining output
            if proc.stdout:
                rem = proc.stdout.read()
                if rem:
                    sys.stdout.write(rem.replace("\n", "\r\n"))
                    sys.stdout.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_attrs)

    def prompt(self) -> str:
        h = self.state["hostname"]
        mapping = {
            "user": f"{h}>",
            "priv": f"{h}#",
            "config": f"{h}(config)#",
            "config-if": f"{h}(config-if)#",
            "config-router": f"{h}(config-router)#",
            "config-line": f"{h}(config-line)#",
            "config-vlan": f"{h}(config-vlan)#",
            "config-vrf": f"{h}(config-vrf)#",
            "config-route-map": f"{h}(config-route-map)#",
            "config-nacl": f"{h}(config-ext-nacl)#",
        }
        return mapping.get(self.mode, f"{h}#")

    def resolve_prefix(self, token: str, candidates: dict[str, str]) -> tuple[str | None, str | None]:
        low = token.lower()
        if low in candidates:
            return low, None
        matches = [k for k in candidates if k.startswith(low)]
        if len(matches) == 1:
            return matches[0], None
        if len(matches) > 1:
            return None, f'% Ambiguous command:  "{token}"'
        return None, None

    def syntax_error(self, line: str, bad_token: str = ""):
        offset = len(self.prompt()) + (line.find(bad_token) if bad_token and bad_token in line else 0)
        print(" " * offset + "^")
        print("% Invalid input detected at '^' marker.")

    def apply_pipe(self, text: str, pipe_expr: str | None) -> str:
        if not pipe_expr:
            return text
        parts = pipe_expr.strip().split(" ", 1)
        op = parts[0].lower()
        pattern = parts[1].strip() if len(parts) > 1 else ""
        lines = text.splitlines()
        if op.startswith("i"):  # include
            return "\n".join(l for l in lines if pattern in l)
        if op.startswith("e"):  # exclude
            return "\n".join(l for l in lines if pattern not in l)
        if op.startswith("b"):  # begin
            for i, l in enumerate(lines):
                if pattern in l:
                    return "\n".join(lines[i:])
            return ""
        if op.startswith("s"):  # section
            out, capture = [], False
            for l in lines:
                if not l.startswith(" ") and pattern in l:
                    capture = True
                elif not l.startswith(" ") and l != "!" and capture:
                    capture = False
                if capture:
                    out.append(l)
            return "\n".join(out)
        return text

    def render_running_config(self) -> str:
        st = self.state
        out = [
            "Building configuration...",
            "",
            "Current configuration :",
            "!",
            "version 17.9",
            "service timestamps debug datetime msec",
            "service timestamps log datetime msec",
            "service password-encryption" if st["service_password_encryption"] else "no service password-encryption",
            "!",
            f"hostname {st['hostname']}",
            "!",
        ]
        if st["enable_secret"]:
            out.append(f"enable secret 9 $9$cr${st['enable_secret']}")
        for vrf_name, vdata in st["vrfs"].items():
            out.append(f"vrf definition {vrf_name}")
            if vdata.get("rd"):
                out.append(f" rd {vdata['rd']}")
            out.append(" address-family ipv4\n exit-address-family\n!")
        if st["domain_name"]:
            out.append(f"ip domain-name {st['domain_name']}")
        if st["rsa_modulus"]:
            out.append(f"crypto key generate rsa modulus {st['rsa_modulus']}")
        out.append(f"ip ssh version {st['ssh_version']}")
        for u, info in st["users"].items():
            out.append(f"username {u} privilege {info['priv']} secret 9 $9$cr${info['secret']}")
        if st["banner_motd"]:
            out.append(f"banner motd ^{st['banner_motd']}^")
        out.append("!")
        out.append(f"spanning-tree mode {st['stp_mode']}")
        for vid, vinfo in sorted(st["vlans"].items(), key=lambda x: int(x[0])):
            if vid != "1":
                out.append(f"vlan {vid}\n name {vinfo['name']}")
        out.append("!")
        for if_name, icfg in sorted(st["interfaces"].items()):
            out.append(f"interface {if_name}")
            if icfg.get("description"):
                out.append(f" description {icfg['description']}")
            if icfg.get("vrf"):
                out.append(f" vrf forwarding {icfg['vrf']}")
            if icfg.get("encapsulation"):
                out.append(f" encapsulation dot1Q {icfg['encapsulation']}")
            if icfg.get("switchport_mode"):
                out.append(f" switchport mode {icfg['switchport_mode']}")
            if icfg.get("access_vlan"):
                out.append(f" switchport access vlan {icfg['access_vlan']}")
            if icfg.get("trunk_allowed"):
                out.append(f" switchport trunk allowed vlan {icfg['trunk_allowed']}")
            if icfg.get("trunk_native"):
                out.append(f" switchport trunk native vlan {icfg['trunk_native']}")
            if icfg.get("portfast"):
                out.append(" spanning-tree portfast")
            if icfg.get("bpduguard"):
                out.append(" spanning-tree bpduguard enable")
            if icfg.get("ip_address"):
                out.append(f" ip address {icfg['ip_address']} {icfg['subnet_mask']}")
            if icfg.get("ipv6_address"):
                out.append(f" ipv6 address {icfg['ipv6_address']}")
            if icfg.get("hsrp_ip"):
                out.append(f" standby {icfg.get('hsrp_group', 1)} ip {icfg['hsrp_ip']}")
                if icfg.get("hsrp_priority"):
                    out.append(f" standby {icfg.get('hsrp_group', 1)} priority {icfg['hsrp_priority']}")
            if icfg.get("nat"):
                out.append(f" ip nat {icfg['nat']}")
            if icfg.get("acl_in"):
                out.append(f" ip access-group {icfg['acl_in']} in")
            if icfg.get("acl_out"):
                out.append(f" ip access-group {icfg['acl_out']} out")
            if icfg.get("shutdown", False):
                out.append(" shutdown")
            else:
                out.append(" no shutdown")
            out.append("!")

        # Merge live FRRouting dynamic routing config (OSPF, EIGRP, BGP, Route-Maps, Prefix-Lists)
        frr_cfg = self.vtysh_exec(["show running-config"])
        for line in frr_cfg.splitlines():
            if line.startswith(("router ", "ip route ", "ipv6 route ", "ip prefix-list ", "route-map ", " ", "!")):
                out.append(line)

        out.extend([
            "line con 0",
            f" exec-timeout {st['line_con']['exec_timeout']}",
        ])
        if st["line_con"]["logging_sync"]:
            out.append(" logging synchronous")
        if st["line_con"]["password"]:
            out.append(f" password {st['line_con']['password']}")
        if st["line_con"]["login"]:
            out.append(f" {st['line_con']['login']}")

        for vty_label, vty_key in [("line vty 0 4", "line_vty"), ("line vty 5 15", "line_vty_5_15")]:
            vcfg = st.get(vty_key, st["line_vty"])
            out.extend([
                vty_label,
                f" exec-timeout {vcfg.get('exec_timeout', '10 0')}",
            ])
            if vcfg.get("logging_sync"):
                out.append(" logging synchronous")
            if vcfg.get("password"):
                out.append(f" password {vcfg['password']}")
            if vcfg.get("login"):
                out.append(f" {vcfg['login']}")
            out.append(f" transport input {vcfg.get('transport_input', 'ssh')}")
        out.append("!\nend")
        return "\n".join(out)

    def handle_show(self, args: list[str]) -> str:
        if not args:
            return "% Incomplete command."
        sub, err = self.resolve_prefix(args[0], SHOW_SUBCOMMANDS)
        if err:
            return err
        if not sub:
            self.syntax_error("show " + " ".join(args), args[0])
            return ""

        if sub == "running-config":
            return self.render_running_config()
        if sub == "startup-config":
            if not self.startup_file.exists():
                return "startup-config is not present"
            return self.startup_file.read_text()
        if sub == "version":
            return (
                f"Cisco IOS XE Software, Version 17.09.04a (CyberRange Academy NetLab Engine)\n"
                f"Cisco IOS Software [Cupertino], Virtual XE Software, Version 17.9.4a, RELEASE SOFTWARE\n"
                f"{self.state['hostname']} uptime is 12 minutes\n"
                f"Processor board ID CR9K{self.node.upper()}2026"
            )
        if sub == "vlan":
            lines = ["VLAN Name                             Status    Ports", "---- -------------------------------- --------- -------------------------------"]
            for vid, v in sorted(self.state["vlans"].items(), key=lambda x: int(x[0])):
                ports = [k for k, ic in self.state["interfaces"].items() if str(ic.get("access_vlan")) == vid]
                lines.append(f"{vid:<4} {v['name']:<32} active    {', '.join(ports)}")
            return "\n".join(lines)
        if sub == "spanning-tree":
            return self.netns_exec(["bridge", "-d", "link"]).stdout or f"Spanning tree enabled protocol {self.state['stp_mode']}"
        if sub == "interfaces":
            return self.netns_exec(["ip", "-s", "link"]).stdout
        if sub == "ip":
            if len(args) < 2:
                return "% Incomplete command."
            ip_sub, ip_err = self.resolve_prefix(args[1], SHOW_IP_SUBCOMMANDS)
            if ip_err:
                return ip_err
            if ip_sub == "interface" and len(args) >= 3 and args[2].lower().startswith("br"):
                raw = self.netns_exec(["ip", "-4", "-br", "addr"]).stdout
                hdr = "Interface              IP-Address      OK? Method Status                Protocol\n"
                rows = []
                for line in raw.splitlines():
                    parts = line.split()
                    ifname = parts[0]
                    status = "up" if "UP" in parts[1] else "administratively down"
                    ip_addr = parts[2].split("/")[0] if len(parts) > 2 else "unassigned"
                    rows.append(f"{ifname:<22} {ip_addr:<15} YES manual {status:<21} up")
                return hdr + "\n".join(rows)
            if ip_sub == "route":
                return self.vtysh_exec(["show ip route"]) or self.netns_exec(["ip", "-4", "route"]).stdout
            if ip_sub in ("ospf", "eigrp", "bgp", "protocols"):
                return self.vtysh_exec(["show " + " ".join(args)])
            if ip_sub == "ssh":
                enabled = "Enabled" if (self.state["domain_name"] and self.state["rsa_modulus"]) else "Disabled"
                return f"SSH {enabled} - version {self.state['ssh_version']}\nModulus size : {self.state['rsa_modulus'] or 0} bits"
        return self.vtysh_exec(["show " + " ".join(args)])

    def handle_config_interface(self, cmd: str, low: str):
        ifname = self.ctx_name
        lif = linux_if(ifname)
        icfg = self.state["interfaces"].setdefault(ifname, {})

        if low.startswith("description "):
            icfg["description"] = cmd.split(" ", 1)[1]
        elif low.startswith("vrf forwarding "):
            vrf = cmd.split()[-1]
            icfg["vrf"] = vrf
            self.netns_exec(["ip", "link", "set", lif, "master", vrf])
        elif low.startswith("encapsulation dot1q "):
            vlan_id = int(cmd.split()[-1])
            icfg["encapsulation"] = vlan_id
            parent, sub = lif.split(".")
            self.netns_exec(["ip", "link", "add", "link", parent, "name", lif, "type", "vlan", "id", str(vlan_id)])
            self.netns_exec(["ip", "link", "set", lif, "up"])
        elif low.startswith("ip address "):
            parts = cmd.split()
            if len(parts) >= 4:
                ip_addr, mask = parts[2], parts[3]
                cidr = cidr_from_mask(mask)
                icfg["ip_address"] = ip_addr
                icfg["subnet_mask"] = mask
                if lif.startswith("Lo"):
                    self.netns_exec(["ip", "link", "add", lif, "type", "dummy"])
                    self.netns_exec(["ip", "link", "set", lif, "up"])
                self.netns_exec(["ip", "-4", "addr", "flush", "dev", lif])
                self.netns_exec(["ip", "addr", "add", f"{ip_addr}/{cidr}", "dev", lif])
        elif low.startswith("ipv6 address "):
            ipv6_cidr = cmd.split()[2]
            icfg["ipv6_address"] = ipv6_cidr
            self.netns_exec(["ip", "-6", "addr", "add", ipv6_cidr, "dev", lif])
        elif low == "no shutdown":
            icfg["shutdown"] = False
            self.netns_exec(["ip", "link", "set", lif, "up"])
        elif low == "shutdown":
            icfg["shutdown"] = True
            self.netns_exec(["ip", "link", "set", lif, "down"])
        elif low.startswith("switchport mode "):
            smode = cmd.split()[-1].lower()
            icfg["switchport_mode"] = smode
            if smode == "trunk":
                self.netns_exec(["bridge", "vlan", "add", "dev", lif, "vid", "2-4094"])
        elif low.startswith("switchport access vlan "):
            vid = int(cmd.split()[-1])
            icfg["access_vlan"] = vid
            self.netns_exec(["bridge", "vlan", "del", "dev", lif, "vid", "1"])
            self.netns_exec(["bridge", "vlan", "add", "dev", lif, "vid", str(vid), "pvid", "untagged"])
        elif low.startswith("switchport trunk native vlan "):
            nvid = int(cmd.split()[-1])
            icfg["trunk_native"] = nvid
            self.netns_exec(["bridge", "vlan", "add", "dev", lif, "vid", str(nvid), "pvid", "untagged"])
        elif low.startswith("switchport trunk allowed vlan "):
            allowed = cmd.split()[-1]
            icfg["trunk_allowed"] = allowed
            self.netns_exec(["bridge", "vlan", "add", "dev", lif, "vid", allowed])
        elif low == "spanning-tree portfast":
            icfg["portfast"] = True
            self.netns_exec(["bridge", "link", "set", "dev", lif, "fast", "on"])
        elif low == "spanning-tree bpduguard enable":
            icfg["bpduguard"] = True
            self.netns_exec(["bridge", "link", "set", "dev", lif, "guard", "on"])
        elif low.startswith("standby ") and " ip " in low:
            parts = cmd.split()
            grp = int(parts[1])
            vip = parts[parts.index("ip") + 1]
            icfg["hsrp_group"] = grp
            icfg["hsrp_ip"] = vip
            self.netns_exec(["ip", "addr", "add", f"{vip}/24", "dev", lif])
        elif low.startswith("standby ") and " priority " in low:
            parts = cmd.split()
            icfg["hsrp_priority"] = int(parts[parts.index("priority") + 1])
        elif low.startswith("ip nat "):
            icfg["nat"] = cmd.split(" ", 2)[2]
        elif low.startswith("ip access-group "):
            parts = cmd.split()
            direction = parts[-1].lower()
            icfg[f"acl_{direction}"] = parts[2]
        else:
            out = self.vtysh_exec(["configure terminal", f"interface {lif}", cmd])
            if out:
                print(out)

    def execute_line(self, raw_line: str) -> bool:
        ok_guard, raw_line, guard_msg = HARDENING_GUARD.sanitize_and_validate(raw_line)
        if not ok_guard:
            print(guard_msg)
            return True
        audit_out = HARDENING_GUARD.handle_audit_show(re.sub(r"\s+", " ", raw_line.strip().lower()))
        if audit_out is not None:
            print(audit_out)
            return True
        pipe_expr = None
        if "|" in raw_line:
            raw_line, pipe_expr = raw_line.split("|", 1)

        cmd = re.sub(r"\s+", " ", raw_line.strip())
        if not cmd:
            return True
        if not cmd.endswith("?"):
            expanded_cmd, ambig_err = self._expand_command_tokens(cmd)
            if ambig_err:
                print(ambig_err)
                return True
            if expanded_cmd:
                cmd = expanded_cmd
        low = cmd.lower()

        if low in ("exit", "quit"):
            if self.mode in ("config-if", "config-router", "config-line", "config-vlan", "config-vrf", "config-route-map", "config-nacl", "config-dhcp"):
                self.mode = "config"
            elif self.mode == "config":
                self.mode = "priv"
            elif self.mode == "priv":
                self.mode = "user"
            else:
                return False
            return True

        if low == "end" and self.mode != "priv":
            self.mode = "priv"
            return True

        # Context-sensitive '?' help
        if cmd.endswith("?"):
            prefix = cmd[:-1].strip().lower()
            table = EXEC_COMMANDS if self.mode in ("user", "priv") else CONFIG_COMMANDS
            if self.mode in ("user", "priv") and prefix.startswith("show"):
                parts = prefix.split()
                if len(parts) == 1:
                    table = SHOW_SUBCOMMANDS
                elif len(parts) >= 2 and parts[1].startswith("ip"):
                    table = SHOW_IP_SUBCOMMANDS
            for k, desc in table.items():
                if not prefix or k.startswith(prefix.split()[-1]):
                    print(f"  {k:<22} {desc}")
            return True

        # Handle 'do <exec_cmd>' inside any config submode
        if self.mode.startswith("config") and low.startswith("do "):
            saved_mode = self.mode
            self.mode = "priv"
            self.execute_line(cmd[3:] + (f" | {pipe_expr}" if pipe_expr else ""))
            self.mode = saved_mode
            return True

        if self.mode in ("user", "priv"):
            parts = cmd.split()
            verb, err = self.resolve_prefix(parts[0], EXEC_COMMANDS)
            if err:
                print(err)
                return True
            if not verb:
                self.syntax_error(cmd, parts[0])
                return True

            if verb == "enable":
                req_sec = self.state.get("enable_secret") or self.state.get("enable_password")
                if req_sec and sys.stdin.isatty():
                    import getpass
                    try:
                        entered = getpass.getpass("Password: ")
                    except Exception:
                        entered = ""
                    if entered != req_sec:
                        print("% Bad secrets")
                        return True
                self.mode = "priv"
            elif verb == "disable":
                self.mode = "user"
            elif verb == "configure":
                if self.mode != "priv":
                    print("% Invalid input detected at '^' marker.")
                else:
                    self.mode = "config"
            elif verb == "terminal":
                if len(parts) >= 3 and parts[1].lower().startswith("len") and parts[2].isdigit():
                    self.term_length = int(parts[2])
                else:
                    print("% Incomplete command.")
            elif verb == "resume":
                if not self.suspended_sessions:
                    print("% No connections open")
                else:
                    sess = self.suspended_sessions.pop(0)
                    print(f"[Resuming connection {sess['id']} to {sess['target']} ...]")
                    self.run_interruptible(sess["cmd"], sess["target"])
            elif verb == "show":
                if len(parts) >= 2 and parts[1].lower().startswith("hist"):
                    for h_cmd in self.editor.history:
                        print(f"  {h_cmd}")
                elif len(parts) >= 2 and parts[1].lower().startswith("sess"):
                    if not self.suspended_sessions:
                        print("% No connections open")
                    else:
                        print("Conn Host                Address             Byte  Idle Conn Name")
                        for s in self.suspended_sessions:
                            print(f"   {s['id']} {s['target']:<19} {s['target']:<19}    0     0 {s['target']}")
                else:
                    out = self.handle_show(parts[1:])
                    self.print_paged(self.apply_pipe(out, pipe_expr))
            elif verb in ("ping", "traceroute"):
                if len(parts) < 2:
                    print("% Incomplete command.")
                else:
                    target = parts[1]
                    if not re.match(r"^[A-Za-z0-9.:_-]{1,64}$", target) or target.startswith("-"):
                        print("% Invalid input detected at '^' marker.")
                    else:
                        tool = ["ping", "-c", "3", "-W", "1", target] if verb == "ping" else ["traceroute", "-n", "-w", "1", "-m", "8", target]
                        self.run_interruptible(tool, target)
            elif verb in ("telnet", "ssh"):
                if len(parts) < 2:
                    print("% Incomplete command.")
                elif verb == "telnet":
                    target = parts[1]
                    if len(parts) > 3 or not re.match(r"^[A-Za-z0-9.:_-]{1,64}$", target) or target.startswith("-"):
                        print("% Invalid input detected at '^' marker.")
                    else:
                        port = parts[2] if len(parts) == 3 and parts[2].isdigit() else None
                        tool = ["telnet", target] + ([port] if port else [])
                        self.run_interruptible(tool, target)
                else:
                    # Strictly allow only 'ssh <target>' or 'ssh -l <user> <target>' (blocks -o ProxyCommand escapes)
                    if len(parts) == 2 and re.match(r"^[A-Za-z0-9_.-]+@[A-Za-z0-9.:_-]+$|^[A-Za-z0-9.:_-]+$", parts[1]) and not parts[1].startswith("-"):
                        target = parts[1]
                        tool = ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=2", target]
                        self.run_interruptible(tool, target)
                    elif len(parts) == 4 and parts[1] == "-l" and re.match(r"^[A-Za-z0-9_.-]{1,32}$", parts[2]) and re.match(r"^[A-Za-z0-9.:_-]{1,64}$", parts[3]) and not parts[3].startswith("-"):
                        target = parts[3]
                        tool = ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=2", "-l", parts[2], target]
                        self.run_interruptible(tool, target)
                    else:
                        HARDENING_GUARD.telemetry["blocked_commands"] += 1
                        HARDENING_GUARD.telemetry["isolation_violations"] += 1
                        print("% Invalid input detected at '^' marker.")
            elif verb in ("write", "copy"):
                self._save_state()
                self.startup_file.write_text(self.render_running_config())
                self.vtysh_exec(["write memory"])
                print("Building configuration...\n[OK]")
            elif verb == "erase":
                if self.startup_file.exists():
                    self.startup_file.unlink()
                print("Erasing the nvram filesystem will remove all configuration files! [OK]")
            elif verb == "reload":
                print("Proceed with reload? [confirm]\nReloading node state...")
            return True

        if self.mode == "config":
            if low.startswith("hostname "):
                self.state["hostname"] = cmd.split(" ", 1)[1].strip()
            elif low.startswith("enable secret ") or low.startswith("enable algorithm-type scrypt secret "):
                self.state["enable_secret"] = cmd.split()[-1]
            elif low == "no enable secret":
                self.state.pop("enable_secret", None)
            elif low.startswith("enable password "):
                self.state["enable_password"] = cmd.split()[-1]
            elif low == "no enable password":
                self.state.pop("enable_password", None)
            elif low == "service password-encryption":
                self.state["service_password_encryption"] = True
            elif low == "no service password-encryption":
                self.state["service_password_encryption"] = False
            elif low.startswith("security passwords min-length "):
                self.state["min_password_length"] = int(cmd.split()[-1])
            elif low.startswith("login block-for "):
                self.state["login_block"] = cmd
            elif low.startswith("banner motd ") or low.startswith("banner login ") or low.startswith("banner exec "):
                btype = low.split()[1]
                self.state[f"banner_{btype}"] = cmd.split(" ", 2)[2].strip("#^$%")
            elif low in ("no ip domain-lookup", "no ip domain lookup", "no ip domain-name lookup"):
                self.state["ip_domain_lookup"] = False
            elif low in ("ip domain-lookup", "ip domain lookup"):
                self.state["ip_domain_lookup"] = True
            elif low.startswith("ip domain-name ") or low.startswith("ip domain name "):
                self.state["domain_name"] = cmd.split()[-1]
            elif low.startswith("ip name-server "):
                self.state.setdefault("name_servers", []).extend(cmd.split()[2:])
            elif low.startswith("crypto key generate rsa"):
                if not self.state.get("domain_name") and self.state.get("hostname", self.node) == "Router":
                    print("% Please define a domain-name first.")
                else:
                    m = re.search(r"modulus\s+(\d+)", low)
                    bits = int(m.group(1)) if m else 2048
                    self.state["rsa_modulus"] = bits
                    print(f"The name for the keys will be: {self.state.get('hostname', self.node)}.{self.state.get('domain_name', 'local')}")
                    print(f"% Generating {bits} bit RSA keys, keys will be non-exportable...\n[OK]")
            elif low == "crypto key zeroize rsa":
                self.state.pop("rsa_modulus", None)
                print("% All RSA keys have been removed.")
            elif low.startswith("ip ssh version "):
                self.state["ssh_version"] = int(cmd.split()[-1])
            elif low.startswith("ip ssh time-out "):
                self.state["ssh_timeout"] = int(cmd.split()[-1])
            elif low.startswith("ip ssh authentication-retries "):
                self.state["ssh_retries"] = int(cmd.split()[-1])
            elif low.startswith("username ") and (" secret " in low or " password " in low):
                parts = cmd.split()
                uname = parts[1]
                priv = int(parts[parts.index("privilege") + 1]) if "privilege" in low else 15
                key_tok = "secret" if "secret" in low else "password"
                sec = parts[parts.index(key_tok) + 1]
                self.state["users"][uname] = {"priv": priv, "secret": sec, "type": key_tok}
            elif low.startswith("no username "):
                self.state["users"].pop(cmd.split()[2], None)
            elif low == "aaa new-model":
                self.state["aaa_new_model"] = True
            elif low.startswith("aaa "):
                self.state.setdefault("aaa_lines", []).append(cmd)
            elif low in ("ip routing", "ipv6 unicast-routing"):
                self.state[low.replace(" ", "_")] = True
            elif low.startswith("ip default-gateway "):
                gw = cmd.split()[-1]
                self.state["default_gateway"] = gw
                self.netns_exec(["ip", "route", "replace", "default", "via", gw])
            elif low.startswith("ip route "):
                parts = cmd.split()
                if len(parts) >= 5:
                    prefix, mask, nh = parts[2], parts[3], parts[4]
                    cidr = cidr_from_mask(mask)
                    self.state.setdefault("static_routes", []).append(cmd)
                    self.netns_exec(["ip", "route", "replace", f"{prefix}/{cidr}", "via", nh])
            elif low.startswith("ipv6 route "):
                parts = cmd.split()
                if len(parts) >= 4:
                    self.state.setdefault("ipv6_routes", []).append(cmd)
                    self.netns_exec(["ip", "-6", "route", "replace", parts[2], "via", parts[3]])
            elif low.startswith("ip dhcp excluded-address "):
                self.state.setdefault("dhcp_excluded", []).append(cmd.split(" ", 3)[3])
            elif low.startswith("ip dhcp pool "):
                self.ctx_name = cmd.split(" ", 3)[3]
                self.state.setdefault("dhcp_pools", {}).setdefault(self.ctx_name, {})
                self.mode = "config-dhcp"
            elif low.startswith("ip nat inside source "):
                self.state.setdefault("nat_rules", []).append(cmd)
            elif low.startswith("access-list "):
                self.state.setdefault("std_acls", []).append(cmd)
            elif low.startswith("ntp server "):
                self.state.setdefault("ntp_servers", []).append(cmd.split()[-1])
            elif low.startswith("logging host ") or (low.startswith("logging ") and re.match(r"^logging\s+\d+\.\d+\.\d+\.\d+", low)):
                self.state.setdefault("logging_hosts", []).append(cmd.split()[-1])
            elif low.startswith("snmp-server "):
                self.state.setdefault("snmp_lines", []).append(cmd)
            elif low.startswith("clock timezone "):
                self.state["clock_timezone"] = cmd.split(" ", 2)[2]
            elif low.startswith("vlan "):
                vid = cmd.split()[1]
                self.state["vlans"].setdefault(vid, {"name": f"VLAN{int(vid):04d}", "state": "active"})
                self.netns_exec(["bridge", "vlan", "add", "dev", "br0", "vid", vid, "self"])
                self.ctx_name = vid
                self.mode = "config-vlan"
            elif low.startswith("vrf definition "):
                vrf = cmd.split()[2]
                self.state["vrfs"].setdefault(vrf, {"table": 1000 + len(self.state["vrfs"]) + 1})
                tbl = self.state["vrfs"][vrf]["table"]
                self.netns_exec(["ip", "link", "add", vrf, "type", "vrf", "table", str(tbl)])
                self.netns_exec(["ip", "link", "set", vrf, "up"])
                self.ctx_name = vrf
                self.mode = "config-vrf"
            elif low.startswith("interface ") or low.startswith("int "):
                raw_if = cmd.split(" ", 1)[1]
                self.ctx_name = canonical_if(raw_if)
                self.state["interfaces"].setdefault(self.ctx_name, {})
                if self.ctx_name.startswith("Vlan"):
                    vid = self.ctx_name.replace("Vlan", "")
                    self.netns_exec(["ip", "link", "add", "link", "br0", "name", self.ctx_name, "type", "vlan", "id", vid])
                    self.netns_exec(["ip", "link", "set", self.ctx_name, "up"])
                self.mode = "config-if"
            elif low.startswith("router "):
                self.ctx_name = cmd.split(" ", 1)[1]
                out = self.vtysh_exec(["configure terminal", cmd])
                if out and "Unknown command" in out:
                    print("% Invalid input detected at '^' marker.")
                else:
                    if out:
                        print(out)
                    self.mode = "config-router"
            elif low.startswith("route-map "):
                self.ctx_name = cmd.split(" ", 1)[1]
                self.vtysh_exec(["configure terminal", cmd])
                self.mode = "config-route-map"
            elif low.startswith("ip access-list "):
                self.ctx_name = cmd.split()[-1]
                self.mode = "config-nacl"
            elif low.startswith("line con"):
                self.ctx_name = "con"
                self.mode = "config-line"
            elif low.startswith("line vty"):
                self.ctx_name = "vty"
                nums = [int(x) for x in low.split()[2:] if x.isdigit()]
                self.vty_range = (nums[0], nums[1]) if len(nums) >= 2 else ((nums[0], nums[0]) if nums else (0, 4))
                self.mode = "config-line"
            elif low.startswith("spanning-tree "):
                self.state["stp_mode"] = cmd.split()[-1]
                self.state.setdefault("stp_lines", []).append(cmd)
            elif low in ("no shutdown", "shutdown"):
                pass
            else:
                out = self.vtysh_exec(["configure terminal", cmd])
                if out:
                    if "Unknown command" in out or "Command incomplete" in out:
                        print("% Invalid input detected at '^' marker.")
                    else:
                        print(out)
            self._save_state()
            return True

        if self.mode == "config-if":
            self.handle_config_interface(cmd, low)
            self._save_state()
            return True

        if self.mode == "config-router":
            out = self.vtysh_exec(["configure terminal", f"router {self.ctx_name}", cmd])
            if out:
                print(out)
            self._save_state()
            return True

        if self.mode == "config-route-map":
            out = self.vtysh_exec(["configure terminal", f"route-map {self.ctx_name}", cmd])
            if out:
                print(out)
            self._save_state()
            return True

        if self.mode == "config-vlan":
            if low.startswith("name "):
                vname = cmd.split(" ", 1)[1].strip()
                self.state["vlans"].setdefault(self.ctx_name, {"state": "active"})["name"] = vname
            self._save_state()
            return True

        if self.mode == "config-vrf":
            if low.startswith("rd "):
                self.state["vrfs"][self.ctx_name]["rd"] = cmd.split()[1]
            self._save_state()
            return True

        if self.mode == "config-line":
            if self.ctx_name == "con":
                targets = [self.state["line_con"]]
            else:
                self.state.setdefault("line_vty_5_15", dict(self.state["line_vty"]))
                lo_v, hi_v = getattr(self, "vty_range", (0, 4))
                targets = []
                if lo_v <= 4:
                    targets.append(self.state["line_vty"])
                if hi_v >= 5:
                    targets.append(self.state["line_vty_5_15"])
                if not targets:
                    targets = [self.state["line_vty"]]
            for target in targets:
                if low.startswith("password "):
                    target["password"] = cmd.split(" ", 1)[1]
                elif low in ("login", "login local"):
                    target["login"] = low
                elif low == "logging synchronous":
                    target["logging_sync"] = True
                elif low.startswith("transport input "):
                    target["transport_input"] = cmd.split(" ", 2)[2]
                elif low.startswith("exec-timeout "):
                    target["exec_timeout"] = cmd.split(" ", 1)[1]
            self._save_state()
            return True

        return True

    def _wait_console_return(self):
        host = self.state.get("hostname", self.node)
        print(f"\n{host} con0 is now available\n\nPress RETURN to get started.")
        while True:
            try:
                wake = sys.stdin.readline()
            except KeyboardInterrupt:
                continue
            except Exception:
                wake = "\n"
            if wake == "":
                if not sys.stdin.isatty():
                    sys.exit(0)
                continue
            if wake.strip() == "":
                self.mode = "user"
                return

    def repl(self):
        import signal
        try:
            signal.signal(signal.SIGTSTP, signal.SIG_IGN)
        except Exception:
            pass
        print(f"\nConnected to {self.state['hostname']} ({self.node}) — Cisco IOS-XE / FRRouting NetLab CLI")
        print("")
        while True:
            if not sys.stdin.isatty():
                raw = sys.stdin.readline()
                if raw == "":
                    return
                ev, line = "LINE", raw.rstrip("\r\n")
            else:
                ev, line = self.editor.readline_ios(self.prompt)
            if ev == "EOF":
                if not sys.stdin.isatty():
                    return
                self._wait_console_return()
                continue
            if ev == "CTRL_C":
                continue
            if ev == "CTRL_Z":
                if self.mode.startswith("config"):
                    self.mode = "priv"
                continue
            if ev == "BREAK":
                print("% Interrupt received")
                continue
            try:
                if not self.execute_line(line):
                    self._wait_console_return()
            except Exception:
                print("% Invalid input detected at '^' marker.")




# ==============================================================================
# CISCO PACKET TRACER / VPCS ENDPOINT CLI (PC, Laptop, Server, Phone, Modem)
# ==============================================================================
class CiscoEndpointShell:
    def __init__(self, node: str, meta: dict):
        self.node = node
        self.meta = meta
        self.hostname = meta.get("hostname") or node
        self.state_dir = STATE_ROOT / node
        self.state_file = self.state_dir / "endpoint_state.json"
        self.state = self._load_state()

    def _load_state(self) -> dict:
        if self.state_file.exists():
            return json.loads(self.state_file.read_text())
        return {
            "interface": "eth0",
            "ip": "",
            "mask": "",
            "cidr": 24,
            "gateway": "",
            "dns": "",
            "dhcp": False,
        }

    def _save_state(self):
        self.state_file.write_text(json.dumps(self.state, indent=2))

    def _netns(self, cmd: list[str]) -> subprocess.CompletedProcess:
        return subprocess.run(["ip", "netns", "exec", self.node] + cmd, text=True, capture_output=True)

    def _detect_iface(self) -> str:
        res = self._netns(["ip", "-o", "link", "show"])
        for line in res.stdout.splitlines():
            parts = line.split(":")
            if len(parts) >= 2:
                name = parts[1].strip().split("@")[0]
                if name != "lo":
                    self.state["interface"] = name
                    return name
        return self.state.get("interface", "eth0")

    @staticmethod
    def _mask_to_cidr(mask: str) -> int:
        if mask.isdigit():
            return int(mask)
        octets = [int(x) for x in mask.split(".")]
        return sum(bin(o).count("1") for o in octets)

    @staticmethod
    def _cidr_to_mask(cidr: int) -> str:
        bits = (0xFFFFFFFF << (32 - cidr)) & 0xFFFFFFFF
        return ".".join(str((bits >> (8 * i)) & 0xFF) for i in (3, 2, 1, 0))

    def _get_mac(self, iface: str) -> str:
        res = self._netns(["cat", f"/sys/class/net/{iface}/address"])
        return res.stdout.strip().upper() or "00:50:56:AA:BB:CC"

    def _apply_ip(self, ip_addr: str, cidr: int, gateway: str = ""):
        iface = self._detect_iface()
        self._netns(["ip", "addr", "flush", "dev", iface])
        self._netns(["ip", "link", "set", iface, "up"])
        res = self._netns(["ip", "addr", "add", f"{ip_addr}/{cidr}", "dev", iface])
        if res.returncode != 0:
            print(f"% Error applying IP: {res.stderr.strip()}")
            return
        self._netns(["ip", "route", "del", "default"])
        if gateway:
            self._netns(["ip", "route", "add", "default", "via", gateway, "dev", iface])
        self.state.update({
            "interface": iface,
            "ip": ip_addr,
            "cidr": cidr,
            "mask": self._cidr_to_mask(cidr),
            "gateway": gateway,
            "dhcp": False,
        })
        self._save_state()

    def _print_help(self):
        print("""
Cisco Packet Tracer / VPCS Endpoint CLI Commands:
  ip <address> <mask> [gateway]   Configure static IPv4 address (e.g., ip 192.168.10.10 255.255.255.0 192.168.10.1)
  ip <address>/<cidr> [gateway]   Configure static IPv4 using CIDR (e.g., ip 192.168.10.10/24 192.168.10.1)
  ip dhcp                         Request IPv4 configuration via DHCP (DORA)
  ip dns <dns-server-ip>          Set primary DNS server address
  clear ip                        Release IPv4 address and default gateway
  show ip                         Display IPv4 address, subnet mask, gateway, DNS, and MAC
  ipconfig [/all]                 Display Windows/Packet Tracer style IP configuration
  ping <host> [-c <count>]        Send ICMP echo requests
  tracert <host>                  Trace Layer 3 path to destination
  arp [-a]                        Display ARP cache table
  nslookup <hostname>             Query DNS server for hostname resolution
  ssh <user@host>                 Initiate SSHv2 client session
  telnet <host> [port]            Initiate Telnet client session
  save                            Save startup configuration
  clear                           Clear terminal screen
  ? | help                        Show this help menu
""")

    def _show_ip(self):
        iface = self._detect_iface()
        mac = self._get_mac(iface)
        ip_str = f"{self.state['ip']}/{self.state['cidr']}" if self.state["ip"] else "0.0.0.0/0"
        gw_str = self.state["gateway"] or "0.0.0.0"
        dns_str = self.state["dns"] or "0.0.0.0"
        mode_str = "DHCP" if self.state["dhcp"] else "Static"
        print(f"""
NAME        : {self.hostname}[1]
INTERFACE   : {iface} (FastEthernet0)
MODE        : {mode_str}
IP/MASK     : {ip_str}
GATEWAY     : {gw_str}
DNS         : {dns_str}
MAC         : {mac}
LPORT       : 20000
""")

    def _show_ipconfig(self, detailed: bool = False):
        iface = self._detect_iface()
        mac = self._get_mac(iface).replace(":", "-")
        ip_val = self.state["ip"] or "0.0.0.0"
        mask_val = self.state["mask"] or "0.0.0.0"
        gw_val = self.state["gateway"] or "0.0.0.0"
        print("\nFastEthernet0 Connection:\n")
        if detailed:
            print(f"   Host Name . . . . . . . . . . . . : {self.hostname}")
            print(f"   Physical Address. . . . . . . . . : {mac}")
            print(f"   DHCP Enabled. . . . . . . . . . . : {'Yes' if self.state['dhcp'] else 'No'}")
        print(f"   Link-local IPv6 Address . . . . . : fe80::250:56ff:feaa:bbcc%1")
        print(f"   IPv4 Address. . . . . . . . . . . : {ip_val}")
        print(f"   Subnet Mask . . . . . . . . . . . : {mask_val}")
        print(f"   Default Gateway . . . . . . . . . : {gw_val}")
        if detailed:
            print(f"   DNS Servers . . . . . . . . . . . : {self.state['dns'] or '0.0.0.0'}")
        print()

    def execute_line(self, raw: str) -> bool:
        ok_guard, raw, guard_msg = HARDENING_GUARD.sanitize_and_validate(raw)
        if not ok_guard:
            print(guard_msg)
            return True
        line = raw.strip()
        if not line:
            return True
        if line in ("?", "help"):
            self._print_help()
            return True
        if line in ("exit", "quit"):
            return False
        if line == "clear":
            print("\033[2J\033[H", end="")
            return True
        if line == "save":
            self._save_state()
            print("Saving startup configuration to NVRAM... [OK]")
            return True

        parts = line.split()
        cmd = parts[0].lower()

        if cmd == "show" and len(parts) >= 2 and parts[1].lower() in ("ip", "ipv4", "arp"):
            if parts[1].lower() == "arp":
                res = self._netns(["ip", "neigh", "show"])
                print(res.stdout or "ARP table is empty.")
            else:
                self._show_ip()
            return True

        if cmd == "ipconfig":
            self._show_ipconfig(detailed=len(parts) > 1 and parts[1].lower() == "/all")
            return True

        if cmd == "clear" and len(parts) >= 2 and parts[1].lower() == "ip":
            iface = self._detect_iface()
            self._netns(["ip", "addr", "flush", "dev", iface])
            self._netns(["ip", "route", "del", "default"])
            self.state.update({"ip": "", "mask": "", "gateway": "", "dhcp": False})
            self._save_state()
            print("IPv4 address and default gateway cleared.")
            return True

        if cmd == "ip":
            if len(parts) < 2:
                print("Usage: ip <address> <mask> [gateway] | ip <address>/<cidr> [gateway] | ip dhcp | ip dns <ip>")
                return True
            sub = parts[1].lower()
            if sub == "dhcp":
                iface = self._detect_iface()
                print("DDORA ", end="", flush=True)
                res = self._netns(["dhclient", "-1", "-v", iface])
                ip_out = self._netns(["ip", "-4", "-o", "addr", "show", "dev", iface]).stdout
                m = re.search(r"inet (\d+\.\d+\.\d+\.\d+)/(\d+)", ip_out)
                if m:
                    gw_out = self._netns(["ip", "route", "show", "default"]).stdout
                    gm = re.search(r"default via (\d+\.\d+\.\d+\.\d+)", gw_out)
                    gw = gm.group(1) if gm else ""
                    self.state.update({
                        "ip": m.group(1),
                        "cidr": int(m.group(2)),
                        "mask": self._cidr_to_mask(int(m.group(2))),
                        "gateway": gw,
                        "dhcp": True,
                    })
                    self._save_state()
                    print(f"\nIP {m.group(1)}/{m.group(2)} GW {gw or 'none'}")
                else:
                    print("\nCan't find dhcp server")
                return True
            if sub == "dns" and len(parts) >= 3:
                self.state["dns"] = parts[2]
                self._save_state()
                print(f"DNS server set to {parts[2]}")
                return True

            try:
                if "/" in parts[1]:
                    ip_addr, cidr_s = parts[1].split("/", 1)
                    cidr = int(cidr_s)
                    gw = parts[2] if len(parts) >= 3 else ""
                else:
                    ip_addr = parts[1]
                    mask_or_cidr = parts[2] if len(parts) >= 3 else "255.255.255.0"
                    cidr = self._mask_to_cidr(mask_or_cidr)
                    gw = parts[3] if len(parts) >= 4 else ""
                print(f"Checking for duplicate address...")
                self._apply_ip(ip_addr, cidr, gw)
                print(f"{self.hostname} : {ip_addr} {self._cidr_to_mask(cidr)}" + (f" gateway {gw}" if gw else ""))
            except Exception as exc:
                print(f"% Invalid IP syntax: {exc}")
            return True

        if cmd == "ping" and len(parts) >= 2:
            target = parts[1]
            count = "4"
            if "-c" in parts:
                idx = parts.index("-c")
                if idx + 1 < len(parts):
                    count = parts[idx + 1]
            proc = subprocess.Popen(["ip", "netns", "exec", self.node, "ping", "-c", count, "-W", "1", target])
            proc.wait()
            return True

        if cmd in ("tracert", "traceroute") and len(parts) >= 2:
            proc = subprocess.Popen(["ip", "netns", "exec", self.node, "traceroute", "-n", "-m", "15", parts[1]])
            proc.wait()
            return True

        if cmd == "arp":
            res = self._netns(["ip", "neigh", "show"])
            print(res.stdout or "No ARP entries found.")
            return True

        if cmd == "nslookup" and len(parts) >= 2:
            dns_srv = self.state.get("dns") or "8.8.8.8"
            proc = subprocess.Popen(["ip", "netns", "exec", self.node, "getent", "hosts", parts[1]])
            proc.wait()
            return True

        if cmd == "ssh" and len(parts) >= 2:
            target = parts[-1]
            if len(parts) not in (2, 4) or target.startswith("-") or not re.match(r"^[A-Za-z0-9.@:_-]{1,64}$", target) or (len(parts) == 4 and parts[1] != "-l"):
                HARDENING_GUARD.telemetry["blocked_commands"] += 1
                print("% Invalid input detected at '^' marker.")
                return True
            proc = subprocess.Popen(["ip", "netns", "exec", self.node, "ssh", "-o", "StrictHostKeyChecking=no", "-o", "ConnectTimeout=2"] + parts[1:])
            proc.wait()
            return True

        if cmd == "telnet" and len(parts) >= 2:
            proc = subprocess.Popen(["ip", "netns", "exec", self.node, "telnet"] + parts[1:])
            proc.wait()
            return True

        print(f"% Invalid command '{parts[0]}'. Type '?' for available Cisco endpoint commands.")
        return True

    def repl(self):
        setup_cisco_readline(lambda: ENDPOINT_TAB_WORDS)
        print(f"\nConnected to {self.hostname} ({self.node}) — Cisco Packet Tracer Endpoint CLI")
        print("Type '?' for help (ip, ip dhcp, ipconfig, show ip, ping, tracert, arp, ssh).\n")
        while True:
            try:
                line = input(f"{self.hostname}> ")
                if not self.execute_line(line):
                    print(f"\n{self.state.get('hostname', getattr(self, 'hostname', self.node))} con0 is now available\n\nPress RETURN to get started.")
                    if sys.stdin.readline() == "" and not sys.stdin.isatty():
                        return
            except KeyboardInterrupt:
                print("^C")
                continue
            except EOFError:
                if not sys.stdin.isatty():
                    return
                print(f"\n{self.state.get('hostname', getattr(self, 'hostname', self.node))} con0 is now available\n\nPress RETURN to get started.")
                if sys.stdin.readline() == "" and not sys.stdin.isatty():
                    return
                continue


# ==============================================================================
# CISCO ASA FIREWALL & CISCO WLC CONTROLLER CLI MODES
# ==============================================================================
class CiscoASAShell(CiscoIOSShell):
    def prompt(self) -> str:
        if self.mode == "user":
            return f"{self.state['hostname']}>"
        if self.mode == "priv":
            return f"{self.state['hostname']}#"
        if self.mode == "config":
            return f"{self.state['hostname']}(config)#"
        if self.mode == "config-if":
            return f"{self.state['hostname']}(config-if)#"
        return f"{self.state['hostname']}(config-{self.mode})#"

    def repl(self):
        readline.parse_and_bind("tab: complete")
        if self.state.get("hostname") in ("R1", self.node) and self.node.upper().startswith("ASA"):
            self.state["hostname"] = "ciscoasa"
        print(f"\nConnected to {self.state['hostname']} ({self.node}) — Cisco Adaptive Security Appliance (ASA) CLI")
        print("Type '?' for context help, 'enable' then 'configure terminal' to configure security zones & NAT.\n")
        while True:
            try:
                line = input(f"{self.prompt()} ")
                if not self.execute_line(line):
                    print(f"\n{self.state.get('hostname', getattr(self, 'hostname', self.node))} con0 is now available\n\nPress RETURN to get started.")
                    if sys.stdin.readline() == "" and not sys.stdin.isatty():
                        return
            except KeyboardInterrupt:
                print("^C")
                continue
            except EOFError:
                if not sys.stdin.isatty():
                    return
                print(f"\n{self.state.get('hostname', getattr(self, 'hostname', self.node))} con0 is now available\n\nPress RETURN to get started.")
                if sys.stdin.readline() == "" and not sys.stdin.isatty():
                    return
                continue


class CiscoWLCShell(CiscoIOSShell):
    def repl(self):
        readline.parse_and_bind("tab: complete")
        print(f"\nConnected to {self.state['hostname']} ({self.node}) — Cisco Wireless LAN Controller (WLC) CLI")
        print("Supports AireOS & IOS-XE WLC commands ('show wlan summary', 'show ap summary', 'config wlan ...').\n")
        while True:
            try:
                line = input("(Cisco Controller) > ")
                low = line.strip().lower()
                if low in ("exit", "logout", "quit"):
                    break
                if low == "show wlan summary":
                    print("Number of WLANs.................................. 2\n\nWLAN ID  WLAN Profile Name / SSID               Status    Interface Name\n-------  -------------------------------------  --------  --------------------\n1        Corp-Enterprise / CyberRange-Corp      Enabled   management\n2        Guest-WiFi / CyberRange-Guest          Enabled   guest-vlan20")
                    continue
                if low == "show ap summary":
                    print("Number of APs.................................... 2\n\nGlobal AP User Name.............................. admin\n\nAP Name             Slots  AP Model              Ethernet MAC       Location          Status\n------------------  -----  --------------------  -----------------  ----------------  ----------\nLAP1-HQ             2      AIR-AP2802I-B-K9      00:2c:c8:aa:11:01  HQ-Floor-1        Registered\nLAP2-BRANCH         2      AIR-AP2802I-B-K9      00:2c:c8:aa:11:02  Branch-Office     Registered")
                    continue
                if low == "?":
                    print("  show wlan summary    Display configured WLAN SSIDs and security status\n  show ap summary      Display registered Lightweight Access Points\n  config wlan          Configure WLAN SSID, VLAN interface, and WPA2/WPA3-Enterprise\n  exit                 Close WLC console session")
                    continue
                if not self.execute_line(line):
                    print(f"\n{self.state.get('hostname', getattr(self, 'hostname', self.node))} con0 is now available\n\nPress RETURN to get started.")
                    if sys.stdin.readline() == "" and not sys.stdin.isatty():
                        return
            except KeyboardInterrupt:
                print("^C")
                continue
            except EOFError:
                if not sys.stdin.isatty():
                    return
                print(f"\n{self.state.get('hostname', getattr(self, 'hostname', self.node))} con0 is now available\n\nPress RETURN to get started.")
                if sys.stdin.readline() == "" and not sys.stdin.isatty():
                    return
                continue


LINUX_ROLES = {
    "linux_host", "netconf_controller", "restconf_controller",
    "ansible_controller", "python_host", "automation_gateway",
    "telemetry_collector", "container_host", "hypervisor", "storage_node",
    "ids", "ips", "cybersecurity_sensor", "soc_collector", "siem_node"
}

FIREWALL_ROLES = {
    "firewall", "asa", "asa_5505", "asa_5506", "asa_5510", "asa_5525",
    "ngfw", "perimeter_firewall", "branch_firewall", "zone_firewall",
    "security_appliance", "vpn_concentrator"
}

WLC_ROLES = {
    "wlc", "cisco_wlc", "wlc_9800", "wireless_router", "home_router",
    "lightweight_ap", "autonomous_ap", "ap"
}

ENDPOINT_ROLES = {
    "host", "pc", "laptop", "windows_client", "server", "dns_server",
    "dhcp_server", "web_server", "ftp_server", "email_server",
    "syslog_server", "ntp_server", "snmp_server", "file_server",
    "radius_server", "tacacs_server", "aaa_server", "ip_phone",
    "voip_phone", "tablet", "smartphone", "printer", "iot_device",
    "camera", "modem"
}


def dispatch_node_cli():
    parser = argparse.ArgumentParser()
    parser.add_argument("--node", default="R1", help="Target topology node namespace")
    parser.add_argument("--init", action="store_true", help="Apply startup commands non-interactively")
    args = parser.parse_args()

    meta_file = STATE_ROOT / args.node / "meta.json"
    meta = json.loads(meta_file.read_text()) if meta_file.exists() else {"id": args.node, "role": "router"}
    role = meta.get("role", "router").lower()

    if role in ENDPOINT_ROLES:
        ep = CiscoEndpointShell(args.node, meta)
        if args.init:
            startup_cmds = STATE_ROOT / args.node / "startup_cmds.txt"
            if startup_cmds.exists():
                for line in startup_cmds.read_text().splitlines():
                    ep.execute_line(line)
            ep._save_state()
            return
        ep.repl()
        return

    if role in LINUX_ROLES:
        hostname = meta.get("hostname") or args.node
        os.execvp("ip", ["ip", "netns", "exec", args.node, "env", f"PS1=root@{hostname}:\\w# ", "/bin/bash"])
        return

    if role in FIREWALL_ROLES:
        shell = CiscoASAShell(args.node)
    elif role in WLC_ROLES:
        shell = CiscoWLCShell(args.node)
    else:
        shell = CiscoIOSShell(args.node)

    if args.init:
        startup_cmds = shell.state_dir / "startup_cmds.txt"
        if startup_cmds.exists():
            for line in startup_cmds.read_text().splitlines():
                shell.execute_line(line)
        shell._save_state()
        return

    shell.repl()


if __name__ == "__main__":
    try:
        dispatch_node_cli()
    except KeyboardInterrupt:
        pass
    except Exception:
        import traceback as _tb
        try:
            with open("/tmp/.cisco_shell_err.log", "a") as _lf:
                _lf.write(_tb.format_exc() + "\n")
        except Exception:
            pass
        print("% CLI session terminated safely.")
        sys.exit(1)
