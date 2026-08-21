import Link from "next/link";
import { Eye } from "lucide-react";

export function Footer() {
  return (
    <footer className="border-t border-border/40 bg-card/30 py-12 text-sm text-muted-foreground">
      <div className="container mx-auto max-w-7xl px-6 grid grid-cols-1 md:grid-cols-4 gap-8">
        <div className="space-y-3">
          <div className="flex items-center gap-2 font-bold text-foreground">
            <div className="flex h-6 w-6 items-center justify-center rounded bg-primary text-primary-foreground">
              <Eye className="h-3.5 w-3.5" />
            </div>
            <span>Wizang EYES</span>
          </div>
          <p className="text-xs leading-relaxed text-muted-foreground">
            High-speed web perception & 2D coordinate grounding API for AI agents. Sub-2s perception latency.
          </p>
        </div>

        <div>
          <h4 className="font-medium text-foreground text-xs uppercase tracking-wider mb-3">
            Product
          </h4>
          <ul className="space-y-2 text-xs">
            <li><Link href="/docs" className="hover:text-foreground">Quickstart</Link></li>
            <li><Link href="/docs/api-reference" className="hover:text-foreground">API Reference</Link></li>
            <li><Link href="/pricing" className="hover:text-foreground">Pricing</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="font-medium text-foreground text-xs uppercase tracking-wider mb-3">
            Resources
          </h4>
          <ul className="space-y-2 text-xs">
            <li><Link href="https://github.com/HiMoh57/wizang-eyes" target="_blank" className="hover:text-foreground">GitHub</Link></li>
            <li><Link href="https://wizang-eyes.victoriouspond-4f19581e.centralindia.azurecontainerapps.io/docs" target="_blank" className="hover:text-foreground">OpenAPI Specs</Link></li>
            <li><Link href="/docs/errors" className="hover:text-foreground">Error Codes</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="font-medium text-foreground text-xs uppercase tracking-wider mb-3">
            System Status
          </h4>
          <div className="flex items-center gap-2 text-xs text-emerald-500 font-mono">
            <span className="h-2 w-2 rounded-full bg-emerald-500 animate-pulse" />
            All Azure Perception Engines Operational
          </div>
        </div>
      </div>

      <div className="container mx-auto max-w-7xl px-6 mt-8 pt-6 border-t border-border/20 flex flex-col sm:flex-row justify-between items-center text-xs text-muted-foreground gap-4">
        <span>© {new Date().getFullYear()} Wizang AI. All rights reserved.</span>
        <span>Built for Autonomous AI Agents</span>
      </div>
    </footer>
  );
}
