"use client";

import { MeetingDetail } from "@/lib/api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { motion } from "framer-motion";

interface MeetingNotesProps {
  meeting: MeetingDetail;
}

function NoteSection({ title, content, delay }: { title: string; content: string | null; delay: number }) {
  if (!content) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay }}
    >
      <Card className="glass border-border/50">
        <CardHeader className="pb-3">
          <CardTitle className="text-lg">{title}</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="prose prose-invert prose-sm max-w-none">
            {content.split("\n").map((line, i) => (
              <p key={i} className="text-muted-foreground leading-relaxed">
                {line}
              </p>
            ))}
          </div>
        </CardContent>
      </Card>
    </motion.div>
  );
}

export function MeetingNotes({ meeting }: MeetingNotesProps) {
  const sections = [
    { title: "Overview", content: meeting.overview },
    { title: "Discussion", content: meeting.discussion },
    { title: "Risks", content: meeting.risks },
    { title: "Decisions", content: meeting.decisions },
    { title: "Follow Ups", content: meeting.follow_ups },
  ];

  return (
    <div className="space-y-4">
      {meeting.summary && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 rounded-xl gradient-primary/10 border border-primary/20 bg-primary/5"
        >
          <p className="text-sm font-medium text-primary mb-1">Executive Summary</p>
          <p className="text-foreground">{meeting.summary}</p>
        </motion.div>
      )}
      {sections.map((section, i) => (
        <NoteSection key={section.title} title={section.title} content={section.content} delay={0.1 * (i + 1)} />
      ))}
    </div>
  );
}
