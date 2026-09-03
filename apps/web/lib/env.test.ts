import { describe, expect, it } from "vitest";

import { getPublicEnv } from "@/lib/env";

describe("getPublicEnv", () => {
  it("validates required public environment variables", () => {
    process.env.NEXT_PUBLIC_API_URL = "http://localhost:8000";
    process.env.NEXT_PUBLIC_APP_ENV = "development";

    const env = getPublicEnv();

    expect(env.NEXT_PUBLIC_API_URL).toBe("http://localhost:8000");
    expect(env.NEXT_PUBLIC_APP_ENV).toBe("development");
  });

  it("throws when API URL is invalid", () => {
    process.env.NEXT_PUBLIC_API_URL = "not-a-url";
    process.env.NEXT_PUBLIC_APP_ENV = "development";

    expect(() => getPublicEnv()).toThrow();
  });
});
