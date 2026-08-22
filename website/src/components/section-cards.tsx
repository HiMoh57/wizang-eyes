"use client"

import { Badge } from "@/components/ui/badge"
import {
  Card,
  CardAction,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import { TrendingUpIcon, ActivityIcon, ZapIcon, CheckCircle2Icon } from "lucide-react"

interface SectionCardsProps {
  metrics: {
    totalRequests: number
    avgLatency: number
    totalKeys: number
    successRate: number
  }
}

export function SectionCards({ metrics }: SectionCardsProps) {
  return (
    <div className="grid grid-cols-1 gap-4 px-4 *:data-[slot=card]:bg-linear-to-t *:data-[slot=card]:from-primary/5 *:data-[slot=card]:to-card *:data-[slot=card]:shadow-xs lg:px-6 @xl/main:grid-cols-2 @5xl/main:grid-cols-4 dark:*:data-[slot=card]:bg-card">
      <Card className="@container/card">
        <CardHeader>
          <CardDescription>Total API Requests</CardDescription>
          <CardTitle className="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl">
            {metrics.totalRequests.toLocaleString()}
          </CardTitle>
          <CardAction>
            <Badge variant="outline">
              <ActivityIcon className="mr-1 size-3" />
              All-time
            </Badge>
          </CardAction>
        </CardHeader>
        <CardFooter className="flex-col items-start gap-1.5 text-sm">
          <div className="line-clamp-1 flex gap-2 font-medium">
            Active extraction usage
          </div>
          <div className="text-muted-foreground">
            Counts against monthly quota
          </div>
        </CardFooter>
      </Card>

      <Card className="@container/card">
        <CardHeader>
          <CardDescription>Average Latency</CardDescription>
          <CardTitle className="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl">
            {metrics.avgLatency}ms
          </CardTitle>
          <CardAction>
            <Badge variant="outline">
              <ZapIcon className="mr-1 size-3" />
              p50
            </Badge>
          </CardAction>
        </CardHeader>
        <CardFooter className="flex-col items-start gap-1.5 text-sm">
          <div className="line-clamp-1 flex gap-2 font-medium">
            Fastest perception engine
          </div>
          <div className="text-muted-foreground">
            Measured from request to response
          </div>
        </CardFooter>
      </Card>

      <Card className="@container/card">
        <CardHeader>
          <CardDescription>Active API Keys</CardDescription>
          <CardTitle className="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl">
            {metrics.totalKeys}
          </CardTitle>
          <CardAction>
            <Badge variant="outline">
              <TrendingUpIcon className="mr-1 size-3" />
              Secure
            </Badge>
          </CardAction>
        </CardHeader>
        <CardFooter className="flex-col items-start gap-1.5 text-sm">
          <div className="line-clamp-1 flex gap-2 font-medium">
            Environment tokens
          </div>
          <div className="text-muted-foreground">
            Manage in API Keys tab
          </div>
        </CardFooter>
      </Card>

      <Card className="@container/card">
        <CardHeader>
          <CardDescription>Success Rate</CardDescription>
          <CardTitle className="text-2xl font-semibold tabular-nums @[250px]/card:text-3xl">
            {metrics.successRate.toFixed(1)}%
          </CardTitle>
          <CardAction>
            <Badge variant="outline">
              <CheckCircle2Icon className="mr-1 size-3 text-green-500" />
              Healthy
            </Badge>
          </CardAction>
        </CardHeader>
        <CardFooter className="flex-col items-start gap-1.5 text-sm">
          <div className="line-clamp-1 flex gap-2 font-medium">
            HTTP 200 OK responses
          </div>
          <div className="text-muted-foreground">
            Reliable uptime performance
          </div>
        </CardFooter>
      </Card>
    </div>
  )
}
