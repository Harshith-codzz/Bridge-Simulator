import { createFileRoute } from "@tanstack/react-router";
import { useEffect } from "react";

function BridgeSimulatorScreen() {
  useEffect(() => {
    // Open in a new top-level tab so it escapes any embedding iframe (e.g. the Lovable editor preview).
    window.open("/bridgeforge.html", "_blank", "noopener,noreferrer");
  }, []);

  return (
    <div className="flex h-screen flex-col items-center justify-center bg-[#0b0f19] px-6 text-center text-[#e4e1ed]">
      <span className="material-symbols-outlined text-5xl text-[#c0c1ff]">view_in_ar</span>
      <h1 className="mt-4 text-xl font-semibold tracking-wide">BRIDGE SIMULATOR</h1>
      <p className="mt-2 max-w-md text-sm opacity-70">
        The simulator opens in a new browser tab so it runs full-screen in your project — not inside the editor preview.
      </p>
      <a
        href="/bridgeforge.html"
        target="_blank"
        rel="noopener noreferrer"
        className="mt-6 inline-flex items-center gap-2 rounded-lg bg-[#c0c1ff] px-5 py-2.5 text-sm font-semibold text-[#1000a9] hover:opacity-90"
      >
        <span className="material-symbols-outlined" style={{ fontSize: 18 }}>open_in_new</span>
        Launch Bridge Simulator
      </a>
    </div>
  );
}

export const Route = createFileRoute("/bridge_simulator")({
  component: BridgeSimulatorScreen,
});
