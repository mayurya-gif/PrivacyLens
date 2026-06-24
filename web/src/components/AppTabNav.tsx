"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  Shield,
  Bell,
  MailWarning,
  Wrench,
} from "lucide-react";
import { cn } from "@/lib/utils";

const TABS = [
  { href: "/", label: "Watchlist", icon: Shield, match: (p: string) => p === "/" },
  { href: "/alerts", label: "Alerts", icon: Bell, match: (p: string) => p.startsWith("/alerts") },
  { href: "/breaches", label: "Breaches", icon: MailWarning, match: (p: string) => p.startsWith("/breaches") },
  { href: "/tools", label: "Tools", icon: Wrench, match: (p: string) => p.startsWith("/tools") },
] as const;

export function AppTabNav() {
  const pathname = usePathname();

  return (
    <nav
      className="sticky bottom-0 z-40 border-t border-zinc-200/80 bg-white/95 backdrop-blur dark:border-zinc-800 dark:bg-zinc-950/95"
      aria-label="Main"
    >
      <div className="mx-auto flex max-w-5xl">
        {TABS.map(({ href, label, icon: Icon, match }) => {
          const active = match(pathname);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "flex flex-1 flex-col items-center gap-0.5 py-2.5 text-[10px] font-medium sm:py-3 sm:text-xs",
                active
                  ? "text-[#007AFF]"
                  : "text-zinc-500 hover:text-zinc-800 dark:text-zinc-400 dark:hover:text-zinc-200"
              )}
            >
              <Icon className={cn("h-5 w-5 sm:h-6 sm:w-6", active && "stroke-[2.5]")} />
              <span>{label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
