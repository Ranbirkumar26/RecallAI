import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";

describe("App", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(() =>
        Promise.resolve({
          ok: true,
          json: () => Promise.resolve([]),
        }),
      ),
    );
    vi.stubGlobal("URL", {
      createObjectURL: vi.fn(() => "blob:recallai"),
      revokeObjectURL: vi.fn(),
    });
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders the core RecallAI workspace", async () => {
    render(<App />);

    expect(screen.getByRole("heading", { name: "RecallAI" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Create an object memory" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Search memories" })).toBeInTheDocument();
    await waitFor(() => expect(fetch).toHaveBeenCalledWith("/api/objects"));
  });
});

