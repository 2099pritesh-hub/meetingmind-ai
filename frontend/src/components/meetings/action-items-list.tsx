"use client";

import { ActionItem, api } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { Checkbox } from "@/components/ui/checkbox";
import { Badge } from "@/components/ui/badge";
import { toast } from "@/hooks/use-toast";
import { User, Calendar, AlertCircle } from "lucide-react";
import { motion } from "framer-motion";

interface ActionItemsListProps {
  items: ActionItem[];
  onUpdate?: () => void;
}

const priorityColors: Record<string, string> = {
  high: "text-red-400 bg-red-500/10 border-red-500/20",
  medium: "text-amber-400 bg-amber-500/10 border-amber-500/20",
  low: "text-emerald-400 bg-emerald-500/10 border-emerald-500/20",
};

export function ActionItemsList({ items, onUpdate }: ActionItemsListProps) {
  const handleToggle = async (item: ActionItem) => {
    try {
      await api.updateActionItem(item.id, { completed: !item.completed });
      onUpdate?.();
      toast({
        title: item.completed ? "Task reopened" : "Task completed",
        description: item.title,
      });
    } catch {
      toast({
        title: "Failed to update task",
        variant: "destructive",
      });
    }
  };

  if (items.length === 0) {
    return (
      <div className="text-center py-8 text-muted-foreground">
        <AlertCircle className="h-8 w-8 mx-auto mb-2 opacity-50" />
        <p>No action items identified in this meeting.</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {items.map((item, index) => (
        <motion.div
          key={item.id}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: index * 0.05 }}
          className={`flex items-start gap-3 p-4 rounded-lg border border-border/50 bg-card/50 hover:bg-card transition-colors ${
            item.completed ? "opacity-60" : ""
          }`}
        >
          <Checkbox
            checked={item.completed}
            onCheckedChange={() => handleToggle(item)}
            className="mt-0.5"
          />
          <div className="flex-1 min-w-0">
            <p className={`font-medium ${item.completed ? "line-through text-muted-foreground" : ""}`}>
              {item.title}
            </p>
            {item.description && (
              <p className="text-sm text-muted-foreground mt-1">{item.description}</p>
            )}
            <div className="flex flex-wrap items-center gap-2 mt-2">
              {item.owner && (
                <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
                  <User className="h-3 w-3" />
                  {item.owner}
                </span>
              )}
              {item.due_date && (
                <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
                  <Calendar className="h-3 w-3" />
                  {formatDate(item.due_date)}
                </span>
              )}
              <Badge
                variant="outline"
                className={`text-xs ${priorityColors[item.priority] || priorityColors.medium}`}
              >
                {item.priority}
              </Badge>
            </div>
          </div>
        </motion.div>
      ))}
    </div>
  );
}
