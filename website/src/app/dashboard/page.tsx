"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { createClient } from "@/lib/supabase/client";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Key, Activity, Zap, ArrowRight, ShieldCheck, Cpu } from "lucide-react";

export default function DashboardOverviewPage() {
  const [stats, setStats] = useState({
    totalKeys: 0,
    totalRequests: 0,
    totalElements: 0,
    activePlan: "Free Developer",
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadStats() {
      const supabase = createClient();
      const { data: { user } } = await supabase.auth.getUser();

      if (user) {
        // Fetch keys count
        const { count: keysCount } = await supabase
          .from("api_keys")
          .select("*", { count: "exact", head: true });

        // Fetch usage logs summary
        const { data: logs } = await supabase
          .from("usage_logs")
          .select("elements_count");

        const requestsCount = logs?.length || 0;
        const elementsSum = logs?.reduce((acc, log) => acc + (log.elements_count || 0), 0) || 0;

        setStats({
          totalKeys: keysCount || 0,
          totalRequests: requestsCount,
          totalElements: elementsSum,
          activePlan: "Free Developer",
        });
      }
      setLoading(false);
    }

    loadStats();
  }, []);

  return (
    <div className="space-y-8">
      {/* HEADER */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border/40 pb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Console Overview</h1>
          <p className="text-xs text-muted-foreground">
            Monitor API keys, telemetry, and rate limits for your AI agents
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Button asChild size="sm" className="gap-1.5">
            <Link href="/dashboard/keys">
              <Key className="h-3.5 w-3.5" />
              Manage API Keys
            </Link>
          </Button>
        </div>
      </div>

      {/* METRICS CARDS GRID */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="border-border/60 bg-card/40">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-mono text-muted-foreground uppercase tracking-wider">
              Active Plan
            </CardTitle>
            <ShieldCheck className="h-4 w-4 text-emerald-400" />
          </CardHeader>
          <CardContent>
            <div className="text-xl font-bold">{stats.activePlan}</div>
            <p className="text-[11px] text-muted-foreground mt-1">
              1,000 requests / month included
            </p>
          </CardContent>
        </Card>

        <Card className="border-border/60 bg-card/40">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-mono text-muted-foreground uppercase tracking-wider">
              API Keys Created
            </CardTitle>
            <Key className="h-4 w-4 text-primary" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold font-mono">{stats.totalKeys}</div>
            <p className="text-[11px] text-muted-foreground mt-1">
              Active credentials
            </p>
          </CardContent>
        </Card>

        <Card className="border-border/60 bg-card/40">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-mono text-muted-foreground uppercase tracking-wider">
              Total Requests
            </CardTitle>
            <Activity className="h-4 w-4 text-cyan-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold font-mono">{stats.totalRequests}</div>
            <p className="text-[11px] text-muted-foreground mt-1">
              Perception queries processed
            </p>
          </CardContent>
        </Card>

        <Card className="border-border/60 bg-card/40">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-xs font-mono text-muted-foreground uppercase tracking-wider">
              Avg Azure Latency
            </CardTitle>
            <Zap className="h-4 w-4 text-amber-400" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold font-mono text-emerald-400">1.6s</div>
            <p className="text-[11px] text-muted-foreground mt-1">
              72ms extraction speed
            </p>
          </CardContent>
        </Card>
      </div>

      {/* QUICKSTART PROMPT */}
      <Card className="border-primary/40 bg-primary/5">
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Zap className="h-4 w-4 text-primary" />
            Ready to give your agent eyes?
          </CardTitle>
          <CardDescription className="text-xs">
            Generate an API key and send your first perception request in 30 seconds.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-3">
          <Button asChild size="sm" className="gap-1.5">
            <Link href="/dashboard/keys">
              Create API Key
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link href="/docs/quickstart">View Docs & Code Examples</Link>
          </Button>
        </CardContent>
      </Card>
    </div>
  );
}
