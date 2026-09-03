import { OrganizationWorkspace } from "@/components/organization-workspace";

type OrganizationPageProps = {
  params: Promise<{ slug: string }>;
};

export default async function OrganizationPage({ params }: OrganizationPageProps) {
  const { slug } = await params;
  return (
    <main className="mx-auto min-h-full w-full max-w-5xl px-6 py-16">
      <OrganizationWorkspace slug={slug} />
    </main>
  );
}
