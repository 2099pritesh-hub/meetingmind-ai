"use client";

import { useCallback, useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  Loader2,
  Trash2,
  Users,
  AlertTriangle,
} from "lucide-react";
import { AuthGuard } from "@/components/layout/auth-guard";
import { Sidebar } from "@/components/layout/sidebar";
import { MeetingNotes } from "@/components/meetings/meeting-notes";
import { ActionItemsList } from "@/components/meetings/action-items-list";
import { ChatPanel } from "@/components/meetings/chat-panel";
import { ExportButtons } from "@/components/meetings/export-buttons";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { api, MeetingDetail } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import { toast } from "@/hooks/use-toast";

const statusConfig: Record<string, { label: string; variant: "default" | "secondary" | "success" | "warning" | "destructive" }> = {
  processing: { label: "Processing", variant: "warning" },
  transcribing: { label: "Transcribing", variant: "warning" },
  analyzing: { label: "Analyzing", variant: "warning" },
  completed: { label: "Completed", variant: "success" },
  failed: { label: "Failed", variant: "destructive" },
};

export default function MeetingDetailPage() {
  const params = useParams();
  const router = useRouter();
  const meetingId = Number(params.id);

  const [meeting, setMeeting] = useState<MeetingDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);

  const fetchMeeting = useCallback(async () => {
    try {
      const data = await api.getMeeting(meetingId);
      setMeeting(data);
    } catch {
      toast({ title: "Meeting not found", variant: "destructive" });
      router.push("/dashboard");
    } finally {
      setLoading(false);
    }
  }, [meetingId, router]);

  useEffect(() => {
    fetchMeeting();
    const isProcessing = meeting?.status && ["processing", "transcribing", "analyzing"].includes(meeting.status);
    if (isProcessing || !meeting) {
      const interval = setInterval(fetchMeeting, 5000);
      return () => clearInterval(interval);
    }
  }, [fetchMeeting, meeting?.status]);

  const handleDelete = async () => {
    if (!confirm("Are you sure you want to delete this meeting?")) return;
    setDeleting(true);
    try {
      await api.deleteMeeting(meetingId);
      toast({ title: "Meeting deleted" });
      router.push("/dashboard");
    } catch {
      toast({ title: "Failed to delete", variant: "destructive" });
    } finally {
      setDeleting(false);
    }
  };

  const isProcessing = meeting && ["processing", "transcribing", "analyzing"].includes(meeting.status);
  const status = meeting ? statusConfig[meeting.status] || statusConfig.processing : null;

  return (
    <AuthGuard>
      <div className="min-h-screen gradient-mesh">
        <Sidebar />
        <main className="lg:pl-64 p-6 lg:p-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-5xl mx-auto mt-12 lg:mt-0"
          >
            <div className="mb-6">
              <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-foreground transition-colors mb-4"
              >
                <ArrowLeft className="h-4 w-4" />
                Back to Dashboard
              </Link>

              {loading ? (
                <div className="space-y-3">
                  <Skeleton className="h-8 w-2/3" />
                  <Skeleton className="h-4 w-1/3" />
                </div>
              ) : meeting ? (
                <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-4">
                  <div>
                    <div className="flex items-center gap-3 mb-2">
                      <h1 className="text-2xl sm:text-3xl font-bold">{meeting.title}</h1>
                      {status && (
                        <Badge variant={status.variant} className="gap-1">
                          {isProcessing && <Loader2 className="h-3 w-3 animate-spin" />}
                          {status.label}
                        </Badge>
                      )}
                    </div>
                    <p className="text-muted-foreground text-sm">
                      {formatDateTime(meeting.created_at)}
                      {meeting.speakers && (
                        <span className="inline-flex items-center gap-1 ml-3">
                          <Users className="h-3.5 w-3.5" />
                          {meeting.speakers}
                        </span>
                      )}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    {meeting.status === "completed" && <ExportButtons meeting={meeting} />}
                    <Button
                      variant="outline"
                      size="icon"
                      onClick={handleDelete}
                      disabled={deleting}
                      className="text-destructive hover:text-destructive"
                    >
                      <Trash2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              ) : null}
            </div>

            {isProcessing && (
              <Card className="glass border-primary/20 mb-6">
                <CardContent className="p-6">
                  <div className="flex items-center gap-4">
                    <div className="p-3 rounded-full bg-primary/10">
                      <Loader2 className="h-6 w-6 text-primary animate-spin" />
                    </div>
                    <div>
                      <p className="font-medium">Processing your meeting...</p>
                      <p className="text-sm text-muted-foreground">
                        {meeting?.status === "transcribing"
                          ? "Transcribing audio with Whisper AI"
                          : meeting?.status === "analyzing"
                          ? "Generating notes and extracting action items"
                          : "Upload complete, starting analysis"}
                      </p>
                    </div>
                  </div>
                  <div className="mt-4 h-1.5 bg-muted rounded-full overflow-hidden">
                    <motion.div
                      className="h-full gradient-primary"
                      initial={{ width: "10%" }}
                      animate={{
                        width:
                          meeting?.status === "transcribing"
                            ? "50%"
                            : meeting?.status === "analyzing"
                            ? "80%"
                            : "30%",
                      }}
                      transition={{ duration: 1 }}
                    />
                  </div>
                </CardContent>
              </Card>
            )}

            {meeting?.status === "failed" && (
              <Card className="glass border-destructive/20 mb-6">
                <CardContent className="p-6 flex items-center gap-4">
                  <AlertTriangle className="h-6 w-6 text-destructive" />
                  <div>
                    <p className="font-medium">Processing failed</p>
                    <p className="text-sm text-muted-foreground">
                      Something went wrong while processing this meeting. Please try uploading again.
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}

            {loading ? (
              <div className="space-y-4">
                <Skeleton className="h-40 rounded-xl" />
                <Skeleton className="h-60 rounded-xl" />
              </div>
            ) : meeting?.status === "completed" ? (
              <Tabs defaultValue="notes" className="space-y-6">
                <TabsList className="grid w-full grid-cols-3">
                  <TabsTrigger value="notes">Notes</TabsTrigger>
                  <TabsTrigger value="actions">
                    Action Items ({meeting.action_items.length})
                  </TabsTrigger>
                  <TabsTrigger value="chat">AI Chat</TabsTrigger>
                </TabsList>

                <TabsContent value="notes">
                  <MeetingNotes meeting={meeting} />
                </TabsContent>

                <TabsContent value="actions">
                  <Card className="glass border-border/50">
                    <CardHeader>
                      <CardTitle>Action Items</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <ActionItemsList items={meeting.action_items} onUpdate={fetchMeeting} />
                    </CardContent>
                  </Card>
                </TabsContent>

                <TabsContent value="chat">
                  <Card className="glass border-border/50">
                    <CardHeader>
                      <CardTitle>Ask MeetingMind</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <ChatPanel meetingId={meeting.id} />
                    </CardContent>
                  </Card>
                </TabsContent>
              </Tabs>
            ) : null}
          </motion.div>
        </main>
      </div>
    </AuthGuard>
  );
}
