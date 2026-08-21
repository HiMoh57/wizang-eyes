import Link from "next/link";
import { Navbar } from "@/components/navbar";
import { Footer } from "@/components/footer";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Check, ArrowRight, Zap, Shield, Sparkles } from "lucide-react";

export default function PricingPage() {
  return (
    <div className="min-h-screen flex flex-col bg-background selection:bg-primary selection:text-primary-foreground">
      <Navbar />

      <main className="flex-1 py-16 md:py-24">
        <div className="container mx-auto max-w-7xl px-6 space-y-12">
          <div className="text-center space-y-4 max-w-2xl mx-auto">
            <Badge variant="outline" className="border-primary/30 text-primary font-mono text-xs">
              SIMPLE & TRANSPARENT PRICING
            </Badge>
            <h1 className="text-4xl font-extrabold tracking-tight">
              Start Free. Scale as Your Agents Grow.
            </h1>
            <p className="text-muted-foreground text-sm leading-relaxed">
              No hidden fees. Every tier includes sub-2s perception latency, pixel-accurate coordinates, and stealth anti-blocking.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 items-stretch max-w-6xl mx-auto">
            {/* FREE TIER */}
            <Card className="border-border/60 bg-card/40 backdrop-blur-md flex flex-col justify-between">
              <CardHeader className="space-y-2">
                <CardTitle className="text-xl">Free Developer</CardTitle>
                <CardDescription className="text-xs">
                  Ideal for testing, building prototypes, and local agent development.
                </CardDescription>
                <div className="pt-4 flex items-baseline gap-1 font-mono">
                  <span className="text-4xl font-extrabold">$0</span>
                  <span className="text-xs text-muted-foreground">/ month</span>
                </div>
              </CardHeader>

              <CardContent className="space-y-3 text-xs text-muted-foreground">
                <div className="flex items-center gap-2 font-medium text-foreground">
                  <Check className="h-4 w-4 text-emerald-400" /> 1,000 perceive requests / month
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> 60 requests / minute rate limit
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Full 2D coordinate extraction
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Resource blocking & stealth layer
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Community Discord support
                </div>
              </CardContent>

              <CardFooter className="pt-6">
                <Button asChild variant="outline" className="w-full">
                  <Link href="/signup">Get Free API Key</Link>
                </Button>
              </CardFooter>
            </Card>

            {/* PRO TIER */}
            <Card className="border-primary bg-primary/5 relative overflow-hidden flex flex-col justify-between shadow-2xl shadow-primary/10">
              <div className="absolute top-0 right-0 bg-primary text-primary-foreground px-3 py-1 text-[10px] font-bold rounded-bl">
                POPULAR
              </div>
              <CardHeader className="space-y-2">
                <CardTitle className="text-xl flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-primary" /> Pro Agent
                </CardTitle>
                <CardDescription className="text-xs">
                  For startups and production agents running web automation at scale.
                </CardDescription>
                <div className="pt-4 flex items-baseline gap-1 font-mono">
                  <span className="text-4xl font-extrabold text-foreground">$29</span>
                  <span className="text-xs text-muted-foreground">/ month</span>
                </div>
              </CardHeader>

              <CardContent className="space-y-3 text-xs text-foreground font-medium">
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> 50,000 perceive requests / month
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> 300 requests / minute rate limit
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Dedicated high-speed Azure pool
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Custom viewport sizes & timeout control
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Priority developer support
                </div>
              </CardContent>

              <CardFooter className="pt-6">
                <Button asChild className="w-full gap-1.5 shadow-lg shadow-primary/20">
                  <Link href="/signup">
                    Start Pro Trial
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </CardFooter>
            </Card>

            {/* ENTERPRISE TIER */}
            <Card className="border-border/60 bg-card/40 backdrop-blur-md flex flex-col justify-between">
              <CardHeader className="space-y-2">
                <CardTitle className="text-xl">Enterprise</CardTitle>
                <CardDescription className="text-xs">
                  Dedicated browser clusters, SLA guarantee, and custom stealth rule customization.
                </CardDescription>
                <div className="pt-4 flex items-baseline gap-1 font-mono">
                  <span className="text-4xl font-extrabold">Custom</span>
                </div>
              </CardHeader>

              <CardContent className="space-y-3 text-xs text-muted-foreground">
                <div className="flex items-center gap-2 font-medium text-foreground">
                  <Check className="h-4 w-4 text-emerald-400" /> Unlimited perceive requests
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Dedicated single-tenant Chromium pool
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> 99.9% Uptime SLA & uptime guarantee
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> Custom anti-bot & bypass rules
                </div>
                <div className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-400" /> 24/7 Dedicated Slack channel
                </div>
              </CardContent>

              <CardFooter className="pt-6">
                <Button asChild variant="outline" className="w-full">
                  <Link href="mailto:support@wizang.ai?subject=Wizang%20EYES%20Enterprise">Contact Sales</Link>
                </Button>
              </CardFooter>
            </Card>
          </div>
        </div>
      </main>

      <Footer />
    </div>
  );
}
