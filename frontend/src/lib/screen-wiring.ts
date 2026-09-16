import type { useNavigate } from "@tanstack/react-router";
import { addDesign, bridgeTypeName, getDesigns, onDesignsChanged, safetyLabel, type Design } from "./designs";

type Nav = ReturnType<typeof useNavigate>;

const SIDEBAR_MAP: Record<string, string> = {
  dashboard: "/",
  add_box: "/new",
  history: "/history",
  health_and_safety: "/analysis",
  add: "/new",
};

function wireSidebar(root: HTMLElement, navigate: Nav) {
  root.querySelectorAll("button").forEach((btn) => {
    const icon = btn.querySelector(".material-symbols-outlined");
    const name = icon?.textContent?.trim();
    if (name && SIDEBAR_MAP[name]) {
      btn.addEventListener("click", (e) => {
        e.preventDefault();
        navigate({ to: SIDEBAR_MAP[name] });
      });
    }
  });
}

export function wireHome(root: HTMLElement, navigate: Nav): () => void {
  wireSidebar(root, navigate);

  root.querySelectorAll("button").forEach((btn) => {
    const t = btn.textContent?.trim() ?? "";
    if (t === "RUN NEW SIMULATION") {
      btn.addEventListener("click", () => navigate({ to: "/new" }));
    } else if (t === "VIEW ALL PROJECTS" || t === "VIEW ALL HISTORY") {
      btn.addEventListener("click", () => navigate({ to: "/history" }));
    } else if (t === "GET STARTED") {
      btn.addEventListener("click", () => navigate({ to: "/new" }));
    }
  });

  const refresh = () => {
    const designs = getDesigns();
    const n = designs.length;

    const findStat = (label: string) => {
      const lbl = Array.from(root.querySelectorAll("span.font-label-caps")).find(
        (s) => s.textContent?.trim() === label,
      );
      return lbl?.closest(".glass-card")?.querySelector<HTMLElement>(".font-display-lg");
    };

    const total = findStat("TOTAL DESIGNS");
    if (total) total.textContent = String(1284 + n);

    const sims = findStat("SIMULATIONS RUN");
    if (sims) sims.textContent = String(42501 + n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");

    const safety = findStat("AVG SAFETY SCORE");
    if (safety) {
      const localAvg = n
        ? designs.reduce((a, d) => a + d.safety, 0) / n
        : 0.968;
      const blended = n ? (0.968 + localAvg) / 2 : 0.968;
      safety.innerHTML = `${(blended * 100).toFixed(1)}<span class="text-headline-md">%</span>`;
    }

    // Recent Activity: prepend a card per recent design (latest 3)
    const activityList = root.querySelector(".space-y-1");
    if (activityList) {
      activityList.querySelectorAll("[data-userdesign]").forEach((el) => el.remove());
      designs.slice(0, 3).forEach((d) => {
        const el = document.createElement("div");
        el.setAttribute("data-userdesign", "1");
        el.className = "p-4 rounded-lg hover:bg-white/5 transition-colors group cursor-pointer";
        const safe = safetyLabel(d.safety);
        const ago = timeAgo(d.createdAt);
        el.innerHTML = `
          <div class="flex justify-between items-start mb-1">
            <span class="font-body-md text-white group-hover:text-primary transition-colors">New Simulation: #${d.id}</span>
            <span class="font-data-mono text-[10px] text-on-surface-variant">${ago}</span>
          </div>
          <p class="font-body-md text-sm text-on-surface-variant">${d.name} • ${bridgeTypeName(d.type)} • span ${d.span}m</p>
          <div class="mt-2 flex gap-2">
            <span class="px-2 py-0.5 bg-primary/10 ${safe.color} font-label-caps text-[9px] rounded uppercase">${safe.text}</span>
          </div>`;
        activityList.insertBefore(el, activityList.firstChild);
      });
    }
  };

  refresh();
  return onDesignsChanged(refresh);
}

export function wireNew(root: HTMLElement, navigate: Nav): () => void {
  wireSidebar(root, navigate);

  const nextBtn = root.querySelector<HTMLButtonElement>("#nextBtn");
  if (nextBtn) {
    nextBtn.addEventListener(
      "click",
      (e) => {
        const label = nextBtn.textContent?.trim() ?? "";
        if (label.startsWith("INITIALIZE") || label.includes("PROCESSING")) {
          e.stopImmediatePropagation();
          e.preventDefault();

          const spanInput = root.querySelector<HTMLInputElement>("#mainSpan");
          const typeSelect = root.querySelector<HTMLSelectElement>("#bridgeType");
          const selects = root.querySelectorAll<HTMLSelectElement>("select");
          const numberInputs = root.querySelectorAll<HTMLInputElement>('input[type="number"]');

          const span = Number(spanInput?.value) || 100;
          const type = typeSelect?.value || "beam";
          // Heuristics: find material/lifespan/adt from remaining selects/inputs
          let material = "Structural Steel";
          let lifespan = "100 Years";
          selects.forEach((s) => {
            const opt = s.options[s.selectedIndex]?.text ?? "";
            if (/year/i.test(opt)) lifespan = opt;
            else if (s !== typeSelect && opt) material = opt;
          });
          let adt = 120000;
          numberInputs.forEach((i) => {
            if (i !== spanInput) {
              const v = Number(i.value);
              if (v) adt = v;
            }
          });

          // Score: penalize beam>80m, arch>200m a bit
          let safety = 0.93 - Math.random() * 0.08;
          if (type === "beam" && span > 80) safety -= 0.15;
          if (type === "arch" && span > 200) safety -= 0.1;
          safety = Math.max(0.3, Math.min(0.99, safety));

          nextBtn.innerHTML =
            '<span class="material-symbols-outlined animate-spin mr-2">refresh</span> PROCESSING...';

          const vehicles = Math.max(1, Number(root.querySelector<HTMLInputElement>("#vehicleCount")?.value) || 6);
          const vehicleSpeed = Math.max(0, Number(root.querySelector<HTMLInputElement>("#vehicleSpeed")?.value) || 60);

          window.setTimeout(() => {
            addDesign({
              name: `${bridgeTypeName(type)} Bridge ${new Date().toLocaleDateString()}`,
              type,
              span,
              material,
              adt,
              lifespan,
              safety,
              vehicles,
              vehicleSpeed,
            });
            navigate({ to: "/analysis" });
          }, 1200);
        }
      },
      true,
    );
  }

  return () => {};
}

export function wireHistory(root: HTMLElement, navigate: Nav): () => void {
  wireSidebar(root, navigate);

  const grid = root.querySelector(".technical-scroll");
  const refresh = () => {
    if (!grid) return;
    grid.querySelectorAll("[data-userdesign]").forEach((el) => el.remove());
    const designs = getDesigns();
    designs.forEach((d) => {
      const safe = safetyLabel(d.safety);
      const el = document.createElement("div");
      el.setAttribute("data-userdesign", "1");
      el.className =
        "grid grid-cols-[48px_120px_1fr_120px_140px_160px_120px] items-center px-6 py-5 hover:bg-white/[0.02] transition-colors group bg-primary/5";
      el.innerHTML = `
        <div class="flex items-center justify-center">
          <input class="row-checkbox rounded border-white/20 bg-transparent text-primary focus:ring-primary/20 transition-all cursor-pointer" type="checkbox"/>
        </div>
        <div class="font-data-mono text-primary text-sm">#${d.id}</div>
        <div class="flex flex-col">
          <span class="text-on-surface font-bold">${escapeHtml(d.name)}</span>
          <span class="text-xs text-on-surface-variant opacity-60">${bridgeTypeName(d.type)} • ADT ${d.adt.toLocaleString()} • ${d.lifespan}</span>
        </div>
        <div class="font-data-mono text-on-surface-variant">${d.span.toFixed(2)}</div>
        <div>
          <span class="px-2 py-1 rounded bg-surface-container text-on-surface text-[10px] font-label-caps border border-white/5">${escapeHtml(d.material)}</span>
        </div>
        <div class="flex items-center gap-x-2">
          <span class="w-2 h-2 rounded-full ${safe.dot}"></span>
          <span class="font-label-caps ${safe.color} text-[10px]">${safe.text}</span>
        </div>
        <div class="flex justify-end gap-x-2 opacity-0 group-hover:opacity-100 transition-opacity">
          <button data-view="${d.id}" class="p-2 text-on-surface-variant hover:text-primary transition-colors"><span class="material-symbols-outlined text-[18px]">visibility</span></button>
        </div>`;
      grid.insertBefore(el, grid.firstChild);
    });
    grid.querySelectorAll<HTMLButtonElement>("[data-view]").forEach((b) =>
      b.addEventListener("click", () => navigate({ to: "/analysis" })),
    );

    // Update "Showing X of Y" footer
    const countLabel = root.querySelector("span.text-xs.text-on-surface-variant.opacity-60");
    if (countLabel) {
      const baseShown = 4;
      const baseTotal = 128;
      countLabel.textContent = `Showing ${baseShown + designs.length} of ${baseTotal + designs.length} results`;
    }
  };

  refresh();
  return onDesignsChanged(refresh);
}

export function wireAnalysis(root: HTMLElement, navigate: Nav): () => void {
  wireSidebar(root, navigate);

  const refresh = () => {
    const designs = getDesigns();
    const latest = designs[0];

    // Inject "USER SIMULATIONS" badge in the header next to V2.4 PRO
    const proBadge = Array.from(root.querySelectorAll("span")).find(
      (s) => s.textContent?.trim() === "V2.4 PRO",
    );
    if (proBadge) {
      const existing = root.querySelector("[data-userbadge]");
      const text = `${designs.length} USER SIMS`;
      if (existing) {
        existing.textContent = text;
      } else {
        const b = document.createElement("span");
        b.setAttribute("data-userbadge", "1");
        b.className =
          "font-label-caps text-label-caps bg-primary/20 px-2 py-0.5 rounded text-primary ml-2";
        b.textContent = text;
        proBadge.parentElement?.appendChild(b);
      }
    }

    if (!latest) return;

    // Update Key Performance values from the latest design
    const kpiLabels = root.querySelectorAll<HTMLElement>(".font-label-caps.text-\\[10px\\]");
    kpiLabels.forEach((lbl) => {
      const t = lbl.textContent?.trim();
      const value = lbl.parentElement?.querySelector<HTMLElement>(".font-headline-md");
      if (!value) return;
      if (t === "MAX LOAD") {
        value.innerHTML = `${(latest.adt / 1000).toFixed(1)}K <span class="text-body-md opacity-60">kN</span>`;
      } else if (t === "WIND TOLERANCE") {
        value.innerHTML = `${Math.round(80 + latest.safety * 80)} <span class="text-body-md opacity-60">km/h</span>`;
      } else if (t === "DURABILITY SCORE") {
        value.textContent = `${Math.round(latest.safety * 100)}%`;
      }
    });

    // Update AXIAL_LOAD overlay
    const overlay = Array.from(root.querySelectorAll<HTMLElement>("div.font-data-mono")).find((d) =>
      d.textContent?.includes("AXIAL_LOAD_REALTIME"),
    );
    if (overlay) {
      overlay.textContent = `AXIAL_LOAD_REALTIME: ${(latest.adt / latest.span / 100).toFixed(1)}kN/m²`;
    }

    // Swap in a custom bridge simulation reflecting the latest design.
    renderBridgeSimulation(root, latest);
  };

  refresh();
  return onDesignsChanged(refresh);
}

function timeAgo(ts: number): string {
  const diff = Math.max(0, Date.now() - ts);
  const m = Math.floor(diff / 60000);
  if (m < 1) return "JUST NOW";
  if (m < 60) return `${m}M AGO`;
  const h = Math.floor(m / 60);
  if (h < 24) return `${h}H AGO`;
  return `${Math.floor(h / 24)}D AGO`;
}

function escapeHtml(s: string): string {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]!));
}



