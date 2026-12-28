import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { DisclaimerBar, IllustrativeNote, StatusBadge } from "../components/ui";

describe("honesty affordances", () => {
  it("shows the prototype disclosure", () => {
    render(<DisclaimerBar />);
    expect(screen.getByRole("note")).toHaveTextContent(
      /Not for diagnosis, screening, treatment selection, prognosis, or clinical use/i,
    );
  });

  it("renders a distinct label for each status, never a blank badge", () => {
    const statuses = [
      "TRAINED_AND_EVALUATED",
      "DATA_AVAILABLE_NOT_TRAINED",
      "EDUCATIONAL_ONLY",
      "UNAVAILABLE",
    ] as const;
    const seen = new Set<string>();
    for (const s of statuses) {
      const { unmount } = render(<StatusBadge status={s} />);
      const text = screen.getByText(/./).textContent ?? "";
      expect(text.trim()).not.toBe("");
      seen.add(text);
      unmount();
    }
    expect(seen.size).toBe(statuses.length);
  });

  it("does not report an unknown status as trained", () => {
    // A status the backend might add later must never fall back to a success label.
    render(<StatusBadge status={"SOMETHING_NEW" as never} />);
    expect(screen.getByText(/unavailable/i)).toBeInTheDocument();
  });

  it("marks animation-derived values as illustrative", () => {
    render(<IllustrativeNote>Payload released is drawn, not measured.</IllustrativeNote>);
    expect(screen.getByText(/drawn, not measured/i)).toBeInTheDocument();
  });
});
