import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useCallback } from "react";
import { HtmlScreen } from "@/components/HtmlScreen";
import { wireNew } from "@/lib/screen-wiring";
import html from "@/screens/new.html?raw";

function NewScreen() {
  const navigate = useNavigate();
  const onMount = useCallback(
    (root: HTMLDivElement) => wireNew(root, navigate),
    [navigate],
  );
  return <HtmlScreen html={html} title="BridgeAI — New Design" onMount={onMount} />;
}

export const Route = createFileRoute("/new")({
  component: NewScreen,
});
