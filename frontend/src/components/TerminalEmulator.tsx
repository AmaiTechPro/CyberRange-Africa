"use client";

import React, { useEffect, useRef } from "react";
import { Terminal } from "@xterm/xterm";
import { FitAddon } from "@xterm/addon-fit";
import "@xterm/xterm/css/xterm.css";
import { getWsBaseUrl } from "@/lib/api";

interface TerminalProps {
  sessionId: string;
}

export default function TerminalEmulator({ sessionId }: TerminalProps) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current) return;

    const term = new Terminal({
      cursorBlink: true,
      fontSize: 14,
      fontFamily: "'JetBrains Mono', 'Fira Code', monospace",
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

    const token = localStorage.getItem("cr_token") || "";
    const ws = new WebSocket(`${getWsBaseUrl()}/ws/terminal/${sessionId}?token=${token}`);
    ws.binaryType = "arraybuffer";

    ws.onopen = () => {
      term.writeln("\x1b[1;32m[CyberRange Africa]\x1b[0m Connected to isolated container PTY.\r\n");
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
      term.writeln("\r\n\x1b[1;31m[Disconnected]\x1b[0m Lab session stream closed.");
    };

    term.onData((data) => {
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(data);
      }
    });

    const handleResize = () => {
      fitAddon.fit();
      if (ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ type: "resize", cols: term.cols, rows: term.rows }));
      }
    };

    window.addEventListener("resize", handleResize);

    return () => {
      window.removeEventListener("resize", handleResize);
      ws.close();
      term.dispose();
    };
  }, [sessionId]);

  return (
    <div className="w-full h-full bg-[#090d16] rounded-lg border border-slate-800 p-2 overflow-hidden">
      <div ref={containerRef} className="w-full h-full" />
    </div>
  );
}