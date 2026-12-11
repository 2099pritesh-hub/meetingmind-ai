"use client";

import { useCallback, useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Calendar, CheckCircle2, Clock, ListTodo } from "lucide-react";
import { AuthGuard } from "@/components/layout/auth-guard";
import { Sidebar } from "@/components/layout/sidebar";
import { StatsCard } from "@/components/dashboard/stats-card";
import { MeetingsTable } from "@/components/dashboard/meetings-table";
import { UploadDialog } from "@/components/meetings/upload-dialog";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api, DashboardStats, MeetingListItem } from "@/lib/api";

export default function DashboardPage() {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [meetings, setMeetings] = useState<MeetingListItem[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    try {
      const [statsData, meetingsData] = await Promise.all([
        api.getDashboardStats(),
        api.getMeetings(),
      ]);
      setStats(statsData);
      setMeetings(meetingsData);
    } catch {
      // handled by api client
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 10000);
    return () => clearInterval(interval);
  }, [fetchData]);

  return (
    <AuthGuard>
      <div className="min-h-screen gradient-mesh">
        <Sidebar />
        <main className="lg:pl-64 p-6 lg:p-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-7xl mx-auto"
          >
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8 mt-12 lg:mt-0">
              <div>
                <h1 className="text-3xl font-bold">Dashboard</h1>
                <p className="text-muted-foreground mt-1">
                  Overview of your meetings and tasks
                </p>
              </div>
              <UploadDialog onUploadComplete={fetchData} />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
              {loading ? (
                Array.from({ length: 4 }).map((_, i) => (
                  <Skeleton key={i} className="h-28 rounded-xl" />
                ))
              ) : (
                <>
                  <StatsCard
                    title="Total Meetings"
                    value={stats?.total_meetings ?? 0}
                    icon={Calendar}
                    gradient="bg-gradient-to-br from-zinc-100 to-zinc-300"
                    delay={0}
                  />
                  <StatsCard
                    title="Pending Tasks"
                    value={stats?.pending_tasks ?? 0}
                    icon={ListTodo}
                    gradient="bg-gradient-to-br from-zinc-200 to-zinc-400"
                    delay={0.1}
                  />
                  <StatsCard
                    title="Completed Tasks"
                    value={stats?.completed_tasks ?? 0}
                    icon={CheckCircle2}
                    gradient="bg-gradient-to-br from-zinc-100 to-zinc-300"
                    delay={0.2}
                  />
                  <StatsCard
                    title="Upcoming Meetings"
                    value={stats?.upcoming_meetings ?? 0}
                    icon={Clock}
                    gradient="bg-gradient-to-br from-zinc-300 to-zinc-500"
                    delay={0.3}
                  />
                </>
              )}
            </div>

            <Card className="glass border-border/50">
              <CardHeader>
                <CardTitle>Recent Meetings</CardTitle>
              </CardHeader>
              <CardContent>
                {loading ? (
                  <div className="space-y-4">
                    {Array.from({ length: 5 }).map((_, i) => (
                      <Skeleton key={i} className="h-16 rounded-lg" />
                    ))}
                  </div>
                ) : (
                  <MeetingsTable meetings={meetings} />
                )}
              </CardContent>
            </Card>
          </motion.div>
        </main>
      </div>
    </AuthGuard>
  );
}
