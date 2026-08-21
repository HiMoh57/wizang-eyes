"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { Eye, Terminal, ArrowRight, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { createClient } from "@/lib/supabase/client";

export function Navbar() {
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    const supabase = createClient();
    supabase.auth.getUser().then(({ data }) => {
      setUser(data.user);
    });

    const { data: authListener } = supabase.auth.onAuthStateChange(
      (_event, session) => {
        setUser(session?.user ?? null);
      }
    );

    return () => {
      authListener.subscription.unsubscribe();
    };
  }, []);

  return (
    <header className="sticky top-0 z-50 w-full border-b border-border/40 bg-background/80 backdrop-blur-xl">
      <div className="container mx-auto flex h-16 max-w-7xl items-center justify-between px-6">
        <Link href="/" className="flex items-center gap-2.5 group">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary text-primary-foreground font-mono font-bold text-sm shadow-md transition-transform group-hover:scale-105">
            <Eye className="h-4 w-4" />
          </div>
          <div className="flex items-center gap-1.5 font-bold tracking-tight text-lg">
            <span>wizang</span>
            <span className="text-primary font-mono text-xs px-1.5 py-0.5 rounded border border-primary/30 bg-primary/10">
              EYES
            </span>
          </div>
        </Link>

        <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-muted-foreground">
          <Link href="/docs/quickstart" className="hover:text-foreground transition-colors">
            Quickstart
          </Link>
          <Link href="/docs/api-reference" className="hover:text-foreground transition-colors">
            API Reference
          </Link>
          <Link href="/pricing" className="hover:text-foreground transition-colors">
            Pricing
          </Link>
        </nav>

        <div className="flex items-center gap-3">
          {user ? (
            <Button asChild size="sm" className="gap-2">
              <Link href="/dashboard">
                <ShieldCheck className="h-4 w-4" />
                Console
              </Link>
            </Button>
          ) : (
            <>
              <Button asChild variant="ghost" size="sm" className="hidden sm:flex">
                <Link href="/login">Sign In</Link>
              </Button>
              <Button asChild size="sm" className="gap-1.5">
                <Link href="/signup">
                  Get API Key
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </Button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
