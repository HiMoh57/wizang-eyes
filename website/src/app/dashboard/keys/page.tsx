"use client";

import { useEffect, useState } from "react";
import { createClient } from "@/lib/supabase/client";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Badge } from "@/components/ui/badge";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog";
import { Key, Plus, Trash2, Copy, Check, ShieldAlert, Loader2 } from "lucide-react";

export default function ApiKeysPage() {
  const [keys, setKeys] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [keyName, setKeyName] = useState("");
  const [creating, setCreating] = useState(false);
  const [newSecretKey, setNewSecretKey] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    fetchKeys();
  }, []);

  async function fetchKeys() {
    setLoading(true);
    const supabase = createClient();
    const { data } = await supabase
      .from("api_keys")
      .select("*")
      .order("created_at", { ascending: false });

    setKeys(data || []);
    setLoading(false);
  }

  async function generateSHA256(str: string): Promise<string> {
    const encoder = new TextEncoder();
    const data = encoder.encode(str);
    const hashBuffer = await crypto.subtle.digest("SHA-256", data);
    const hashArray = Array.from(new Uint8Array(hashBuffer));
    return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
  }

  async function handleCreateKey(e: React.FormEvent) {
    e.preventDefault();
    if (!keyName.trim()) return;

    setCreating(true);
    const supabase = createClient();
    const { data: { user } } = await supabase.auth.getUser();

    if (!user) return;

    // Generate random 32-character hex secret key
    const array = new Uint8Array(20);
    crypto.getRandomValues(array);
    const randomHex = Array.from(array, (byte) => byte.toString(16).padStart(2, "0")).join("");
    const rawSecretKey = `ey_live_${randomHex}`;
    const prefix = rawSecretKey.slice(0, 15) + "...";
    const hash = await generateSHA256(rawSecretKey);

    const { error } = await supabase.from("api_keys").insert({
      user_id: user.id,
      name: keyName.trim(),
      key_hash: hash,
      key_prefix: prefix,
    });

    if (!error) {
      setNewSecretKey(rawSecretKey);
      fetchKeys();
    }
    setCreating(false);
  }

  async function handleDeleteKey(id: string) {
    if (!confirm("Are you sure you want to revoke this API key? Any agents using it will be blocked.")) return;
    const supabase = createClient();
    await supabase.from("api_keys").delete().eq("id", id);
    fetchKeys();
  }

  const copyKey = () => {
    if (newSecretKey) {
      navigator.clipboard.writeText(newSecretKey);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  return (
    <div className="space-y-8">
      {/* HEADER */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-border/40 pb-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">API Key Management</h1>
          <p className="text-xs text-muted-foreground">
            Generate and manage access credentials for your autonomous agents
          </p>
        </div>
        <Button
          onClick={() => {
            setNewSecretKey(null);
            setKeyName("");
            setIsDialogOpen(true);
          }}
          size="sm"
          className="gap-1.5"
        >
          <Plus className="h-4 w-4" />
          Create New API Key
        </Button>
      </div>

      {/* API KEYS TABLE */}
      <Card className="border-border/60 bg-card/40">
        <CardHeader className="py-4 px-6 border-b border-border/40">
          <CardTitle className="text-sm font-semibold">Active Credentials</CardTitle>
          <CardDescription className="text-xs">
            Keys are hashed with SHA-256 and verified instantly in memory by the Azure engine.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="p-6 text-center text-xs text-muted-foreground font-mono">
              Loading API keys...
            </div>
          ) : keys.length === 0 ? (
            <div className="p-12 text-center space-y-3">
              <Key className="h-8 w-8 text-muted-foreground mx-auto" />
              <div className="text-sm font-semibold">No API keys generated yet</div>
              <p className="text-xs text-muted-foreground max-w-sm mx-auto">
                Create an API key to start making requests to the Wizang EYES perception engine.
              </p>
              <Button
                onClick={() => {
                  setNewSecretKey(null);
                  setKeyName("");
                  setIsDialogOpen(true);
                }}
                size="sm"
                className="gap-1.5 mt-2"
              >
                <Plus className="h-3.5 w-3.5" />
                Create API Key
              </Button>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="border-border/40 text-[11px]">
                  <TableHead>Key Name</TableHead>
                  <TableHead>Prefix</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead>Created</TableHead>
                  <TableHead className="text-right">Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody className="text-xs font-mono">
                {keys.map((k) => (
                  <TableRow key={k.id} className="border-border/20">
                    <TableCell className="font-sans font-medium text-foreground">
                      {k.name}
                    </TableCell>
                    <TableCell className="text-muted-foreground font-mono">
                      {k.key_prefix}
                    </TableCell>
                    <TableCell>
                      {k.is_active ? (
                        <Badge className="bg-emerald-500/10 text-emerald-400 border-emerald-500/30 text-[10px]">
                          Active
                        </Badge>
                      ) : (
                        <Badge variant="destructive" className="text-[10px]">
                          Revoked
                        </Badge>
                      )}
                    </TableCell>
                    <TableCell className="text-muted-foreground">
                      {new Date(k.created_at).toLocaleDateString()}
                    </TableCell>
                    <TableCell className="text-right">
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-7 w-7 p-0 text-muted-foreground hover:text-destructive"
                        onClick={() => handleDeleteKey(k.id)}
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </Button>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      {/* CREATE KEY DIALOG */}
      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="sm:max-w-md border-border/80 bg-card">
          <DialogHeader>
            <DialogTitle className="text-lg">
              {newSecretKey ? "Save Your API Key" : "Create New API Key"}
            </DialogTitle>
            <DialogDescription className="text-xs">
              {newSecretKey
                ? "Copy this key now. For security reasons, it will never be displayed again."
                : "Give your API key a recognizable name (e.g. 'Production Scraper')."}
            </DialogDescription>
          </DialogHeader>

          {newSecretKey ? (
            <div className="space-y-4 py-2">
              <div className="flex items-center gap-2 p-3 rounded-lg border border-primary/30 bg-primary/10 font-mono text-xs text-primary font-bold break-all">
                <span>{newSecretKey}</span>
                <Button
                  size="sm"
                  variant="ghost"
                  className="ml-auto h-7 w-7 p-0 shrink-0 text-primary hover:bg-primary/20"
                  onClick={copyKey}
                >
                  {copied ? <Check className="h-3.5 w-3.5 text-emerald-400" /> : <Copy className="h-3.5 w-3.5" />}
                </Button>
              </div>

              <div className="p-3 text-[11px] rounded border border-amber-500/30 bg-amber-500/10 text-amber-300 flex items-start gap-2">
                <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
                <span>Make sure to copy your API key now. You will not be able to see it again!</span>
              </div>
            </div>
          ) : (
            <form onSubmit={handleCreateKey} className="space-y-4 py-2">
              <div className="space-y-2">
                <Label htmlFor="keyName">Key Name</Label>
                <Input
                  id="keyName"
                  placeholder="e.g. Production Scraper Agent"
                  value={keyName}
                  onChange={(e) => setKeyName(e.target.value)}
                  required
                />
              </div>

              <DialogFooter className="pt-2">
                <Button type="button" variant="ghost" onClick={() => setIsDialogOpen(false)}>
                  Cancel
                </Button>
                <Button type="submit" disabled={creating}>
                  {creating ? <Loader2 className="h-4 w-4 animate-spin" /> : "Generate Key"}
                </Button>
              </DialogFooter>
            </form>
          )}

          {newSecretKey && (
            <DialogFooter>
              <Button onClick={() => setIsDialogOpen(false)} className="w-full">
                I Have Saved My Key
              </Button>
            </DialogFooter>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
}
