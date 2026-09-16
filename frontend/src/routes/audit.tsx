import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import { useServerFn } from "@tanstack/react-start";
import { auditStructure, droneScan, type AuditResult, type DroneReport } from "@/lib/ai-audit.functions";
import { bridgeTypeName, getDesigns, onDesignsChanged, type Design } from "@/lib/designs";

export const Route = createFileRoute("/audit")({
  component: AuditPage,
});

const sevColor = (s: string) =>
  s === "high" ? "text-rose-400 border-rose-400/40 bg-rose-500/10"
  : s === "medium" ? "text-amber-300 border-amber-300/40 bg-amber-500/10"
  : "text-emerald-300 border-emerald-400/40 bg-emerald-500/10";

const verdictColor = (v: string) =>
  v === "SAFE" || v === "PASS" ? "text-emerald-300 border-emerald-400/40 bg-emerald-500/10"
  : v === "MARGINAL" || v === "REWORK" ? "text-amber-300 border-amber-300/40 bg-amber-500/10"
  : "text-rose-300 border-rose-400/40 bg-rose-500/10";

function AuditPage() {
  const [designs, setDesigns] = useState<Design[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  useEffect(() => {
    const refresh = () => setDesigns(getDesigns());
    refresh();
    return onDesignsChanged(refresh);
  }, []);

  useEffect(() => {
    if (!selectedId && designs[0]) setSelectedId(designs[0].id);
  }, [designs, selectedId]);

  const selected = designs.find((d) => d.id === selectedId) ?? null;

  return (
    <div className="min-h-screen bg-[#0b0f19] text-[#e4e1ed] pb-24">
      <header className="sticky top-0 z-30 border-b border-white/5 bg-[#0b0f19]/80 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <span className="material-symbols-outlined text-[#c0c1ff]">verified_user</span>
            <h1 className="text-lg font-semibold tracking-tight">AI SAFETY AUDIT &middot; DRONE INSPECTION</h1>
            <span className="ml-2 rounded bg-[#c0c1ff]/15 px-2 py-0.5 text-[10px] font-mono tracking-widest text-[#c0c1ff]">GEMINI</span>
          </div>
          <Link to="/new" className="rounded-md bg-[#c0c1ff] px-3 py-1.5 text-xs font-mono font-bold tracking-widest text-[#1000a9] hover:opacity-90">
            + NEW DESIGN
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8 grid grid-cols-12 gap-6">
        <aside className="col-span-12 lg:col-span-3">
          <h2 className="font-mono text-[10px] tracking-[0.2em] text-white/50 mb-3">SELECT DESIGN</h2>
          {designs.length === 0 ? (
            <div className="rounded-lg border border-dashed border-white/10 p-6 text-sm text-white/60">
              No designs yet. <Link to="/new" className="text-[#c0c1ff] underline">Create one</Link>.
            </div>
          ) : (
            <div className="space-y-2">
              {designs.map((d) => (
                <button
                  key={d.id}
                  onClick={() => setSelectedId(d.id)}
                  className={`w-full text-left rounded-lg border px-3 py-2.5 transition-colors ${
                    d.id === selectedId
                      ? "border-[#c0c1ff]/50 bg-[#c0c1ff]/10"
                      : "border-white/5 bg-white/[0.02] hover:bg-white/5"
                  }`}
                >
                  <div className="font-mono text-[11px] text-[#c0c1ff]">#{d.id}</div>
                  <div className="text-sm font-semibold truncate">{d.name}</div>
                  <div className="text-[11px] text-white/50">{bridgeTypeName(d.type)} &middot; {d.span}m</div>
                </button>
              ))}
            </div>
          )}
        </aside>

        <section className="col-span-12 lg:col-span-9 space-y-6">
          {selected ? (
            <>
              <StructuralAudit design={selected} />
              <DroneScan design={selected} />
            </>
          ) : (
            <div className="rounded-xl border border-white/5 bg-white/[0.02] p-10 text-center text-white/60">
              Select or create a design to audit.
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function StructuralAudit({ design }: { design: Design }) {
  const run = useServerFn(auditStructure);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AuditResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const onRun = async () => {
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const r = await run({
        data: {
          name: design.name,
          type: design.type,
          span: design.span,
          material: design.material,
          adt: design.adt,
          lifespan: design.lifespan,
          safety: design.safety,
          vehicles: design.vehicles,
          vehicleSpeed: design.vehicleSpeed,
        },
      });
      setResult(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-white/5 bg-white/[0.02] p-6">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h3 className="text-base font-semibold">Structural Safety Audit</h3>
          <p className="text-xs text-white/50">Gemini reasons over geometry, material, load, and lifespan.</p>
        </div>
        <button
          onClick={onRun}
          disabled={loading}
          className="rounded-md bg-[#c0c1ff] px-4 py-2 text-xs font-mono font-bold tracking-widest text-[#1000a9] hover:opacity-90 disabled:opacity-50"
        >
          {loading ? "ANALYZING…" : result ? "RE-RUN AUDIT" : "RUN AI AUDIT"}
        </button>
      </div>

      {error && <div className="rounded-md border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</div>}
      {!result && !loading && !error && (
        <div className="rounded-md border border-white/5 bg-white/[0.02] p-4 text-sm text-white/60">
          Press <b>RUN AI AUDIT</b> to evaluate this design with Gemini.
        </div>
      )}
      {loading && <SkeletonBlock />}

      {result && (
        <div className="space-y-4">
          <div className="flex items-center gap-3 flex-wrap">
            <span className={`rounded-md border px-3 py-1 text-xs font-mono font-bold tracking-widest ${verdictColor(result.verdict)}`}>
              {result.verdict}
            </span>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-white/50">Score</span>
              <span className="font-mono text-lg font-bold text-[#c0c1ff]">{result.score}</span>
              <span className="text-white/40">/ 100</span>
            </div>
          </div>
          <p className="text-sm leading-relaxed text-white/80">{result.summary}</p>

          {result.risks?.length > 0 && (
            <div>
              <h4 className="font-mono text-[10px] tracking-[0.2em] text-white/50 mb-2">IDENTIFIED RISKS</h4>
              <div className="space-y-2">
                {result.risks.map((r, i) => (
                  <div key={i} className="rounded-md border border-white/5 bg-white/[0.02] p-3">
                    <div className="flex items-start gap-3">
                      <span className={`shrink-0 rounded border px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider ${sevColor(r.severity)}`}>
                        {r.severity}
                      </span>
                      <div>
                        <div className="text-sm font-semibold">{r.title}</div>
                        <div className="text-xs text-white/60 mt-0.5">{r.detail}</div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {result.recommendations?.length > 0 && (
            <div>
              <h4 className="font-mono text-[10px] tracking-[0.2em] text-white/50 mb-2">RECOMMENDATIONS</h4>
              <ul className="list-disc list-inside space-y-1 text-sm text-white/80">
                {result.recommendations.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

function DroneScan({ design }: { design: Design }) {
  const run = useServerFn(droneScan);
  const [loading, setLoading] = useState(false);
  const [report, setReport] = useState<DroneReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [imageDataUrl, setImageDataUrl] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);

  const onFile = (file: File | undefined) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => setImageDataUrl(typeof reader.result === "string" ? reader.result : null);
    reader.readAsDataURL(file);
    setReport(null);
    setError(null);
  };

  const onScan = async () => {
    if (!imageDataUrl) return;
    setLoading(true);
    setError(null);
    setReport(null);
    try {
      const r = await run({
        data: {
          imageDataUrl,
          context: {
            name: design.name,
            type: design.type,
            span: design.span,
            material: design.material,
            adt: design.adt,
            lifespan: design.lifespan,
            safety: design.safety,
            vehicles: design.vehicles,
            vehicleSpeed: design.vehicleSpeed,
          },
        },
      });
      setReport(r);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="rounded-xl border border-white/5 bg-white/[0.02] p-6">
      <div className="flex items-center justify-between mb-4 flex-wrap gap-3">
        <div>
          <h3 className="text-base font-semibold flex items-center gap-2">
            <span className="material-symbols-outlined text-[#c0c1ff] text-[20px]">flight</span>
            Mid-Build Drone Scan
          </h3>
          <p className="text-xs text-white/50">Upload an on-site image — Gemini Vision flags wrong / low-quality materials.</p>
        </div>
        <div className="flex gap-2">
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => onFile(e.target.files?.[0])}
          />
          <button
            onClick={() => fileRef.current?.click()}
            className="rounded-md border border-white/10 px-3 py-2 text-xs font-mono font-bold tracking-widest text-white/80 hover:bg-white/5"
          >
            UPLOAD IMAGE
          </button>
          <button
            onClick={onScan}
            disabled={!imageDataUrl || loading}
            className="rounded-md bg-[#c0c1ff] px-4 py-2 text-xs font-mono font-bold tracking-widest text-[#1000a9] hover:opacity-90 disabled:opacity-40"
          >
            {loading ? "SCANNING…" : "RUN DRONE SCAN"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-12 gap-4">
        <div className="col-span-12 md:col-span-5">
          <div className="aspect-video w-full rounded-lg border border-dashed border-white/10 bg-black/40 flex items-center justify-center overflow-hidden">
            {imageDataUrl ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img src={imageDataUrl} alt="drone capture" className="h-full w-full object-contain" />
            ) : (
              <div className="text-center text-white/40 text-xs px-6">
                <div className="material-symbols-outlined text-[40px] mb-1">photo_camera</div>
                Upload a photo from the site (concrete pour, rebar layout, weld, formwork…)
              </div>
            )}
          </div>
        </div>

        <div className="col-span-12 md:col-span-7">
          {error && <div className="rounded-md border border-rose-500/40 bg-rose-500/10 p-3 text-sm text-rose-200">{error}</div>}
          {!report && !loading && !error && (
            <div className="rounded-md border border-white/5 bg-white/[0.02] p-4 text-sm text-white/60 h-full">
              Drone report will appear here.
            </div>
          )}
          {loading && <SkeletonBlock />}
          {report && (
            <div className="space-y-3">
              <div className="flex items-center gap-3 flex-wrap">
                <span className={`rounded-md border px-3 py-1 text-xs font-mono font-bold tracking-widest ${verdictColor(report.verdict)}`}>
                  {report.verdict.replace("_", " ")}
                </span>
                <div className="flex items-center gap-2 text-sm">
                  <span className="text-white/50">Quality</span>
                  <span className="font-mono text-lg font-bold text-[#c0c1ff]">{report.qualityScore}</span>
                  <span className="text-white/40">/ 100</span>
                </div>
              </div>
              <p className="text-sm leading-relaxed text-white/80">{report.summary}</p>

              {report.issues?.length > 0 && (
                <div>
                  <h4 className="font-mono text-[10px] tracking-[0.2em] text-white/50 mb-2">DETECTED ISSUES</h4>
                  <div className="space-y-2">
                    {report.issues.map((it, i) => (
                      <div key={i} className="rounded-md border border-white/5 bg-white/[0.02] p-3">
                        <div className="flex items-start gap-3">
                          <span className={`shrink-0 rounded border px-2 py-0.5 text-[10px] font-mono uppercase tracking-wider ${sevColor(it.severity)}`}>
                            {it.severity}
                          </span>
                          <div className="min-w-0">
                            <div className="text-sm font-semibold">{it.category}</div>
                            <div className="text-xs text-white/60 mt-0.5">{it.detail}</div>
                            {it.location && <div className="text-[10px] font-mono text-white/40 mt-1">@ {it.location}</div>}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {report.recommendations?.length > 0 && (
                <div>
                  <h4 className="font-mono text-[10px] tracking-[0.2em] text-white/50 mb-2">CORRECTIVE ACTIONS</h4>
                  <ul className="list-disc list-inside space-y-1 text-sm text-white/80">
                    {report.recommendations.map((r, i) => <li key={i}>{r}</li>)}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function SkeletonBlock() {
  return (
    <div className="space-y-2 animate-pulse">
      <div className="h-4 w-1/3 rounded bg-white/10" />
      <div className="h-3 w-full rounded bg-white/5" />
      <div className="h-3 w-5/6 rounded bg-white/5" />
      <div className="h-3 w-4/6 rounded bg-white/5" />
    </div>
  );
}
