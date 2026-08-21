"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { createClient } from "@/lib/supabase/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Card, CardContent, CardDescription, CardHeader, CardTitle, CardFooter } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Eye, Loader2, ArrowLeft, CheckCircle2, ShieldAlert } from "lucide-react";

function GithubIcon(props: React.SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="0 0 24 24" width="16" height="16" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round" {...props}>
      <path d="M15 22v-4a4.8 4.8 0 0 0-1-3.5c3 0 6-2 6-5.5.08-1.25-.27-2.48-1-3.5.28-1.15.28-2.35 0-3.5 0 0-1 0-3 1.5-2.64-.5-5.36-.5-8 0C6 2 5 2 5 2c-.3 1.15-.3 2.35 0 3.5A5.403 5.403 0 0 0 4 9c0 3.5 3 5.5 6 5.5-.39.49-.68 1.05-.85 1.65-.17.6-.22 1.23-.15 1.85v4" />
      <path d="M9 18c-4.51 2-5-2-7-2" />
    </svg>
  );
}

export default function SignupPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [company, setCompany] = useState("");
  const [loading, setLoading] = useState(false);
  const [githubLoading, setGithubLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState(false);
  const router = useRouter();

  const handleSignup = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    const anonKey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY;
    if (!anonKey || anonKey === "your-supabase-anon-key") {
      setError("Supabase Anon Key is missing. Please add NEXT_PUBLIC_SUPABASE_ANON_KEY to website/.env.local and Vercel settings.");
      setLoading(false);
      return;
    }

    try {
      const supabase = createClient();
      const { data, error } = await supabase.auth.signUp({
        email,
        password,
        options: {
          data: { company },
        },
      });

      if (error) {
        setError(error.message);
        setLoading(false);
      } else {
        if (data.session) {
          router.push("/dashboard");
          router.refresh();
        } else {
          setSuccess(true);
          setLoading(false);
        }
      }
    } catch (err: any) {
      setError(err.message || "An error occurred during account registration.");
      setLoading(false);
    }
  };

  const handleGithubLogin = async () => {
    setGithubLoading(true);
    try {
      const supabase = createClient();
      await supabase.auth.signInWithOAuth({
        provider: "github",
        options: {
          redirectTo: `${window.location.origin}/dashboard`,
        },
      });
    } catch (err: any) {
      setError(err.message || "Failed to initiate GitHub signup.");
      setGithubLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-center items-center px-4 bg-background relative selection:bg-primary selection:text-primary-foreground overflow-hidden">
      {/* Background Orbs */}
      <div className="absolute top-1/4 left-1/2 -translate-x-1/2 w-[500px] h-[500px] bg-primary/10 blur-[140px] rounded-full pointer-events-none" />

      <Link
        href="/"
        className="absolute top-6 left-6 inline-flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to Home
      </Link>

      <div className="w-full max-w-md space-y-6 relative z-10">
        <div className="flex flex-col items-center text-center space-y-2">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-primary text-primary-foreground shadow-lg shadow-primary/20">
            <Eye className="h-6 w-6" />
          </div>
          <div className="flex items-center gap-2 pt-1">
            <h1 className="text-2xl font-extrabold tracking-tight">Create Developer Account</h1>
          </div>
          <p className="text-xs text-muted-foreground max-w-xs">
            Instant access to Wizang EYES API keys and 1,000 free perception requests/month
          </p>
        </div>

        <Card className="border-border/60 bg-card/60 backdrop-blur-xl shadow-2xl">
          <CardHeader className="space-y-1 pb-4">
            <CardTitle className="text-lg">Sign Up</CardTitle>
            <CardDescription className="text-xs">
              Start building coordinate-grounded browser agents in 2 minutes
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {error && (
              <div className="p-3 text-xs rounded-lg border border-destructive/30 bg-destructive/10 text-destructive font-medium flex items-start gap-2 leading-relaxed">
                <ShieldAlert className="h-4 w-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            {success ? (
              <div className="p-4 text-center space-y-3">
                <CheckCircle2 className="h-10 w-10 text-emerald-500 mx-auto" />
                <h3 className="text-sm font-semibold">Verification Email Sent</h3>
                <p className="text-xs text-muted-foreground leading-relaxed">
                  We sent a confirmation link to <span className="font-mono font-medium text-foreground">{email}</span>. Click the link in your email to activate your account.
                </p>
                <Button asChild variant="outline" size="sm" className="w-full mt-2">
                  <Link href="/login">Return to Login</Link>
                </Button>
              </div>
            ) : (
              <>
                <Button
                  variant="outline"
                  type="button"
                  className="w-full gap-2 border-border/80 h-10 text-xs font-medium"
                  onClick={handleGithubLogin}
                  disabled={githubLoading || loading}
                >
                  {githubLoading ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <GithubIcon className="h-4 w-4" />
                  )}
                  Continue with GitHub
                </Button>

                <div className="relative flex items-center justify-center">
                  <div className="absolute inset-0 flex items-center">
                    <span className="w-full border-t border-border/50" />
                  </div>
                  <span className="relative bg-card px-2 text-[10px] uppercase text-muted-foreground font-mono">
                    Or register with email
                  </span>
                </div>

                <form onSubmit={handleSignup} className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="email" className="text-xs font-medium">Work Email</Label>
                    <Input
                      id="email"
                      type="email"
                      placeholder="dev@company.com"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                      className="bg-background/50 h-10 text-xs"
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="company" className="text-xs font-medium">Company / Project (Optional)</Label>
                    <Input
                      id="company"
                      type="text"
                      placeholder="Acme AI Labs"
                      value={company}
                      onChange={(e) => setCompany(e.target.value)}
                      className="bg-background/50 h-10 text-xs"
                    />
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="password" className="text-xs font-medium">Password</Label>
                    <Input
                      id="password"
                      type="password"
                      placeholder="Minimum 8 characters"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                      minLength={8}
                      className="bg-background/50 h-10 text-xs"
                    />
                  </div>

                  <Button type="submit" className="w-full h-10 text-xs font-semibold shadow-md shadow-primary/20" disabled={loading}>
                    {loading ? (
                      <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                      "Create Free Developer Account"
                    )}
                  </Button>
                </form>
              </>
            )}
          </CardContent>
          <CardFooter className="flex justify-center border-t border-border/40 pt-4 text-xs text-muted-foreground">
            Already have an account?{" "}
            <Link href="/login" className="text-primary font-semibold hover:underline ml-1">
              Sign In
            </Link>
          </CardFooter>
        </Card>
      </div>
    </div>
  );
}
