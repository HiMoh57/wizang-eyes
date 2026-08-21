"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
} from "@/components/ui/sidebar";
import { Terminal, BookOpen, Code2, AlertTriangle, ShieldCheck, Zap } from "lucide-react";

export default function DocsLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();

  const navItems = [
    {
      group: "Getting Started",
      items: [
        { title: "Quickstart", href: "/docs", icon: Zap },
        { title: "API Reference", href: "/docs/api-reference", icon: Code2 },
      ],
    },
    {
      group: "Core Concepts",
      items: [
        { title: "2D Coordinate Grounding", href: "/docs/coordinates", icon: Terminal },
        { title: "Errors & Rate Limits", href: "/docs/errors", icon: AlertTriangle },
      ],
    },
  ];

  return (
    <div className="min-h-screen flex flex-col bg-background selection:bg-primary selection:text-primary-foreground">
      <Navbar />

      <div className="flex-1 container mx-auto max-w-7xl px-4 md:px-6 flex gap-8 py-8">
        {/* SIDEBAR NAVIGATION */}
        <aside className="w-64 shrink-0 hidden md:block border-r border-border/40 pr-6 space-y-6">
          {navItems.map((group, idx) => (
            <div key={idx} className="space-y-2">
              <h4 className="text-xs font-mono uppercase tracking-wider text-muted-foreground px-2">
                {group.group}
              </h4>
              <ul className="space-y-1">
                {group.items.map((item) => {
                  const isActive = pathname === item.href;
                  const Icon = item.icon;
                  return (
                    <li key={item.href}>
                      <Link
                        href={item.href}
                        className={`flex items-center gap-2.5 px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                          isActive
                            ? "bg-primary/10 text-primary font-semibold border border-primary/20"
                            : "text-muted-foreground hover:text-foreground hover:bg-card/50"
                        }`}
                      >
                        <Icon className="h-4 w-4" />
                        {item.title}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </aside>

        {/* MAIN DOCS CONTENT */}
        <main className="flex-1 min-w-0 max-w-4xl py-2">
          {children}
        </main>
      </div>

      <Footer />
    </div>
  );
}
