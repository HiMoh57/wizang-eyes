import Link from "next/link";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ArrowRight, CheckCircle2, Copy } from "lucide-react";

export default function DocsQuickstartPage() {
  return (
    <div className="space-y-8">
      <div className="space-y-2 border-b border-border/40 pb-6">
        <Badge variant="outline" className="border-primary/30 text-primary font-mono text-[10px]">
          GETTING STARTED
        </Badge>
        <h1 className="text-3xl font-extrabold tracking-tight">Quickstart Guide</h1>
        <p className="text-muted-foreground text-sm leading-relaxed">
          Learn how to perceive any webpage and extract 2D coordinate-grounded semantic maps in under 60 seconds.
        </p>
      </div>

      {/* STEP 1 */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-primary-foreground font-mono text-xs font-bold">
            1
          </span>
          <h2 className="text-lg font-bold">Get Your API Key</h2>
        </div>
        <Card className="border-border/60 bg-card/40">
          <CardContent className="p-4 text-xs text-muted-foreground space-y-3">
            <p>
              Sign up for a free developer account to instantly receive your live API key. Free tier includes <strong className="text-foreground">1,000 perceive requests/month</strong>.
            </p>
            <Button asChild size="sm" className="gap-1.5">
              <Link href="/signup">
                Create Free Account
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </CardContent>
        </Card>
      </div>

      {/* STEP 2 */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-primary-foreground font-mono text-xs font-bold">
            2
          </span>
          <h2 className="text-lg font-bold">Send Your First Perception Request</h2>
        </div>
        <p className="text-xs text-muted-foreground">
          Send a direct HTTP <code className="bg-muted px-1.5 py-0.5 rounded font-mono text-foreground">POST</code> request to the Wizang EYES API endpoint:
        </p>

        <Card className="border-zinc-800 bg-zinc-950">
          <CardHeader className="py-2.5 px-4 border-b border-zinc-800 flex flex-row items-center justify-between">
            <span className="font-mono text-xs text-zinc-400">cURL Example</span>
          </CardHeader>
          <CardContent className="p-4 font-mono text-xs leading-relaxed text-zinc-300 overflow-x-auto">
            <pre>{`curl -X POST https://wizang-eyes.victoriouspond-4f19581e.centralindia.azurecontainerapps.io/v1/perceive \\
  -H "Authorization: Bearer YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{
    "url": "https://news.ycombinator.com",
    "block_media": true,
    "wait_until": "domcontentloaded"
  }'`}</pre>
          </CardContent>
        </Card>
      </div>

      {/* STEP 3 */}
      <div className="space-y-4">
        <div className="flex items-center gap-3">
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-primary text-primary-foreground font-mono text-xs font-bold">
            3
          </span>
          <h2 className="text-lg font-bold">Pass Coordinates to Your Agent Loop</h2>
        </div>
        <p className="text-xs text-muted-foreground">
          The API returns a clean JSON map containing element types, text content, and exact pixel <code className="bg-muted px-1.5 py-0.5 rounded font-mono text-foreground">(x, y)</code> coordinates:
        </p>

        <Card className="border-zinc-800 bg-zinc-950">
          <CardHeader className="py-2.5 px-4 border-b border-zinc-800">
            <span className="font-mono text-xs text-zinc-400">Response JSON (1.25s)</span>
          </CardHeader>
          <CardContent className="p-4 font-mono text-xs leading-relaxed text-zinc-300 overflow-x-auto">
            <pre>{`{
  "url": "https://news.ycombinator.com",
  "element_count": 167,
  "tokens": 8116,
  "extraction_time_ms": 1252.3,
  "elements": [
    { "t": "link", "tx": "Hacker News", "x": 130, "y": 12 },
    { "t": "link", "tx": "Qwen 3.8 27B is excellent...", "x": 135, "y": 44 },
    { "t": "link", "tx": "175 comments", "x": 305, "y": 61 }
  ]
}`}</pre>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
