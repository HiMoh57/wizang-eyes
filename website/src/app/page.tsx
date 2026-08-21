"use client";

import Link from "next/link";
import { useState } from "react";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Eye, ArrowRight, Zap, ShieldCheck, Target, CheckCircle2, Copy, Check, Code2, Globe, Cpu } from "lucide-react";

export default function HomePage() {
  const [copied, setCopied] = useState(false);
  const [activeTab, setActiveTab] = useState("curl");

  const copyCode = (code: string) => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const curlCode = `curl -X POST https://wizang-eyes.victoriouspond-4f19581e.centralindia.azurecontainerapps.io/v1/perceive \\
  -H "Authorization: Bearer YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{
    "url": "https://news.ycombinator.com",
    "block_media": true,
    "wait_until": "domcontentloaded"
  }'`;

  const pythonCode = `import httpx

api_key = "YOUR_API_KEY"
url = "https://wizang-eyes.victoriouspond-4f19581e.centralindia.azurecontainerapps.io/v1/perceive"

response = httpx.post(
    url,
    headers={"Authorization": f"Bearer {api_key}"},
    json={
        "url": "https://news.ycombinator.com",
        "block_media": True,
        "wait_until": "domcontentloaded"
    },
    timeout=10.0
)

data = response.json()
print(f"Extracted {data['element_count']} elements in {data['timing']['total_ms']}ms")
for el in data["elements"][:5]:
    print(f"[{el['t']}] {el['tx']} -> ({el['x']}, {el['y']})")`;

  const nodeCode = `const apiKey = 'YOUR_API_KEY';

const response = await fetch('https://wizang-eyes.victoriouspond-4f19581e.centralindia.azurecontainerapps.io/v1/perceive', {
  method: 'POST',
  headers: {
    'Authorization': \`Bearer \${apiKey}\`,
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({
    url: 'https://news.ycombinator.com',
    block_media: true,
    wait_until: 'domcontentloaded'
  })
});

const data = await response.json();
console.log(\`Extracted \${data.element_count} elements in \${data.timing.total_ms}ms\`);`;

  return (
    <div className="min-h-screen flex flex-col bg-background selection:bg-primary selection:text-primary-foreground">
      <Navbar />

      <main className="flex-1">
        {/* HERO SECTION */}
        <section className="relative overflow-hidden pt-20 pb-16 md:pt-32 md:pb-24 border-b border-border/40">
          <div className="absolute inset-0 bg-[linear-gradient(to_right,#1f293712_1px,transparent_1px),linear-gradient(to_bottom,#1f293712_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] pointer-events-none" />
          <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-96 h-96 bg-primary/10 blur-[120px] rounded-full pointer-events-none" />

          <div className="container mx-auto max-w-7xl px-6 relative z-10 text-center space-y-8">
            <Badge variant="outline" className="gap-2 py-1 px-3 border-primary/30 bg-primary/5 text-primary text-xs font-mono">
              <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
              1.6s Perception Latency on Azure Compute
            </Badge>

            <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight max-w-4xl mx-auto leading-[1.15]">
              Give Your AI Agent <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 via-teal-300 to-cyan-400">Eyes</span> to See the Web.
            </h1>

            <p className="text-lg md:text-xl text-muted-foreground max-w-2xl mx-auto leading-relaxed">
              Convert any webpage into a 2D coordinate-grounded semantic map. Zero raw HTML bloat, zero slow vision models. Built for high-speed agent loops.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-4 pt-2">
              <Button asChild size="lg" className="h-12 px-6 gap-2 text-base font-semibold shadow-lg shadow-primary/20">
                <Link href="/signup">
                  Get Free API Key
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button asChild variant="outline" size="lg" className="h-12 px-6 text-base font-medium border-border/80">
                <Link href="/docs">
                  Read Documentation
                </Link>
              </Button>
            </div>

            {/* LIVE BENCHMARK BAR */}
            <div className="pt-10 grid grid-cols-2 md:grid-cols-4 gap-4 max-w-4xl mx-auto text-left">
              <Card className="border-border/50 bg-card/40 backdrop-blur-md">
                <CardContent className="p-4 space-y-1">
                  <div className="text-2xl font-bold font-mono text-emerald-400">1.25s</div>
                  <div className="text-xs text-muted-foreground">Hacker News Perception</div>
                </CardContent>
              </Card>
              <Card className="border-border/50 bg-card/40 backdrop-blur-md">
                <CardContent className="p-4 space-y-1">
                  <div className="text-2xl font-bold font-mono text-emerald-400">1.62s</div>
                  <div className="text-xs text-muted-foreground">Amazon E-Commerce</div>
                </CardContent>
              </Card>
              <Card className="border-border/50 bg-card/40 backdrop-blur-md">
                <CardContent className="p-4 space-y-1">
                  <div className="text-2xl font-bold font-mono text-emerald-400">14.4ms</div>
                  <div className="text-xs text-muted-foreground">DOM Extraction Speed</div>
                </CardContent>
              </Card>
              <Card className="border-border/50 bg-card/40 backdrop-blur-md">
                <CardContent className="p-4 space-y-1">
                  <div className="text-2xl font-bold font-mono text-emerald-400">80%+</div>
                  <div className="text-xs text-muted-foreground">Token Reduction vs HTML</div>
                </CardContent>
              </Card>
            </div>
          </div>
        </section>

        {/* COMPARISON SECTION */}
        <section className="py-20 border-b border-border/40 bg-card/20">
          <div className="container mx-auto max-w-7xl px-6 space-y-12">
            <div className="text-center space-y-3 max-w-2xl mx-auto">
              <h2 className="text-3xl font-bold tracking-tight">Why Agents Need EYES</h2>
              <p className="text-sm text-muted-foreground">
                Traditional approaches to browser agent perception are slow, expensive, and inaccurate.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <Card className="border-border/60 bg-card/50">
                <CardHeader>
                  <CardTitle className="text-base flex items-center justify-between text-destructive">
                    <span>Raw HTML</span>
                    <Badge variant="destructive" className="text-[10px]">Slow & Bloated</Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs text-muted-foreground">
                  <p>• Costs 50,000+ tokens per page view</p>
                  <p>• Blown context windows & high API bills</p>
                  <p>• Zero coordinate awareness for clicking</p>
                </CardContent>
              </Card>

              <Card className="border-border/60 bg-card/50">
                <CardHeader>
                  <CardTitle className="text-base flex items-center justify-between text-amber-400">
                    <span>Screenshots + Vision</span>
                    <Badge variant="outline" className="text-[10px] border-amber-500/30 text-amber-400">High Latency</Badge>
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs text-muted-foreground">
                  <p>• 4–6 second VLM inference delays</p>
                  <p>• Hallucinates pixel coordinates</p>
                  <p>• Fails on responsive or overlapping elements</p>
                </CardContent>
              </Card>

              <Card className="border-primary/50 bg-primary/5 relative overflow-hidden">
                <div className="absolute top-0 right-0 bg-primary text-primary-foreground px-3 py-1 text-[10px] font-bold rounded-bl">
                  RECOMMENDED
                </div>
                <CardHeader>
                  <CardTitle className="text-base flex items-center gap-2 text-primary font-bold">
                    <Eye className="h-4 w-4" />
                    Wizang EYES
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-xs text-foreground font-medium">
                  <p className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Sub-2s end-to-end perception</p>
                  <p className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Exact (x, y) 2D screen coordinates</p>
                  <p className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> 80% fewer tokens than raw DOM</p>
                </CardContent>
              </Card>
            </div>
          </div>
        </section>

        {/* CODE SHOWCASE SECTION */}
        <section className="py-20 border-b border-border/40">
          <div className="container mx-auto max-w-7xl px-6 grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
            <div className="space-y-6">
              <Badge variant="outline" className="border-primary/30 text-primary text-xs font-mono">
                API-FIRST INTEGRATION
              </Badge>
              <h2 className="text-3xl font-bold tracking-tight leading-tight">
                Integrate in 3 Lines of Code. Zero SDK Lock-in.
              </h2>
              <p className="text-sm text-muted-foreground leading-relaxed">
                Send a standard HTTP POST request from Python, Node.js, or cURL. Receive clean JSON containing element types, text content, and pixel coordinates.
              </p>
              <div className="space-y-3 text-xs font-mono">
                <div className="flex items-center gap-3 text-foreground">
                  <span className="h-6 w-6 rounded-full bg-primary/20 text-primary flex items-center justify-center font-bold text-xs">1</span>
                  Pass target URL & wait parameters
                </div>
                <div className="flex items-center gap-3 text-foreground">
                  <span className="h-6 w-6 rounded-full bg-primary/20 text-primary flex items-center justify-center font-bold text-xs">2</span>
                  FastAPI engine extracts interactive map on Azure in ~1.6s
                </div>
                <div className="flex items-center gap-3 text-foreground">
                  <span className="h-6 w-6 rounded-full bg-primary/20 text-primary flex items-center justify-center font-bold text-xs">3</span>
                  Pass exact coordinates directly to your browser agent
                </div>
              </div>
            </div>

            <div className="relative">
              <Card className="border-border/80 bg-zinc-950 shadow-2xl overflow-hidden">
                <CardHeader className="flex flex-row items-center justify-between border-b border-zinc-800 bg-zinc-900/50 py-3 px-4">
                  <div className="flex items-center gap-2">
                    <span className="h-3 w-3 rounded-full bg-red-500/80" />
                    <span className="h-3 w-3 rounded-full bg-yellow-500/80" />
                    <span className="h-3 w-3 rounded-full bg-green-500/80" />
                    <span className="ml-2 font-mono text-xs text-zinc-400">perceive.json</span>
                  </div>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="h-7 w-7 p-0 text-zinc-400 hover:text-white"
                    onClick={() => {
                      const code = activeTab === "curl" ? curlCode : activeTab === "python" ? pythonCode : nodeCode;
                      copyCode(code);
                    }}
                  >
                    {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                  </Button>
                </CardHeader>
                <CardContent className="p-0">
                  <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
                    <TabsList className="w-full justify-start rounded-none border-b border-zinc-800 bg-zinc-900/30 p-0 h-10">
                      <TabsTrigger value="curl" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent text-xs font-mono">cURL</TabsTrigger>
                      <TabsTrigger value="python" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent text-xs font-mono">Python</TabsTrigger>
                      <TabsTrigger value="node" className="rounded-none border-b-2 border-transparent data-[state=active]:border-primary data-[state=active]:bg-transparent text-xs font-mono">Node.js</TabsTrigger>
                    </TabsList>
                    <TabsContent value="curl" className="p-4 m-0 font-mono text-xs leading-relaxed text-zinc-300 overflow-x-auto">
                      <pre>{curlCode}</pre>
                    </TabsContent>
                    <TabsContent value="python" className="p-4 m-0 font-mono text-xs leading-relaxed text-zinc-300 overflow-x-auto">
                      <pre>{pythonCode}</pre>
                    </TabsContent>
                    <TabsContent value="node" className="p-4 m-0 font-mono text-xs leading-relaxed text-zinc-300 overflow-x-auto">
                      <pre>{nodeCode}</pre>
                    </TabsContent>
                  </Tabs>
                </CardContent>
              </Card>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
