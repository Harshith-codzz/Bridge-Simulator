import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useCallback } from "react";
import { HtmlScreen } from "@/components/HtmlScreen";
import { wireAnalysis } from "@/lib/screen-wiring";
import html from "@/screens/analysis.html?raw";

function AnalysisScreen() {
  const navigate = useNavigate();
  const onMount = useCallback(
    (root: HTMLDivElement) => wireAnalysis(root, navigate),
    [navigate],
  );
  return <HtmlScreen html={html} title="BridgeAI — Analysis" onMount={onMount} />;
}

export const Route = createFileRoute("/analysis")({
  component: AnalysisScreen,
});
