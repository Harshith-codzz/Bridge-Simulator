import { createServerFn } from "@tanstack/react-start";

const GATEWAY = "https://ai.gateway.lovable.dev/v1/chat/completions";
const MODEL = "google/gemini-2.5-flash";

type AuditInput = {
  name: string;
  type: string;
  span: number;
  material: string;
  adt: number;
  lifespan: string;
  safety: number;
  vehicles?: number;
  vehicleSpeed?: number;
};

export type AuditResult = {
  verdict: "SAFE" | "MARGINAL" | "UNSAFE";
  score: number; // 0..100
  summary: string;
  risks: { severity: "low" | "medium" | "high"; title: string; detail: string }[];
  recommendations: string[];
};

export type DroneIssue = {
  severity: "low" | "medium" | "high";
  category: string;
  detail: string;
  location?: string;
};

export type DroneReport = {
  verdict: "PASS" | "REWORK" | "STOP_WORK";
  qualityScore: number; // 0..100
  summary: string;
  issues: DroneIssue[];
  recommendations: string[];
};

function extractJson(text: string): unknown {
  const fenced = text.match(/```(?:json)?\s*([\s\S]*?)```/);
  const raw = fenced ? fenced[1] : text;
  const start = raw.indexOf("{");
  const end = raw.lastIndexOf("}");
  if (start === -1 || end === -1) throw new Error("No JSON in model output");
  return JSON.parse(raw.slice(start, end + 1));
}

async function callGateway(body: unknown): Promise<string> {
  const key = process.env.LOVABLE_API_KEY;
  if (!key) throw new Error("Missing LOVABLE_API_KEY");
  const res = await fetch(GATEWAY, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${key}`,
    },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const t = await res.text();
    throw new Error(`Gateway ${res.status}: ${t.slice(0, 300)}`);
  }
  const json = (await res.json()) as { choices?: { message?: { content?: string } }[] };
  return json.choices?.[0]?.message?.content ?? "";
}

export const auditStructure = createServerFn({ method: "POST" })
  .inputValidator((d: AuditInput) => d)
  .handler(async ({ data }) => {
    const prompt = `You are a senior structural engineer auditing a bridge design.

Design specification:
- Name: ${data.name}
- Type: ${data.type}
- Main span: ${data.span} m
- Material: ${data.material}
- Average Daily Traffic: ${data.adt}
- Design lifespan: ${data.lifespan}
- Vehicles on bridge (live load): ${data.vehicles ?? "n/a"} at ${data.vehicleSpeed ?? "n/a"} km/h
- Heuristic safety factor (internal): ${data.safety.toFixed(2)}

Evaluate whether this design is structurally safe for the stated loading,
span-to-type compatibility, material adequacy, fatigue over the lifespan,
and dynamic effects from the moving vehicles. Be specific and technical.

Return STRICT JSON only, no prose, matching:
{
  "verdict": "SAFE" | "MARGINAL" | "UNSAFE",
  "score": <0-100 integer>,
  "summary": "<2-3 sentences>",
  "risks": [{ "severity": "low"|"medium"|"high", "title": "...", "detail": "..." }],
  "recommendations": ["...", "..."]
}`;

    const content = await callGateway({
      model: MODEL,
      messages: [
        { role: "system", content: "You are a structural engineer. Output strict JSON only." },
        { role: "user", content: prompt },
      ],
      response_format: { type: "json_object" },
    });
    return extractJson(content) as AuditResult;
  });

export const droneScan = createServerFn({ method: "POST" })
  .inputValidator((d: { imageDataUrl: string; context?: AuditInput }) => d)
  .handler(async ({ data }) => {
    const ctx = data.context
      ? `Design context:\n- Type: ${data.context.type}\n- Span: ${data.context.span}m\n- Specified material: ${data.context.material}\n- Lifespan: ${data.context.lifespan}\n`
      : "No design context provided.";

    const prompt = `You are an autonomous drone inspector scanning a bridge MID-CONSTRUCTION.

${ctx}

Examine the attached image and identify:
1) Material defects (cracks, rust, honeycombing, voids, spalling, corrosion)
2) Wrong-material usage (e.g. low-grade steel/concrete where high-grade specified)
3) Workmanship problems (misalignment, missing fasteners, weld defects, poor formwork)
4) Anything else that endangers structural integrity

Return STRICT JSON only:
{
  "verdict": "PASS" | "REWORK" | "STOP_WORK",
  "qualityScore": <0-100>,
  "summary": "<2-3 sentences>",
  "issues": [{ "severity": "low"|"medium"|"high", "category": "...", "detail": "...", "location": "<where in image>" }],
  "recommendations": ["...", "..."]
}`;

    const content = await callGateway({
      model: MODEL,
      messages: [
        { role: "system", content: "You are a structural inspection AI. Output strict JSON only." },
        {
          role: "user",
          content: [
            { type: "text", text: prompt },
            { type: "image_url", image_url: { url: data.imageDataUrl } },
          ],
        },
      ],
      response_format: { type: "json_object" },
    });
    return extractJson(content) as DroneReport;
  });
