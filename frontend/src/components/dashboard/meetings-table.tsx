"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import { Calendar, ChevronRight, Clock, Loader2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { MeetingListItem } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

interface MeetingsTableProps {
  meetings: MeetingListItem[];
}

const statusConfig: Record<string, { label: string; variant: "default" | "secondary" | "success" | "warning" | "destructive" }> = {
  processing: { label: "Processing", variant: "warning" },
  transcribing: { label: "Transcribing", variant: "warning" },
  analyzing: { label: "Analyzing", variant: "warning" },
  completed: { label: "Completed", variant: "success" },
  failed: { label: "Failed", variant: "destructive" },
};

export function MeetingsTable({ meetings }: MeetingsTableProps) {
  if (meetings.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-16 text-center">
        <div className="p-4 rounded-full bg-muted/50 mb-4">
          <Calendar className="h-8 w-8 text-muted-foreground" />
        </div>
        <h3 className="text-lg font-semibold mb-1">No meetings yet</h3>
        <p className="text-muted-foreground text-sm max-w-sm">
          Upload your first meeting recording to get AI-powered notes, action items, and insights.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full">
        <thead>
          <tr className="border-b border-border/50">
            <th className="text-left py-3 px-4 text-sm font-medium text-muted-foreground">Meeting</th>
            <th className="text-left py-3 px-4 text-sm font-medium text-muted-foreground hidden md:table-cell">Status</th>
            <th className="text-left py-3 px-4 text-sm font-medium text-muted-foreground hidden lg:table-cell">Tasks</th>
            <th className="text-left py-3 px-4 text-sm font-medium text-muted-foreground hidden sm:table-cell">Date</th>
            <th className="py-3 px-4"></th>
          </tr>
        </thead>
        <tbody>
          {meetings.map((meeting, index) => {
            const status = statusConfig[meeting.status] || statusConfig.processing;
            const isProcessing = ["processing", "transcribing", "analyzing"].includes(meeting.status);

            return (
              <motion.tr
                key={meeting.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="border-b border-border/30 hover:bg-muted/30 transition-colors group"
              >
                <td className="py-4 px-4">
                  <Link href={`/meetings/${meeting.id}`} className="block">
                    <p className="font-medium group-hover:text-primary transition-colors">{meeting.title}</p>
                    {meeting.summary && (
                      <p className="text-sm text-muted-foreground line-clamp-1 mt-0.5">{meeting.summary}</p>
                    )}
                  </Link>
                </td>
                <td className="py-4 px-4 hidden md:table-cell">
                  <Badge variant={status.variant} className="gap-1">
                    {isProcessing && <Loader2 className="h-3 w-3 animate-spin" />}
                    {status.label}
                  </Badge>
                </td>
                <td className="py-4 px-4 hidden lg:table-cell">
                  <span className="text-sm">
                    {meeting.pending_tasks_count > 0 ? (
                      <span className="text-amber-400">{meeting.pending_tasks_count} pending</span>
                    ) : (
                      <span className="text-muted-foreground">{meeting.action_items_count} total</span>
                    )}
                  </span>
                </td>
                <td className="py-4 px-4 hidden sm:table-cell">
                  <div className="flex items-center gap-1.5 text-sm text-muted-foreground">
                    <Clock className="h-3.5 w-3.5" />
                    {formatDateTime(meeting.created_at)}
                  </div>
                </td>
                <td className="py-4 px-4">
                  <Link href={`/meetings/${meeting.id}`}>
                    <ChevronRight className="h-5 w-5 text-muted-foreground group-hover:text-primary transition-colors" />
                  </Link>
                </td>
              </motion.tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
