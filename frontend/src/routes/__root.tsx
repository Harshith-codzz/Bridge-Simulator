import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Outlet,
  Link,
  createRootRouteWithContext,
  useRouter,
  HeadContent,
  Scripts,
} from "@tanstack/react-router";
import { useEffect, type ReactNode } from "react";

import appCss from "../styles.css?url";
import { reportLovableError } from "../lib/lovable-error-reporting";

const tailwindConfig = `tailwind.config = {
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        "surface-tint":"#c0c1ff","surface-container-highest":"#34343d","on-secondary":"#3c0091",
        "inverse-primary":"#494bd6","secondary-container":"#571bc1","surface-container":"#1f1f27",
        "on-background":"#e4e1ed","surface-container-high":"#292932","secondary-fixed":"#e9ddff",
        "on-primary-container":"#0d0096","inverse-surface":"#e4e1ed","on-tertiary-fixed-variant":"#703700",
        "on-error-container":"#ffdad6","tertiary-fixed-dim":"#ffb783","primary":"#c0c1ff",
        "on-secondary-fixed-variant":"#5516be","on-tertiary":"#4f2500","on-surface":"#e4e1ed",
        "secondary-fixed-dim":"#d0bcff","surface-container-lowest":"#0d0d15","on-primary-fixed-variant":"#2f2ebe",
        "on-surface-variant":"#c7c4d7","surface":"#13131b","on-secondary-container":"#c4abff",
        "outline":"#908fa0","on-tertiary-fixed":"#301400","error-container":"#93000a",
        "primary-fixed-dim":"#c0c1ff","on-error":"#690005","surface-variant":"#34343d",
        "on-secondary-fixed":"#23005c","error":"#ffb4ab","tertiary-fixed":"#ffdcc5",
        "outline-variant":"#464554","secondary":"#d0bcff","inverse-on-surface":"#303038",
        "surface-bright":"#393841","tertiary":"#ffb783","tertiary-container":"#d97721",
        "on-tertiary-container":"#452000","primary-container":"#8083ff","primary-fixed":"#e1e0ff",
        "surface-dim":"#13131b","on-primary":"#1000a9","background":"#13131b",
        "surface-container-low":"#1b1b23","on-primary-fixed":"#07006c"
      },
      borderRadius: { DEFAULT:"0.125rem", lg:"0.25rem", xl:"0.5rem", full:"0.75rem" },
      spacing: { lg:"40px", xs:"8px", gutter:"20px", md:"24px", sm:"16px", xl:"64px", base:"4px" },
      fontFamily: {
        "headline-lg":["Geist"],"headline-md":["Geist"],"headline-sm":["Geist"],
        "data-mono":["JetBrains Mono"],"label-caps":["JetBrains Mono"],
        "body-md":["Geist"],"body-lg":["Geist"],"display-lg":["Geist"]
      },
      fontSize: {
        "headline-lg":["32px",{lineHeight:"1.2",letterSpacing:"-0.02em",fontWeight:"600"}],
        "headline-md":["24px",{lineHeight:"1.3",fontWeight:"600"}],
        "headline-sm":["20px",{lineHeight:"1.3",fontWeight:"600"}],
        "data-mono":["13px",{lineHeight:"1.4",letterSpacing:"-0.01em",fontWeight:"500"}],
        "label-caps":["11px",{lineHeight:"1",letterSpacing:"0.08em",fontWeight:"700"}],
        "body-md":["14px",{lineHeight:"1.5",fontWeight:"400"}],
        "body-lg":["16px",{lineHeight:"1.6",fontWeight:"400"}],
        "display-lg":["48px",{lineHeight:"1.1",letterSpacing:"-0.04em",fontWeight:"700"}]
      }
    }
  }
};`;

