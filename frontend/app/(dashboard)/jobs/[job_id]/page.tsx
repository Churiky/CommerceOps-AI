import { JobDetailView } from "@/components/jobs/JobDetailView";

export default async function JobDetailPage({
  params,
  searchParams,
}: {
  params: Promise<{ job_id: string }>;
  searchParams: Promise<{ accepted?: string }>;
}) {
  const [{ job_id: jobId }, query] = await Promise.all([params, searchParams]);
  return <JobDetailView jobId={jobId} retryAccepted={query.accepted === "1"} />;
}
