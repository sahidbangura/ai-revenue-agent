import { RegisterForm } from "@/components/register-form";

export default function RegisterPage() {
  return (
    <main className="mx-auto flex min-h-full w-full max-w-md flex-col justify-center px-6 py-16">
      <h1 className="mb-6 text-3xl font-semibold">Create account</h1>
      <RegisterForm />
    </main>
  );
}
