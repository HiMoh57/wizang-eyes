"use client"

import * as React from "react"
import {
  createColumnHelper,
  createFilteredRowModel,
  createPaginatedRowModel,
  createSortedRowModel,
  FlexRender,
  rowPaginationFeature,
  rowSortingFeature,
  columnFilteringFeature,
  columnVisibilityFeature,
  tableFeatures,
  useTable,
  type SortingState,
} from "@tanstack/react-table"
import { z } from "zod"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { ChevronLeftIcon, ChevronRightIcon, ChevronsLeftIcon, ChevronsRightIcon } from "lucide-react"

export const logSchema = z.object({
  id: z.string(),
  endpoint: z.string(),
  status_code: z.number(),
  latency_ms: z.number(),
  tokens_extracted: z.number(),
  created_at: z.string(),
})

const features = tableFeatures({
  columnFilteringFeature,
  columnVisibilityFeature,
  rowPaginationFeature,
  rowSortingFeature,
  filteredRowModel: createFilteredRowModel(),
  paginatedRowModel: createPaginatedRowModel(),
  sortedRowModel: createSortedRowModel(),
})

const columnHelper = createColumnHelper<typeof features, z.infer<typeof logSchema>>()

const columns = columnHelper.columns([
  columnHelper.accessor("endpoint", {
    header: "Endpoint",
    cell: ({ row }) => (
      <div className="font-mono text-xs">{row.original.endpoint}</div>
    ),
  }),
  columnHelper.accessor("status_code", {
    header: "Status",
    cell: ({ row }) => {
      const code = row.original.status_code
      const isSuccess = code >= 200 && code < 300
      return (
        <Badge variant={isSuccess ? "default" : "destructive"} className="px-1.5 text-xs">
          {code}
        </Badge>
      )
    },
  }),
  columnHelper.accessor("latency_ms", {
    header: () => <div className="text-right">Latency</div>,
    cell: ({ row }) => (
      <div className="text-right font-mono text-xs">{row.original.latency_ms}ms</div>
    ),
  }),
  columnHelper.accessor("tokens_extracted", {
    header: () => <div className="text-right">Tokens</div>,
    cell: ({ row }) => (
      <div className="text-right font-mono text-xs">{row.original.tokens_extracted}</div>
    ),
  }),
  columnHelper.accessor("created_at", {
    header: () => <div className="text-right">Timestamp</div>,
    cell: ({ row }) => (
      <div className="text-right text-xs text-muted-foreground">
        {new Date(row.original.created_at).toLocaleString()}
      </div>
    ),
  }),
])

export function DataTable({ data: initialData }: { data: z.infer<typeof logSchema>[] }) {
  const [data] = React.useState(() => initialData)
  const [sorting, setSorting] = React.useState<SortingState>([])
  const [pagination, setPagination] = React.useState({
    pageIndex: 0,
    pageSize: 10,
  })

  const table = useTable({
    features,
    data,
    columns,
    state: {
      sorting,
      pagination,
    },
    getRowId: (row) => row.id,
    onSortingChange: setSorting,
    onPaginationChange: setPagination,
  })

  return (
    <div className="flex flex-col gap-4 px-4 lg:px-6 mb-8">
      <div className="text-lg font-semibold tracking-tight">Recent Activity</div>
      <div className="overflow-hidden rounded-lg border">
        <Table>
          <TableHeader className="bg-muted">
            {table.getHeaderGroups().map((headerGroup) => (
              <TableRow key={headerGroup.id}>
                {headerGroup.headers.map((header) => (
                  <TableHead key={header.id} colSpan={header.colSpan}>
                    {header.isPlaceholder ? null : (
                      <FlexRender header={header} />
                    )}
                  </TableHead>
                ))}
              </TableRow>
            ))}
          </TableHeader>
          <TableBody>
            {table.getRowModel().rows?.length ? (
              table.getRowModel().rows.map((row) => (
                <TableRow key={row.id}>
                  {row.getVisibleCells().map((cell) => (
                    <TableCell key={cell.id}>
                      <FlexRender cell={cell} />
                    </TableCell>
                  ))}
                </TableRow>
              ))
            ) : (
              <TableRow>
                <TableCell colSpan={columns.length} className="h-24 text-center text-muted-foreground">
                  No activity found.
                </TableCell>
              </TableRow>
            )}
          </TableBody>
        </Table>
      </div>

      {table.getPageCount() > 1 && (
        <div className="flex items-center justify-end gap-2 text-sm font-medium">
          <div className="flex w-fit items-center justify-center text-sm font-medium mr-4">
            Page {table.state.pagination.pageIndex + 1} of {table.getPageCount()}
          </div>
          <Button
            variant="outline"
            className="size-8"
            size="icon"
            onClick={() => table.previousPage()}
            disabled={!table.getCanPreviousPage()}
          >
            <span className="sr-only">Go to previous page</span>
            <ChevronLeftIcon className="size-4" />
          </Button>
          <Button
            variant="outline"
            className="size-8"
            size="icon"
            onClick={() => table.nextPage()}
            disabled={!table.getCanNextPage()}
          >
            <span className="sr-only">Go to next page</span>
            <ChevronRightIcon className="size-4" />
          </Button>
        </div>
      )}
    </div>
  )
}
