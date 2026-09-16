import { createFileRoute } from "@tanstack/react-router";

function DocsScreen() {
  return (
    <div className="flex h-screen flex-col bg-[#0b0f19] text-[#e4e1ed]">
      <div className="flex items-center gap-3 border-b border-white/10 bg-[#13131b] px-4 py-3">
        <span className="material-symbols-outlined text-[#c0c1ff]">view_in_ar</span>
        <h1 className="text-sm font-semibold tracking-wide">3D</h1>
      </div>
      <div className="relative flex-1">
        <iframe
          src="/bridgeforge.html"
          title="3D"
          className="absolute inset-0 h-full w-full bg-black"
        />
      </div>
    </div>
  );
}

export const Route = createFileRoute("/docs")({
  component: DocsScreen,
});
