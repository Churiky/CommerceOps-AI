import { Badge } from "@/components/ui/Badge";
import type { JobStatus } from "@/types";

const STATUS_LABEL: Record<JobStatus, string> = {
  PENDING: "Đang chờ",
  RUNNING: "Đang chạy",
  COMPLETED: "Hoàn tất",
  FAILED: "Thất bại",
};

const STATUS_VARIANT = {
  PENDING: "neutral",
  RUNNING: "info",
  COMPLETED: "success",
  FAILED: "danger",
} as const;

export function JobStatusBadge({ status }: { status: JobStatus }) {
  return <Badge variant={STATUS_VARIANT[status]}>{STATUS_LABEL[status]}</Badge>;
}
