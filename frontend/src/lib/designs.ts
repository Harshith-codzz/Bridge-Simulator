export type Design = {
  id: string;
  name: string;
  type: string;
  span: number;
  material: string;
  adt: number;
  lifespan: string;
  safety: number; // 0..1
  vehicles?: number;
  vehicleSpeed?: number; // km/h
  createdAt: number;
};

const KEY = "bridgeai_designs";
const EVT = "bridgeai:designs-changed";

export function getDesigns(): Design[] {
  if (typeof window === "undefined") return [];
  try {
    return JSON.parse(localStorage.getItem(KEY) || "[]") as Design[];
  } catch {
    return [];
  }
}

export function addDesign(d: Omit<Design, "id" | "createdAt"> & { id?: string }): Design {
  const all = getDesigns();
  const entry: Design = {
    ...d,
    id: d.id ?? `BA-${Math.floor(1000 + Math.random() * 9000)}`,
    createdAt: Date.now(),
  };
  all.unshift(entry);
  localStorage.setItem(KEY, JSON.stringify(all));
  window.dispatchEvent(new Event(EVT));
  return entry;
}

export function onDesignsChanged(cb: () => void): () => void {
  window.addEventListener(EVT, cb);
  window.addEventListener("storage", cb);
  return () => {
    window.removeEventListener(EVT, cb);
    window.removeEventListener("storage", cb);
  };
}

export function safetyLabel(safety: number): { text: string; color: string; dot: string } {
  if (safety >= 0.9) return { text: `Optimal (${safety.toFixed(2)})`, color: "text-green-400", dot: "bg-green-400" };
  if (safety >= 0.75) return { text: `Caution (${safety.toFixed(2)})`, color: "text-yellow-400", dot: "bg-yellow-400" };
  return { text: `Critical (${safety.toFixed(2)})`, color: "text-rose-500", dot: "bg-rose-500 pulse-critical" };
}

export function bridgeTypeName(type: string): string {
  const t = type.toLowerCase();
  if (t.startsWith("susp")) return "Suspension";
  if (t.startsWith("cable")) return "Cable-Stayed";
  if (t.startsWith("arch")) return "Arch";
  if (t.startsWith("truss")) return "Truss";
  if (t.startsWith("cant")) return "Cantilever";
  if (t.startsWith("draw")) return "Drawbridge";
  if (t === "beam-down") return "Inverted Beam";
  return "Beam";
}
