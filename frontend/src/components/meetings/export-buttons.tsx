"use client";

import { Copy, Download, FileText } from "lucide-react";
import { Button } from "@/components/ui/button";
import { MeetingDetail, api } from "@/lib/api";
import { toast } from "@/hooks/use-toast";
import { getToken } from "@/lib/auth";

interface ExportButtonsProps {
  meeting: MeetingDetail;
}

export function ExportButtons({ meeting }: ExportButtonsProps) {
  const downloadFile = async (url: string, filename: string) => {
    const token = getToken();
    try {
      const response = await fetch(url, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!response.ok) throw new Error("Download failed");
      const blob = await response.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = filename;
      link.click();
      URL.revokeObjectURL(link.href);
      toast({ title: "Download started", description: filename });
    } catch {
      toast({ title: "Download failed", variant: "destructive" });
    }
  };

  const copyNotes = async () => {
    const sections = [
      `# ${meeting.title}`,
      "",
      "## Overview",
      meeting.overview || "",
      "",
      "## Summary",
      meeting.summary || "",
      "",
      "## Discussion",
      meeting.discussion || "",
      "",
      "## Action Items",
      ...meeting.action_items.map(
        (item) =>
          `- [${item.completed ? "x" : " "}] ${item.title} (${item.owner || "Unassigned"})`
      ),
      "",
      "## Risks",
      meeting.risks || "",
      "",
      "## Decisions",
      meeting.decisions || "",
      "",
      "## Follow Ups",
      meeting.follow_ups || "",
    ];

    try {
      await navigator.clipboard.writeText(sections.join("\n"));
      toast({ title: "Copied to clipboard" });
    } catch {
      toast({ title: "Failed to copy", variant: "destructive" });
    }
  };

  return (
    <div className="flex flex-wrap gap-2">
      <Button
        variant="outline"
        size="sm"
        className="gap-2"
        onClick={() =>
          downloadFile(api.getExportPdfUrl(meeting.id), `${meeting.title}.pdf`)
        }
      >
        <Download className="h-4 w-4" />
        Export PDF
      </Button>
      <Button
        variant="outline"
        size="sm"
        className="gap-2"
        onClick={() =>
          downloadFile(api.getExportMarkdownUrl(meeting.id), `${meeting.title}.md`)
        }
      >
        <FileText className="h-4 w-4" />
        Export Markdown
      </Button>
      <Button variant="outline" size="sm" className="gap-2" onClick={copyNotes}>
        <Copy className="h-4 w-4" />
        Copy Notes
      </Button>
    </div>
  );
}
