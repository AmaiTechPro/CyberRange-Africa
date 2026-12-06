"use client";

import React, { useEffect, useRef } from "react";
import { Terminal } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import "@xterm/xterm/css/xterm.css";
import { getWsBaseUrl } from "@/lib/api";

interface TerminalProps {
  sessionId: string;
  node?: string;
}

export default function TerminalEmulator({ sessionId, node = "R1" }: TerminalProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const term = new Terminal({
      cursorBlink: true,
      fontSize: 14,
      lineHeight: 1.2,
      fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
      scrollback: 5000,
      theme: {
        background: "#090d16",
        foreground: "#e2e8f0",
        cursor: "#10b981",
        selectionBackground: "#1e293b",
      },
    });

    const fitAddon = new FitAddon();
    term.loadAddon(fitAddon);
    term.open(el);

    const token = typeof window !== "undefined" ? localStorage.getItem("cr_token") || "" : "";
    const ws = new WebSocket(
      `${getWsBaseUrl()}/ws/terminal/${sessionId}?token=${encodeURIComponent(token)}&node=${encodeURIComponent(node)}`
    );
    ws.binaryType = "arraybuffer";

    const syncSize = () => {
      try {
        if (el.clientWidth > 0 && el.clientHeight > 0) {
          fitAddon.fit();
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "resize", cols: term.cols, rows: term.rows }));
          }
        }
      } catch {
        // Ignore transient hidden-tab measurement errors
      }
    };

    syncSize();
    if (typeof document !== "undefined" && "fonts" in document) {
      document.fonts.ready.then(() => syncSize());
    }

    const sendRaw = (seq: string) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(seq);
      }
    };

    term.attachCustomKeyEventHandler((ev: KeyboardEvent) => {
      if (ev.type !== "keydown") return true;

      // Ctrl+Shift+6 (Cisco IOS Break / Escape sequence: ASCII RS 0x1E)
      if (ev.ctrlKey && ev.shiftKey && (ev.key === "^" || ev.key === "6" || ev.code === "Digit6")) {
        ev.preventDefault();
        sendRaw("\x1e");
        return false;
      }

      if (ev.ctrlKey && !ev.altKey && !ev.metaKey) {
        const k = ev.key.toLowerCase();
        if (ev.shiftKey && (k === "c" || k === "v")) {
          return true;
        }
        const ctrlMap: Record<string, string> = {
          a: "\x01",
          b: "\x02",
          c: "\x03",
          d: "\x04",
          e: "\x05",
          f: "\x06",
          k: "\x0b",
          n: "\x0e",
          p: "\x10",
          u: "\x15",
          w: "\x17",
          y: "\x19",
          z: "\x1a",
        };
        if (ctrlMap[k]) {
          ev.preventDefault();
          sendRaw(ctrlMap[k]);
          return false;
        }
      }

      if (ev.key === "Tab") {
        ev.preventDefault();
        sendRaw("\t");
        return false;
      }

      return true;
    });

    ws.onopen = () => {
      syncSize();
      term.writeln(`\x1b[1;32m[CyberRange Learning Center]\x1b[0m Connected to ${node} console PTY.\r\n`);
    };

    ws.onmessage = (event) => {
      if (event.data instanceof ArrayBuffer) {
        term.write(new Uint8Array(event.data));
      } else {
        term.write(event.data);
      }
      term.scrollToBottom();
    };

    let disposed = false;
    let reconnectTimer: ReturnType<typeof setTimeout> | null = null;
    ws.onclose = () => {
      if (disposed) return;
      term.writeln(`\r\n\x1b[1;33m[Stream Interrupted]\x1b[0m ${node} console reconnecting...`);
      reconnectTimer = setTimeout(() => {
        if (!disposed) {
          term.writeln(`\x1b[1;32m[Reconnecting]\x1b[0m Restoring ${node} session...`);
        }
      }, 1000);
    };

    const disposable = term.onData((data) => {
      sendRaw(data);
    });

    const resizeObserver = new ResizeObserver(() => {
      syncSize();
    });
    resizeObserver.observe(el);

    window.addEventListener("resize", syncSize);
    term.focus();

    return () => {
      disposed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      resizeObserver.disconnect();
      window.removeEventListener("resize", syncSize);
      disposable.dispose();
      ws.close();
      term.dispose();
    };
  }, [sessionId, node]);

  return (
    <div className="w-full h-full min-h-0 flex flex-col bg-[#090d16] rounded-lg border border-slate-800 overflow-hidden">
      <div ref={containerRef} className="flex-1 w-full h-full min-h-0 px-3 py-2 overflow-hidden" />
    </div>
  );
}
