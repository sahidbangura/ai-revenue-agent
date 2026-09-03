import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StatusPanel } from "@/components/status-panel";

describe("StatusPanel", () => {
  it("renders platform status information", () => {
    render(
      <StatusPanel apiUrl="http://localhost:8000" appEnv="development" />,
    );

    expect(screen.getByRole("heading", { name: "System Status" })).toBeInTheDocument();
    expect(screen.getByText("Online")).toBeInTheDocument();
    expect(screen.getByText("development")).toBeInTheDocument();
    expect(screen.getByText("http://localhost:8000")).toBeInTheDocument();
  });
});
