import { ChartAreaInteractive } from "@/components/chart-area-interactive"
import { SectionCards } from "@/components/section-cards"
import { DataTable } from "@/components/data-table"
import { createClient } from "@/lib/supabase/server"
import { redirect } from "next/navigation"

export default async function DashboardOverviewPage() {
  const supabase = await createClient()

  const {
    data: { user },
  } = await supabase.auth.getUser()

  if (!user) {
    redirect("/login")
  }

  // 1. Fetch API Keys count
  const { count: keysCount } = await supabase
    .from("api_keys")
    .select("*", { count: "exact", head: true })
    .eq("user_id", user.id)
    .eq("is_active", true)

  // 2. Fetch Usage Logs (all-time for basic metrics)
  const { data: usageLogs, error: usageError } = await supabase
    .from("usage_logs")
    .select("*")
    .eq("user_id", user.id)
    .order("created_at", { ascending: false })

  const logs = usageLogs || []

  // Calculate real metrics
  const totalRequests = logs.length
  
  let avgLatency = 0
  let successRate = 100

  if (totalRequests > 0) {
    const totalLatency = logs.reduce((sum, log) => sum + (log.latency_ms || 0), 0)
    avgLatency = Math.round(totalLatency / totalRequests)
    
    const successfulRequests = logs.filter(log => log.status_code >= 200 && log.status_code < 300).length
    successRate = (successfulRequests / totalRequests) * 100
  }

  const metrics = {
    totalRequests,
    avgLatency,
    totalKeys: keysCount || 0,
    successRate
  }

  // Calculate chart data (group by date)
  const chartDataMap: Record<string, number> = {}
  
  // Initialize last 7 days with 0 to ensure the chart looks nice even if no data
  for (let i = 6; i >= 0; i--) {
    const d = new Date()
    d.setDate(d.getDate() - i)
    const dateStr = d.toISOString().split('T')[0]
    chartDataMap[dateStr] = 0
  }

  logs.forEach(log => {
    const dateStr = new Date(log.created_at).toISOString().split('T')[0]
    if (chartDataMap[dateStr] !== undefined) {
      chartDataMap[dateStr] += 1
    } else {
      chartDataMap[dateStr] = 1
    }
  })

  // Sort dates
  const chartData = Object.keys(chartDataMap)
    .sort()
    .map(date => ({
      date,
      requests: chartDataMap[date]
    }))

  return (
    <div className="flex flex-1 flex-col gap-4 md:gap-6">
      <SectionCards metrics={metrics} />
      <div className="px-0 lg:px-6">
        <ChartAreaInteractive chartData={chartData} />
      </div>
      <DataTable data={logs.slice(0, 50)} />
    </div>
  )
}
