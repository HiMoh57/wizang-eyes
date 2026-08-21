import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

export default function ApiReferenceDocsPage() {
  return (
    <div className="space-y-10">
      <div className="space-y-2 border-b border-border/40 pb-6">
        <Badge variant="outline" className="border-primary/30 text-primary font-mono text-[10px]">
          REST API SPECIFICATIONS
        </Badge>
        <h1 className="text-3xl font-extrabold tracking-tight">API Reference</h1>
        <p className="text-muted-foreground text-sm leading-relaxed">
          Complete endpoint documentation for perception, grounding, action validation, and failure recovery.
        </p>
      </div>

      {/* ENDPOINT 1: /v1/perceive */}
      <section className="space-y-4">
        <div className="flex items-center gap-3">
          <Badge className="bg-emerald-500/10 text-emerald-400 border-emerald-500/30 font-mono text-xs">
            POST
          </Badge>
          <h2 className="text-xl font-bold font-mono text-foreground">/v1/perceive</h2>
        </div>
        <p className="text-xs text-muted-foreground">
          Perceives a webpage URL and extracts a token-efficient 2D coordinate-grounded semantic map.
        </p>

        <Card className="border-border/60 bg-card/40">
          <CardHeader className="py-3 px-4 border-b border-border/40">
            <CardTitle className="text-xs font-mono">Request Parameters (JSON Body)</CardTitle>
          </CardHeader>
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow className="border-border/40 text-[11px]">
                  <TableHead>Field</TableHead>
                  <TableHead>Type</TableHead>
                  <TableHead>Default</TableHead>
                  <TableHead>Description</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody className="text-xs font-mono">
                <TableRow className="border-border/20">
                  <TableCell className="font-semibold text-primary">url</TableCell>
                  <TableCell className="text-muted-foreground">string</TableCell>
                  <TableCell className="text-destructive">Required</TableCell>
                  <TableCell className="text-muted-foreground">Target URL to perceive (e.g. https://github.com)</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-semibold">wait_until</TableCell>
                  <TableCell className="text-muted-foreground">string</TableCell>
                  <TableCell className="text-foreground">&quot;load&quot;</TableCell>
                  <TableCell className="text-muted-foreground">&quot;domcontentloaded&quot; (fastest) or &quot;load&quot; (full CSS rendering)</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-semibold">block_media</TableCell>
                  <TableCell className="text-muted-foreground">boolean</TableCell>
                  <TableCell className="text-foreground">true</TableCell>
                  <TableCell className="text-muted-foreground">Aborts heavy images/fonts to cut latency by 70%</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-semibold">viewport_width</TableCell>
                  <TableCell className="text-muted-foreground">integer</TableCell>
                  <TableCell className="text-foreground">1280</TableCell>
                  <TableCell className="text-muted-foreground">Desktop browser viewport width in pixels</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-semibold">viewport_height</TableCell>
                  <TableCell className="text-muted-foreground">integer</TableCell>
                  <TableCell className="text-foreground">800</TableCell>
                  <TableCell className="text-muted-foreground">Desktop browser viewport height in pixels</TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </section>

      {/* ENDPOINT 2: /v1/ground */}
      <section className="space-y-4 pt-4 border-t border-border/40">
        <div className="flex items-center gap-3">
          <Badge className="bg-emerald-500/10 text-emerald-400 border-emerald-500/30 font-mono text-xs">
            POST
          </Badge>
          <h2 className="text-xl font-bold font-mono text-foreground">/v1/ground</h2>
        </div>
        <p className="text-xs text-muted-foreground">
          Algorithmic intent grounding. Maps a natural language intent (e.g. &quot;Click Add to Cart&quot;) directly to target element coordinates without expensive LLM calls.
        </p>
      </section>

      {/* ENDPOINT 3: /v1/validate */}
      <section className="space-y-4 pt-4 border-t border-border/40">
        <div className="flex items-center gap-3">
          <Badge className="bg-emerald-500/10 text-emerald-400 border-emerald-500/30 font-mono text-xs">
            POST
          </Badge>
          <h2 className="text-xl font-bold font-mono text-foreground">/v1/validate</h2>
        </div>
        <p className="text-xs text-muted-foreground">
          Pre-flight and post-flight action validation. Verifies element visibility and detects obscuring overlays before action execution.
        </p>
      </section>
    </div>
  );
}
