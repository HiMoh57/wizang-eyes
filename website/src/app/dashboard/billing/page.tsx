"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { createClient } from "@/lib/supabase/client";
import { Card, CardContent, CardHeader, CardTitle, CardDescription, CardFooter } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Check, ShieldCheck, Zap, Sparkles, ArrowRight } from "lucide-react";

export default function BillingPage() {
  const [usedRequests, setUsedRequests] = useState(0);
  const maxRequests = 1000;
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadUsage() {
      const supabase = createClient();
      const { data: logs } = await supabase.from("usage_logs").select("id");
      setUsedRequests(logs?.length || 0);
      setLoading(false);
    }
    loadUsage();
  }, []);

  const usagePercent = Math.min(Math.round((usedRequests / maxRequests) * 100), 100);

  return (
    <div className="space-y-8">
      {/* HEADER */}
      <div className="border-b border-border/40 pb-6">
        <h1 className="text-2xl font-bold tracking-tight">Billing & Usage Quota</h1>
        <p className="text-xs text-muted-foreground">
          Manage your subscription tier, track monthly perceive requests, and upgrade
        </p>
      </div>

      {/* CURRENT PLAN & QUOTA CARD */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <Card className="border-border/60 bg-card/40 md:col-span-2 space-y-4">
          <CardHeader>
            <div className="flex items-center justify-between">
              <div>
                <CardTitle className="text-lg">Current Plan</CardTitle>
                <CardDescription className="text-xs">
                  Free Developer Tier • Renews on the 1st of every month
                </CardDescription>
              </div>
              <Badge className="bg-emerald-500/10 text-emerald-400 border-emerald-500/30 text-xs">
                Active
              </Badge>
            </div>
          </CardHeader>

          <CardContent className="space-y-6">
            {/* USAGE PROGRESS BAR */}
            <div className="space-y-2">
              <div className="flex justify-between text-xs font-mono">
                <span className="text-muted-foreground">Monthly Request Allowance</span>
                <span className="font-bold text-foreground">
                  {usedRequests.toLocaleString()} / {maxRequests.toLocaleString()} requests ({usagePercent}%)
                </span>
              </div>
              <div className="h-3 w-full bg-secondary rounded-full overflow-hidden p-0.5 border border-border/40">
                <div
                  className="h-full bg-gradient-to-r from-emerald-500 to-teal-400 rounded-full transition-all duration-500"
                  style={{ width: `${Math.max(usagePercent, 2)}%` }}
                />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4 text-xs font-mono pt-2">
              <div className="p-3 rounded-lg border border-border/40 bg-background/50">
                <span className="text-muted-foreground block text-[10px] uppercase">Rate Limit</span>
                <span className="font-bold text-foreground text-sm">60 req / min</span>
              </div>
              <div className="p-3 rounded-lg border border-border/40 bg-background/50">
                <span className="text-muted-foreground block text-[10px] uppercase">Max Viewport</span>
                <span className="font-bold text-foreground text-sm">1920 × 1080 px</span>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* UPGRADE CARD */}
        <Card className="border-primary bg-primary/5 relative overflow-hidden flex flex-col justify-between">
          <CardHeader className="space-y-2">
            <CardTitle className="text-lg flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-primary" /> Upgrade to Pro
            </CardTitle>
            <CardDescription className="text-xs">
              Need more requests and 300 req/min limits for production agents?
            </CardDescription>
            <div className="pt-2 flex items-baseline gap-1 font-mono">
              <span className="text-3xl font-extrabold">$29</span>
              <span className="text-xs text-muted-foreground">/ month</span>
            </div>
          </CardHeader>

          <CardContent className="space-y-2 text-xs">
            <div className="flex items-center gap-2">
              <Check className="h-3.5 w-3.5 text-emerald-400" /> 50,000 requests / month
            </div>
            <div className="flex items-center gap-2">
              <Check className="h-3.5 w-3.5 text-emerald-400" /> 300 req / min rate limit
            </div>
            <div className="flex items-center gap-2">
              <Check className="h-3.5 w-3.5 text-emerald-400" /> Dedicated Azure pool
            </div>
          </CardContent>

          <CardFooter className="pt-4">
            <Button asChild className="w-full gap-1.5 shadow-lg shadow-primary/20">
              <Link href="/pricing">
                Upgrade Plan
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </CardFooter>
        </Card>
      </div>
    </div>
  );
}
