import { createFileRoute } from "@tanstack/react-router";

function SuiteScreen() {
  return (
    <div className="flex h-screen flex-col bg-[#0b0f19] text-[#e4e1ed]">
      <div className="flex items-center gap-3 border-b border-white/10 bg-[#13131b] px-4 py-3">
        <span className="material-symbols-outlined text-[#c0c1ff]">psychology</span>
        <h1 className="text-sm font-semibold tracking-wide">AI SUITE — Auditor · Health · FEM</h1>
      </div>
      <div className="relative flex-1">
        <iframe
          src="/bridgeai.html"
          title="AI Suite"
          className="absolute inset-0 h-full w-full bg-white"
        />
      </div>
    </div>
  );
}

export const Route = createFileRoute("/suite")({
  component: SuiteScreen,
});
