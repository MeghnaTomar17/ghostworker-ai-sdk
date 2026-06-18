import { WorkflowDetail } from "@/components/workflow/WorkflowDetail";

type Props = {
  params: Promise<{ id: string }>;
};

export default async function WorkflowPage({ params }: Props) {
  const { id } = await params;
  return <WorkflowDetail workflowId={id} />;
}