type SimState = { raf: number; canvas: HTMLCanvasElement };
const SIM_KEY = "__bridgeSim";

function renderBridgeSimulation(root: HTMLElement, latest: Design) {
  const canvas = root.querySelector<HTMLCanvasElement>("#bridgeCanvas");
  if (!canvas) return;

  const w = window as unknown as Record<string, SimState | undefined>;
  const prev = w[SIM_KEY];
  if (prev) cancelAnimationFrame(prev.raf);

  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const resize = () => {
    const r = canvas.getBoundingClientRect();
    const dpr = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.floor(r.width * dpr));
    canvas.height = Math.max(1, Math.floor(r.height * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };
  resize();
  const onResize = () => resize();
  window.addEventListener("resize", onResize);

  const type = latest.type.toLowerCase();
  const safety = latest.safety;
  const stress = 1 - safety;
  const loadFactor = Math.min(1.5, latest.adt / 120000);
  const safeColor = safety >= 0.9 ? "#4ade80" : safety >= 0.75 ? "#fbbf24" : "#fb7185";

  const start = performance.now();
  const state: SimState = { raf: 0, canvas };
  w[SIM_KEY] = state;

  const draw = (now: number) => {
    const t = (now - start) / 1000;
    const W = canvas.clientWidth;
    const H = canvas.clientHeight;
    ctx.clearRect(0, 0, W, H);

    // Grid
    ctx.strokeStyle = "rgba(192,193,255,0.06)";
    ctx.lineWidth = 1;
    for (let x = 0; x < W; x += 32) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (let y = 0; y < H; y += 32) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }

    const padX = 60;
    const deckY = H * 0.62;
    const deckW = W - padX * 2;
    const wave = 0;
    const peakDeflection = (4 + stress * 18) * loadFactor;
    const towerH = H * 0.42;
    const towerY = deckY - towerH;

    // Deck
    ctx.strokeStyle = safeColor;
    ctx.lineWidth = 3;
    ctx.beginPath();
    for (let i = 0; i <= 24; i++) {
      const k = i / 24;
      const x = padX + deckW * k;
      const y = deckY + Math.sin(k * Math.PI) * wave;
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    }
    ctx.stroke();

    // Piers
    ctx.fillStyle = "rgba(199,196,215,0.7)";
    ctx.fillRect(padX - 6, deckY, 12, H - deckY - 10);
    ctx.fillRect(W - padX - 6, deckY, 12, H - deckY - 10);

    if (type.startsWith("susp")) {
      const t1x = padX + deckW * 0.22;
      const t2x = padX + deckW * 0.78;
      ctx.fillStyle = "#c0c1ff";
      ctx.fillRect(t1x - 4, towerY, 8, deckY - towerY);
      ctx.fillRect(t2x - 4, towerY, 8, deckY - towerY);
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = 0; i <= 60; i++) {
        const k = i / 60;
        const x = t1x + (t2x - t1x) * k;
        const sag = Math.sin(k * Math.PI) * (deckY - towerY - 10);
        const y = towerY + sag * 0.9 + Math.sin(t * 2 + k * 6) * stress * 4;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(padX, deckY); ctx.lineTo(t1x, towerY);
      ctx.moveTo(W - padX, deckY); ctx.lineTo(t2x, towerY);
      ctx.stroke();
      ctx.strokeStyle = "rgba(192,193,255,0.5)";
      ctx.lineWidth = 1;
      for (let i = 1; i < 20; i++) {
        const k = i / 20;
        const x = t1x + (t2x - t1x) * k;
        const topY = towerY + Math.sin(k * Math.PI) * (deckY - towerY - 10) * 0.9;
        const deckBend = Math.sin(((x - padX) / deckW) * Math.PI) * wave;
        ctx.beginPath(); ctx.moveTo(x, topY); ctx.lineTo(x, deckY + deckBend); ctx.stroke();
      }
    } else if (type.startsWith("cable")) {
      const tx = padX + deckW * 0.5;
      ctx.fillStyle = "#c0c1ff";
      ctx.fillRect(tx - 5, towerY, 10, deckY - towerY);
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 1.5;
      for (let i = 1; i <= 8; i++) {
        const k = i / 9;
        const lx = padX + deckW * (0.5 - 0.45 * k);
        const rx = padX + deckW * (0.5 + 0.45 * k);
        const dy = Math.sin(t * 2 + k * 3) * stress * 3;
        ctx.beginPath(); ctx.moveTo(tx, towerY + 4); ctx.lineTo(lx, deckY + dy); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(tx, towerY + 4); ctx.lineTo(rx, deckY + dy); ctx.stroke();
      }
    } else if (type.startsWith("arch")) {
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 3;
      ctx.beginPath();
      for (let i = 0; i <= 60; i++) {
        const k = i / 60;
        const x = padX + deckW * k;
        const y = deckY - Math.sin(k * Math.PI) * (H * 0.35) + Math.sin(t * 2 + k * 4) * stress * 3;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      ctx.strokeStyle = "rgba(192,193,255,0.5)";
      ctx.lineWidth = 1;
      for (let i = 1; i < 12; i++) {
        const k = i / 12;
        const x = padX + deckW * k;
        const ay = deckY - Math.sin(k * Math.PI) * (H * 0.35);
        const deckBend = Math.sin(k * Math.PI) * wave;
        ctx.beginPath(); ctx.moveTo(x, ay); ctx.lineTo(x, deckY + deckBend); ctx.stroke();
      }
    } else if (type.startsWith("truss")) {
      const trussH = 40;
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 1.5;
      const panels = 10;
      for (let i = 0; i < panels; i++) {
        const x1 = padX + (deckW * i) / panels;
        const x2 = padX + (deckW * (i + 1)) / panels;
        const b1 = Math.sin((i / panels) * Math.PI) * wave;
        const b2 = Math.sin(((i + 1) / panels) * Math.PI) * wave;
        ctx.beginPath(); ctx.moveTo(x1, deckY - trussH + b1); ctx.lineTo(x2, deckY - trussH + b2); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x1, deckY + b1); ctx.lineTo(x1, deckY - trussH + b1); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(x1, deckY + b1); ctx.lineTo(x2, deckY - trussH + b2); ctx.stroke();
      }
      ctx.beginPath();
      ctx.moveTo(W - padX, deckY - trussH); ctx.lineTo(W - padX, deckY);
      ctx.stroke();
    } else if (type.startsWith("cant")) {
      // Cantilever: two arms extending from piers meeting at center with a suspended span
      const pierL = padX + deckW * 0.28;
      const pierR = padX + deckW * 0.72;
      ctx.fillStyle = "#c0c1ff";
      ctx.fillRect(pierL - 6, deckY, 12, H - deckY - 10);
      ctx.fillRect(pierR - 6, deckY, 12, H - deckY - 10);
      // Upper chord arms
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 2;
      const armH = 38;
      ctx.beginPath();
      ctx.moveTo(padX, deckY);
      ctx.lineTo(pierL, deckY - armH);
      ctx.lineTo(pierR, deckY - armH);
      ctx.lineTo(W - padX, deckY);
      ctx.stroke();
      // Diagonals
      ctx.strokeStyle = "rgba(192,193,255,0.55)";
      ctx.lineWidth = 1;
      for (let i = 0; i <= 6; i++) {
        const k = i / 6;
        const lx = padX + (pierL - padX) * k;
        const ly = deckY - armH * k;
        ctx.beginPath(); ctx.moveTo(lx, deckY); ctx.lineTo(lx, ly); ctx.stroke();
        const rx = pierR + (W - padX - pierR) * k;
        const ry = deckY - armH * (1 - k);
        ctx.beginPath(); ctx.moveTo(rx, deckY); ctx.lineTo(rx, ry); ctx.stroke();
      }
    } else if (type.startsWith("draw")) {
      // Bascule drawbridge: two leaves hinged at the piers, opening upward
      const openAngle = (Math.sin(t * 0.6) * 0.5 + 0.5) * (Math.PI / 2.2); // 0..~80°
      const leafLen = deckW / 2 - 6;
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 4;
      // Left leaf hinged at (padX, deckY)
      ctx.save();
      ctx.translate(padX, deckY);
      ctx.rotate(-openAngle);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(leafLen, 0); ctx.stroke();
      ctx.fillStyle = "rgba(192,193,255,0.15)";
      ctx.fillRect(0, -6, leafLen, 6);
      ctx.restore();
      // Right leaf hinged at (W - padX, deckY)
      ctx.save();
      ctx.translate(W - padX, deckY);
      ctx.rotate(openAngle);
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(-leafLen, 0); ctx.stroke();
      ctx.fillStyle = "rgba(192,193,255,0.15)";
      ctx.fillRect(-leafLen, -6, leafLen, 6);
      ctx.restore();
      // Hinge markers
      ctx.fillStyle = "#fbbf24";
      ctx.beginPath(); ctx.arc(padX, deckY, 4, 0, Math.PI * 2); ctx.fill();
      ctx.beginPath(); ctx.arc(W - padX, deckY, 4, 0, Math.PI * 2); ctx.fill();
    } else if (type === "beam-down") {
      // Beams hanging down beneath the deck (inverted beam supports)
      ctx.strokeStyle = "rgba(192,193,255,0.55)";
      ctx.lineWidth = 1.5;
      const beams = 8;
      for (let i = 0; i <= beams; i++) {
        const k = i / beams;
        const x = padX + deckW * k;
        const dropY = deckY + 26 + Math.sin(k * Math.PI) * 14;
        ctx.beginPath(); ctx.moveTo(x, deckY); ctx.lineTo(x, dropY); ctx.stroke();
      }
      // Lower chord
      ctx.strokeStyle = safeColor;
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let i = 0; i <= beams; i++) {
        const k = i / beams;
        const x = padX + deckW * k;
        const dropY = deckY + 26 + Math.sin(k * Math.PI) * 14;
        if (i === 0) ctx.moveTo(x, dropY); else ctx.lineTo(x, dropY);
      }
      ctx.stroke();
    } else {
      ctx.strokeStyle = "rgba(192,193,255,0.4)";
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(padX, deckY + 8); ctx.lineTo(W - padX, deckY + 8); ctx.stroke();
    }

    // Moving vehicles (count + speed from design)
    const vehicleCount = Math.max(1, latest.vehicles ?? 1);
    const vehicleSpeed = Math.max(0, latest.vehicleSpeed ?? 60);
    const pxPerSec = vehicleSpeed * 1.6; // visual scale
    if (!type.startsWith("draw")) {
      for (let n = 0; n < vehicleCount; n++) {
        const offset = (n / vehicleCount) * deckW;
        const vx = padX + (((t * pxPerSec) + offset) % deckW);
        const vk = (vx - padX) / deckW;
        const vy = deckY + Math.sin(vk * Math.PI) * wave - 10;
        ctx.fillStyle = "#c0c1ff";
        ctx.fillRect(vx - 12, vy - 8, 24, 8);
        ctx.fillStyle = "#1f1f27";
        ctx.beginPath(); ctx.arc(vx - 8, vy + 1, 2.5, 0, Math.PI * 2); ctx.fill();
        ctx.beginPath(); ctx.arc(vx + 8, vy + 1, 2.5, 0, Math.PI * 2); ctx.fill();
      }
    }

    // HUD
    ctx.fillStyle = "rgba(192,193,255,0.85)";
    ctx.font = "11px 'JetBrains Mono', monospace";
    ctx.fillText(`TYPE: ${type.toUpperCase()}  SPAN: ${latest.span}m  SAFETY: ${(safety * 100).toFixed(1)}%`, 12, 18);
    ctx.fillText(`DEFLECTION: ${peakDeflection.toFixed(1)}px  LOAD: ${(loadFactor * 100).toFixed(0)}%`, 12, 34);
    ctx.fillText(`VEHICLES: ${vehicleCount}  SPEED: ${vehicleSpeed} km/h`, 12, 50);

    state.raf = requestAnimationFrame(draw);
  };

  state.raf = requestAnimationFrame(draw);

  const obs = new MutationObserver(() => {
    if (!document.body.contains(canvas)) {
      cancelAnimationFrame(state.raf);
      window.removeEventListener("resize", onResize);
      obs.disconnect();
    }
  });
  obs.observe(document.body, { childList: true, subtree: true });
}



