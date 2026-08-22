"use client"

import * as React from "react"
import { LayoutDashboardIcon, KeyIcon, CreditCardIcon, ActivityIcon, BookOpenIcon, EyeIcon } from "lucide-react"

import { NavMain } from "@/components/nav-main"
import { NavUser } from "@/components/nav-user"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"
import Link from "next/link"
import { createClient } from "@/lib/supabase/client"

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  const [user, setUser] = React.useState<any>(null)

  React.useEffect(() => {
    const supabase = createClient()
    supabase.auth.getUser().then(({ data: { user } }) => {
      if (user) setUser(user)
    })
  }, [])

  const navData = {
    user: {
      name: user?.user_metadata?.company || "Developer",
      email: user?.email || "",
      avatar: "",
    },
    navMain: [
      {
        title: "Overview",
        url: "/dashboard",
        icon: <LayoutDashboardIcon />,
      },
      {
        title: "API Keys",
        url: "/dashboard/keys",
        icon: <KeyIcon />,
      },
      {
        title: "Billing & Quota",
        url: "/dashboard/billing",
        icon: <CreditCardIcon />,
      },
      {
        title: "Usage Telemetry",
        url: "/dashboard/usage",
        icon: <ActivityIcon />,
      },
    ],
    navDocs: [
      {
        title: "Documentation",
        url: "/docs",
        icon: <BookOpenIcon />,
      }
    ]
  }

  return (
    <Sidebar collapsible="icon" {...props}>
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg" render={<Link href="/dashboard" />}>
              <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                <EyeIcon className="size-4" />
              </div>
              <div className="flex flex-col gap-0.5 leading-none">
                <span className="font-semibold">Wizang EYES</span>
                <span className="text-xs font-mono text-muted-foreground">CONSOLE</span>
              </div>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      
      <SidebarContent>
        <NavMain items={navData.navMain} />
        {/* We can reuse NavMain component for Docs link since they have same prop structure */}
        <div className="mt-auto">
          <NavMain items={navData.navDocs} />
        </div>
      </SidebarContent>

      <SidebarFooter>
        <NavUser user={navData.user} />
      </SidebarFooter>
    </Sidebar>
  )
}
