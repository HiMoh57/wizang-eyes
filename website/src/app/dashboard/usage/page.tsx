"use client";

import { useEffect, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { Activity, Clock } from "lucide-react";

export default function UsageLogsPage() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchLogs() {
      setLoading(true);
      const supabase = createClient();
      const { data } = await supabase
        .from("usage_logs")
        .select("*")
        .order("created_at", { ascending: false })
        .limit(50);

      setLogs(data || []);
      setLoading(false);
    }
    fetchLogs();
  }, []);

  return (
    <div className="space-y-8">
      {/* HEADER */}
      <div className="border-b border-border/40 pb-6">
        <h1 className="text-2xl font-bold tracking-tight">Telemetry & Usage Logs</h1>
        <p className="text-xs text-muted-foreground">
          Real-time request log history, status codes, and latency breakdown
        </p>
      </div>

      {/* TELEMETRY TABLE */}
      <Card className="border-border/60 bg-card/40">
        <CardHeader className="py-4 px-6 border-b border-border/40">
          <CardTitle className="text-sm font-semibold">Recent API Requests</CardTitle>
          <CardDescription className="text-xs">
            Showing the last 50 perception and grounding requests processed by your API keys.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="p-6 text-center text-xs text-muted-foreground font-mono">
              Loading telemetry logs...
            </div>
          ) : logs.length === 0 ? (
            <div className="p-12 text-center space-y-2">
              <Activity className="h-8 w-8 text-muted-foreground mx-auto" />
              <div className="text-sm font-semibold">No API activity logged yet</div>
              <p className="text-xs text-muted-foreground max-w-sm mx-auto">
                Once your agents start making requests to `/v1/perceive`, telemetry logs will appear here in real-time.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="border-border/40 text-[11px]">
                  <TableHead>Timestamp</TableHead>
                  <TableHead>Endpoint</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Latency</TableHead>
                  <TableHead>Elements Extracted</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody className="text-xs font-mono">
                {logs.map((log) => (
                  <TableRow key={log.id} className="border-border/20">
                    <TableCell className="text-muted-foreground">
                      {new Date(log.created_at).toLocaleString()}
                    </TableCell>
                    <TableCell className="font-semibold text-primary">
                      {log.endpoint}
                    </TableCell>
                    <TableCell>
                      {log.status_code === 200 ? (
                        <Badge className="bg-emerald-500/10 text-emerald-400 border-emerald-500/30 text-[10px]">
                          200 OK
                        </Badge>
                      ) : (
                        <Badge variant="destructive" className="text-[10px]">
                          {log.status_code}
                        </Badge>
                      )}
                    </TableCell>
                    <TableCell className="text-emerald-400 font-bold">
                      {log.response_time_ms} ms
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {log.elements_count} elements
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