function NotFoundComponent() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#0b0f19] px-4 text-[#e4e1ed]">
      <div className="max-w-md text-center">
        <h1 className="text-7xl font-bold">404</h1>
        <p className="mt-2 text-sm opacity-70">This screen doesn't exist.</p>
        <div className="mt-6">
          <Link to="/" className="inline-flex rounded-md bg-[#c0c1ff] px-4 py-2 text-sm font-medium text-[#1000a9]">Go home</Link>
        </div>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: { error: Error; reset: () => void }) {
  console.error(error);
  const router = useRouter();
  useEffect(() => { reportLovableError(error, { boundary: "tanstack_root_error_component" }); }, [error]);
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#0b0f19] px-4 text-[#e4e1ed]">
      <div className="max-w-md text-center">
        <h1 className="text-xl font-semibold">This page didn't load</h1>
        <div className="mt-6 flex justify-center gap-2">
          <button onClick={() => { router.invalidate(); reset(); }} className="rounded-md bg-[#c0c1ff] px-4 py-2 text-sm font-medium text-[#1000a9]">Try again</button>
        </div>
      </div>
    </div>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: "Bridge Simulator And Management" },
      { name: "description", content: "Neural-enhanced bridge engineering, simulation, and safety analysis." },
    ],
    links: [
      { rel: "stylesheet", href: appCss },
      { rel: "stylesheet", href: "https://fonts.googleapis.com/css2?family=Geist:wght@100..900&family=JetBrains+Mono:wght@100..900&family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" },
    ],
    scripts: [
      { children: tailwindConfig },
      { src: "https://cdn.tailwindcss.com?plugins=forms,container-queries" },
    ],
  }),
  shellComponent: RootShell,
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootShell({ children }: { children: ReactNode }) {
  return (
    <html lang="en" className="dark">
      <head><HeadContent /></head>
      <body style={{ backgroundColor: "#0b0f19", color: "#e4e1ed" }}>
        {children}
        <Scripts />
      </body>
    </html>
  );
}

function RouteJump() {
  const links = [
    { to: "/", label: "DASHBOARD", icon: "dashboard" },
    { to: "/new", label: "NEW DESIGN", icon: "add_box" },
    { to: "/history", label: "HISTORY", icon: "history" },
    { to: "/analysis", label: "ANALYSIS", icon: "analytics" },
    { to: "/audit", label: "AI AUDIT", icon: "verified_user" },
    { to: "/suite", label: "AI SUITE", icon: "psychology" },
  ] as const;
  const itemCls = "flex flex-col items-center rounded-lg px-3 py-2 transition-colors";
  const labelStyle = { fontFamily:"JetBrains Mono", fontSize:9, letterSpacing:"0.08em", fontWeight:700, marginTop:2 } as const;
  return (
    <div style={{ position:"fixed", bottom:16, right:16, zIndex:100 }}
      className="flex gap-2 rounded-xl border border-white/10 bg-black/60 p-2 backdrop-blur-xl shadow-2xl">
      {links.map(l => (
        <Link key={l.to} to={l.to}
          activeOptions={{ exact: true }}
          activeProps={{ className: "bg-[#c0c1ff]/20 text-[#c0c1ff]" }}
          inactiveProps={{ className: "text-[#c7c4d7] hover:bg-white/5" }}
          className={itemCls}>
          <span className="material-symbols-outlined" style={{ fontSize: 20 }}>{l.icon}</span>
          <span style={labelStyle}>{l.label}</span>
        </Link>
      ))}
      <a
        href="/bridgeforge.html"
        target="_blank"
        rel="noopener noreferrer"
        className={`${itemCls} text-[#c7c4d7] hover:bg-white/5`}
        title="Opens the simulator in a new tab"
      >
        <span className="material-symbols-outlined" style={{ fontSize: 20 }}>view_in_ar</span>
        <span style={labelStyle}>BRIDGE SIMULATOR</span>
      </a>
      <button
        onClick={() => {
          localStorage.removeItem("bridgeai_session_user");
          localStorage.removeItem("bridgeai_user");
          localStorage.removeItem("bridgeai_token");
          window.location.href = "/";
        }}
        className={`${itemCls} text-red-400 hover:bg-red-500/10`}
        title="Sign Out"
      >
        <span className="material-symbols-outlined" style={{ fontSize: 20 }}>logout</span>
        <span style={labelStyle}>SIGN OUT</span>
      </button>
    </div>
  );
}

function RootComponent() {
  const { queryClient } = Route.useRouteContext();
  return (
    <QueryClientProvider client={queryClient}>
      <Outlet />
      <RouteJump />
    </QueryClientProvider>
  );
}
