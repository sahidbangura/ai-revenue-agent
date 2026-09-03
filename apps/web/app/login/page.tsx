import { LoginForm } from "@/components/login-form";

export default function LoginPage() {
  return (
    <main className="mx-auto flex min-h-full w-full max-w-md flex-col justify-center px-6 py-16">
      <h1 className="mb-6 text-3xl font-semibold">Sign in</h1>
      <LoginForm />
    </main>
  );
}
