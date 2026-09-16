import { useEffect, useRef } from "react";

type OnMount = (root: HTMLDivElement) => void | (() => void);

export function HtmlScreen({
  html,
  title,
  onMount,
}: {
  html: string;
  title: string;
  onMount?: OnMount;
}) {
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    document.title = title;

    // Inline <script> tags injected via innerHTML do not execute. Re-create
    // them so per-screen behavior works.
    const root = ref.current;
    if (root) {
      root.querySelectorAll("script").forEach((old) => {
        const s = document.createElement("script");
        for (const attr of Array.from(old.attributes)) s.setAttribute(attr.name, attr.value);
        // Wrap inline script bodies in an IIFE so top-level `const`/`let`
        // declarations don't collide when the screen is re-mounted.
        s.text = old.src ? old.text : `;(function(){\n${old.text}\n})();`;
        old.parentNode?.replaceChild(s, old);
      });
    }

    // Re-run tailwind CDN scan when injected HTML mounts
    const tw = (window as unknown as { tailwind?: { _reload?: () => void } }).tailwind;
    if (tw && typeof tw._reload === "function") tw._reload();

    if (root && onMount) {
      const cleanup = onMount(root);
      return typeof cleanup === "function" ? cleanup : undefined;
    }
  }, [html, title, onMount]);

  return <div ref={ref} dangerouslySetInnerHTML={{ __html: html }} />;
}
