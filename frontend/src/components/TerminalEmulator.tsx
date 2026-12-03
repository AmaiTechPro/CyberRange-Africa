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
    if (!containerRef.current) return;

    const term = new Terminal({
      cursorBlink: true,
      fontSize: 14,
      fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
      scrollback: 3000,
      theme: {
        background: "#090d16",
        foreground: "#e2e8f0",
        cursor: "#10b981",
        selectionBackground: "#1e293b",
      },
    });

    const fitAddon = new FitAddon();
    term.loadAddon(fitAddon);
    term.open(containerRef.current);
    fitAddon.fit();

    const token = typeof window !== "undefined" ? localStorage.getItem("cr_token") || "" : "";
    const ws = new WebSocket(
      `${getWsBaseUrl()}/ws/terminal/${sessionId}?token=${encodeURIComponent(token)}&node=${encodeURIComponent(node)}`
    );
    ws.binaryType = "arraybuffer";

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
          a: "\x01", // Beginning of line
          b: "\x02", // Cursor left
          c: "\x03", // Abort current command
          d: "\x04", // Delete char under cursor
          e: "\x05", // End of line
          f: "\x06", // Cursor right
          k: "\x0b", // Kill to end of line
          n: "\x0e", // Next history command
          p: "\x10", // Previous history command
          u: "\x15", // Clear entire line
          w: "\x17", // Delete previous word (prevents browser tab close)
          y: "\x19", // Yank (paste) killed text
          z: "\x1a", // Exit config mode immediately to priv EXEC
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
      term.writeln(`\x1b[1;32m[CyberRange Learning Center]\x1b[0m Connected to ${node} console PTY.\r\n`);
      ws.send(JSON.stringify({ type: "resize", cols: term.cols, rows: term.rows }));
    };

    ws.onmessage = (event) => {
      if (event.data instanceof ArrayBuffer) {
        term.write(new Uint8Array(event.data));
      } else {
        term.write(event.data);
      }
    };

    ws.onclose = () => {
      term.writeln(`\r\n\x1b[1;31m[Disconnected]\x1b[0m ${node} session stream closed.`);
    };

    const disposable = term.onData((data) => {
      sendRaw(data);
    });

    const handleResize = () => {
      fitAddon.fit();
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "resize", cols: term.cols, rows: term.rows }));
      }
    };

    window.addEventListener("resize", handleResize);
    term.focus();

    return () => {
      window.removeEventListener("resize", handleResize);
      disposable.dispose();
      ws.close();
      term.dispose();
    };
  }, [sessionId, node]);

  return (
    <div className="w-full h-full flex flex-col bg-[#090d16] rounded-lg border border-slate-800 overflow-hidden">
      <div ref={containerRef} className="flex-1 w-full p-2 overflow-hidden" />
      <div className="px-3 py-1 bg-slate-950 border-t border-slate-800/90 text-[11px] font-mono text-slate-400 flex flex-wrap items-center justify-between gap-2 select-none">
        <span>
          <strong className="text-emerald-400">Tab</strong> Complete ·{" "}
          <strong className="text-emerald-400">?</strong> Help ·{" "}
          <strong className="text-emerald-400">↑/↓</strong> History ·{" "}
          <strong className="text-emerald-400">Ctrl+Z</strong> End ·{" "}
          <strong className="text-emerald-400">Ctrl+C</strong> Abort
        </span>
        <span>
          <strong className="text-amber-400">Ctrl+A/E</strong> Start/End ·{" "}
          <strong className="text-amber-400">Ctrl+W/U/K/Y</strong> Edit ·{" "}
          <strong className="text-amber-400">Ctrl+Shift+6</strong> Break
        </span>
      </div>
    </div>
  );
}
