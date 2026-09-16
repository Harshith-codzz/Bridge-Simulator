import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useCallback } from "react";
import { HtmlScreen } from "@/components/HtmlScreen";
import { wireHistory } from "@/lib/screen-wiring";
import html from "@/screens/history.html?raw";

function HistoryScreen() {
  const navigate = useNavigate();
  const onMount = useCallback(
    (root: HTMLDivElement) => wireHistory(root, navigate),
    [navigate],
  );
  return <HtmlScreen html={html} title="BridgeAI — History" onMount={onMount} />;
}

export const Route = createFileRoute("/history")({
  component: HistoryScreen,
});
