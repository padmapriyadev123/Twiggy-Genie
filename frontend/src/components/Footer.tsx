import { Sparkles, ShieldCheck, Server } from 'lucide-react';
import { Link } from 'react-router-dom';

export function Footer() {
  return (
    <footer className="mt-16 border-t border-ink/10 bg-parchment/60">
      <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
        <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-terracotta" />
              <span className="font-display text-lg font-semibold text-ink">Twiggy Genie</span>
            </div>
            <p className="mt-1 max-w-md text-xs text-muted">
              AccioJob India AI Open 2026 · Built strictly from the cleaned official `twiggy_genie_v1` dataset
              (120 restaurants, 3,000 dishes, 6 cities). Delivery ETA & tracking are simulated.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-4 text-xs text-muted">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 border border-ink/10">
              <ShieldCheck className="h-3.5 w-3.5 text-cardamom" />
              Confirmation & Prompt-Injection Guards
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-white px-3 py-1.5 border border-ink/10">
              <Server className="h-3.5 w-3.5 text-terracotta" />
              Streamable HTTP MCP (/mcp · 8 tools)
            </span>
            <Link to="/genie" className="font-semibold text-terracotta hover:underline">
              Open Genie AI →
            </Link>
          </div>
        </div>
      </div>
    </footer>
  );
}
