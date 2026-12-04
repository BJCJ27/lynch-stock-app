import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App.jsx";

const AAPL = {
  ticker: "AAPL",
  name: "Apple Inc.",
  sector: "Technology",
  growth_rate: 12,
  pe_ratio: 24,
  peg_ratio: 2,
  meets_lynch_target: false,
  is_favorite: false,
};

const json = (body, status = 200) =>
  Promise.resolve(new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } }));

// A tiny fake backend: favorites live in an array, stocks come from a lookup table.
function mockBackend() {
  const favorites = [];
  const stocks = { AAPL };
  const fetchMock = vi.fn((url, options = {}) => {
    const method = options.method || "GET";
    const path = new URL(url, "http://test").pathname;
    const ticker = decodeURIComponent(path.split("/").pop());

    if (path.startsWith("/api/stock/")) {
      const stock = stocks[ticker];
      if (!stock) return json({ detail: `Ticker '${ticker}' not found` }, 404);
      return json({ ...stock, is_favorite: favorites.some((f) => f.ticker === ticker) });
    }
    if (path === "/api/sectors") return json([...new Set(favorites.map((f) => f.sector))].sort());
    if (path === "/api/favorites") return json(favorites);
    if (path.startsWith("/api/favorites/") && method === "POST") {
      favorites.push({ ...stocks[ticker] });
      return json(stocks[ticker], 201);
    }
    if (path.startsWith("/api/favorites/") && method === "DELETE") {
      favorites.splice(favorites.findIndex((f) => f.ticker === ticker), 1);
      return json({ removed: ticker });
    }
    return json({}, 500);
  });
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

async function searchFor(user, ticker) {
  await user.type(screen.getByLabelText("Ticker symbol"), ticker);
  await user.click(screen.getByRole("button", { name: "Search" }));
}

describe("App", () => {
  let fetchMock;
  beforeEach(() => {
    fetchMock = mockBackend();
  });

  it("shows the empty favorites message on load", async () => {
    render(<App />);
    expect(await screen.findByText(/No favorites yet/)).toBeInTheDocument();
  });

  it("shows metrics for a valid ticker", async () => {
    const user = userEvent.setup();
    render(<App />);
    await searchFor(user, "aapl");

    expect(await screen.findByRole("heading", { name: "AAPL" })).toBeInTheDocument();
    expect(screen.getByText("12%")).toBeInTheDocument();
    expect(screen.getByText("24")).toBeInTheDocument();
    expect(screen.getByText(/misses Lynch's target/)).toBeInTheDocument();
  });

  it("shows the error pop-up for an unknown ticker, and OK closes it", async () => {
    const user = userEvent.setup();
    render(<App />);
    await searchFor(user, "ZZZZ");

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("Ticker not found")).toBeInTheDocument();
    expect(within(dialog).getByText(/"ZZZZ" isn't a valid US ticker/)).toBeInTheDocument();

    await user.click(within(dialog).getByRole("button", { name: "OK" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("favorites a stock and lists it with its industry", async () => {
    const user = userEvent.setup();
    render(<App />);
    await searchFor(user, "AAPL");
    await user.click(await screen.findByRole("button", { name: "Add to favorites" }));

    expect(await screen.findByRole("button", { name: "Remove from favorites" })).toBeInTheDocument();
    const table = await screen.findByRole("table");
    expect(within(table).getByText("AAPL")).toBeInTheDocument();
    expect(within(table).getByText("Technology")).toBeInTheDocument();
    expect(fetchMock).toHaveBeenCalledWith("/api/favorites/AAPL", { method: "POST" });
  });

  it("removes a favorite from the list", async () => {
    const user = userEvent.setup();
    render(<App />);
    await searchFor(user, "AAPL");
    await user.click(await screen.findByRole("button", { name: "Add to favorites" }));
    await user.click(await screen.findByRole("button", { name: "Remove AAPL" }));

    await waitFor(() => expect(screen.queryByRole("table")).not.toBeInTheDocument());
    expect(screen.getByText(/No favorites yet/)).toBeInTheDocument();
  });

  it("asks the backend for one sector when the filter changes", async () => {
    const user = userEvent.setup();
    render(<App />);
    await searchFor(user, "AAPL");
    await user.click(await screen.findByRole("button", { name: "Add to favorites" }));
    await screen.findByRole("option", { name: "Technology" });

    await user.selectOptions(screen.getByLabelText("Filter by industry"), "Technology");
    await waitFor(() =>
      expect(fetchMock).toHaveBeenCalledWith("/api/favorites?sector=Technology", undefined)
    );
  });
});
