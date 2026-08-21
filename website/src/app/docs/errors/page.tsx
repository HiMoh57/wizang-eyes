import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";

export default function ErrorsDocsPage() {
  return (
    <div className="space-y-8">
      <div className="space-y-2 border-b border-border/40 pb-6">
        <Badge variant="outline" className="border-primary/30 text-primary font-mono text-[10px]">
          STATUS & TELEMETRY
        </Badge>
        <h1 className="text-3xl font-extrabold tracking-tight">Errors & Rate Limits</h1>
        <p className="text-muted-foreground text-sm leading-relaxed">
          Standardized HTTP response codes, error formats, and default API rate limits.
        </p>
      </div>

      <section className="space-y-4">
        <h2 className="text-lg font-bold">HTTP Status Codes</h2>
        <Card className="border-border/60 bg-card/40">
          <CardContent className="p-0">
            <Table>
              <TableHeader>
                <TableRow className="border-border/40 text-[11px]">
                  <TableHead>Code</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Description</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody className="text-xs font-mono">
                <TableRow className="border-border/20">
                  <TableCell className="font-bold text-emerald-400">200 OK</TableCell>
                  <TableCell className="text-foreground">Success</TableCell>
                  <TableCell className="text-muted-foreground">Request succeeded. Semantic map returned in body.</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-bold text-amber-400">401 Unauthorized</TableCell>
                  <TableCell className="text-foreground">Invalid API Key</TableCell>
                  <TableCell className="text-muted-foreground">Missing or invalid Authorization header (`Bearer ey_live_...`)</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-bold text-amber-400">429 Rate Limited</TableCell>
                  <TableCell className="text-foreground">Limit Exceeded</TableCell>
                  <TableCell className="text-muted-foreground">Default rate limit exceeded (60 req/min for Free tier, 300 req/min for Pro tier).</TableCell>
                </TableRow>
                <TableRow className="border-border/20">
                  <TableCell className="font-bold text-destructive">500 Internal Error</TableCell>
                  <TableCell className="text-foreground">Server Error</TableCell>
                  <TableCell className="text-muted-foreground">Navigation timeout or target site unreachable.</TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </section>
    </div>
  );
}
