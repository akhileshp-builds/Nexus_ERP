import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import LedgersPage from "./LedgersPage.jsx";

const mockNotifySuccess = vi.fn();
const mockNotifyError = vi.fn();

vi.mock("../../../hooks/useCompany.js", () => ({
  default: () => ({
    activeCompany: { id: "comp-1", name: "Acme Trading" },
    hasPermission: (perm) =>
      perm === "ledgers:view" || perm === "ledgers:manage",
  }),
}));

vi.mock("../../../hooks/useNotification.js", () => ({
  default: () => ({
    notifySuccess: mockNotifySuccess,
    notifyError: mockNotifyError,
  }),
}));

vi.mock("../../../services/ledgerService.js", () => ({
  default: {
    list: vi.fn(),
    retrieve: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    deactivate: vi.fn(),
  },
}));

vi.mock("../../../services/accountGroupService.js", () => ({
  default: {
    list: vi.fn(),
  },
}));

import accountGroupService from "../../../services/accountGroupService.js";
import ledgerService from "../../../services/ledgerService.js";

const mockGroups = [
  {
    id: "ag-1",
    group_code: "AST-01",
    group_name: "Current Assets",
    group_type: "Asset",
    is_active: true,
  },
  {
    id: "ag-2",
    group_code: "LIA-01",
    group_name: "Current Liabilities",
    group_type: "Liability",
    is_active: true,
  },
];

const mockLedgers = [
  {
    id: "ldg-1",
    ledger_code: "LDG-001",
    ledger_name: "Cash in Hand",
    account_group: "ag-1",
    account_group_detail: mockGroups[0],
    opening_balance: "10000.0000",
    balance_type: "Debit",
    notes: "Office petty cash",
    is_active: true,
  },
  {
    id: "ldg-2",
    ledger_code: "LDG-002",
    ledger_name: "Accounts Payable",
    account_group: "ag-2",
    account_group_detail: mockGroups[1],
    opening_balance: "4500.0000",
    balance_type: "Credit",
    notes: "Supplier balances",
    is_active: true,
  },
];

describe("LedgersPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    accountGroupService.list.mockResolvedValue({
      count: mockGroups.length,
      results: mockGroups,
    });
    ledgerService.list.mockResolvedValue({
      count: mockLedgers.length,
      results: mockLedgers,
    });
  });

  it("renders loading state initially and then displays ledgers", async () => {
    render(<LedgersPage />);

    expect(screen.getByRole("heading", { name: "Ledgers" })).toBeInTheDocument();
    expect(screen.getByText(/Loading ledgers/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Cash in Hand")).toBeInTheDocument();
      expect(screen.getByText("Accounts Payable")).toBeInTheDocument();
    });
  });

  it("renders empty state when no ledgers exist", async () => {
    ledgerService.list.mockResolvedValueOnce({ count: 0, results: [] });

    render(<LedgersPage />);

    expect(await screen.findByText("No ledgers found")).toBeInTheDocument();
  });

  it("populates account group dropdown and Debit/Credit options on add form", async () => {
    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Ledger/i })[0]);

    const groupSelect = screen.getByLabelText(/^Account Group/i);
    expect(groupSelect).toHaveTextContent("Current Assets (Asset)");
    expect(groupSelect).toHaveTextContent("Current Liabilities (Liability)");

    const balanceSelect = screen.getByLabelText(/^Balance Type/i);
    const balanceValues = Array.from(balanceSelect.querySelectorAll("option")).map(
      (o) => o.value
    );
    expect(balanceValues).toEqual(["Debit", "Credit"]);
  });

  it("validates required fields and rejects negative opening balance", async () => {
    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Ledger/i })[0]);
    fireEvent.change(screen.getByLabelText(/Opening Balance/i), {
      target: { value: "-25" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    expect(await screen.findByText("Ledger code is required.")).toBeInTheDocument();
    expect(screen.getByText("Ledger name is required.")).toBeInTheDocument();
    expect(screen.getByText("Account group is required.")).toBeInTheDocument();
    expect(
      screen.getByText("Opening balance must be zero or a positive amount.")
    ).toBeInTheDocument();
    expect(ledgerService.create).not.toHaveBeenCalled();
  });

  it("creates a new ledger successfully", async () => {
    const createdLedger = {
      id: "ldg-3",
      ledger_code: "LDG-003",
      ledger_name: "HDFC Bank",
      account_group: "ag-1",
      account_group_detail: mockGroups[0],
      opening_balance: "25000.50",
      balance_type: "Debit",
      notes: "Primary bank",
      is_active: true,
    };
    ledgerService.create.mockResolvedValue(createdLedger);
    ledgerService.list
      .mockResolvedValueOnce({ count: mockLedgers.length, results: mockLedgers })
      .mockResolvedValueOnce({ count: 3, results: [...mockLedgers, createdLedger] });

    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Ledger/i })[0]);
    fireEvent.change(screen.getByLabelText(/Ledger Code/i), {
      target: { value: "LDG-003" },
    });
    fireEvent.change(screen.getByLabelText(/Ledger Name/i), {
      target: { value: "HDFC Bank" },
    });
    fireEvent.change(screen.getByLabelText(/^Account Group/i), {
      target: { value: "ag-1" },
    });
    fireEvent.change(screen.getByLabelText(/Opening Balance/i), {
      target: { value: "25000.50" },
    });
    fireEvent.change(screen.getByLabelText(/^Balance Type/i), {
      target: { value: "Debit" },
    });
    fireEvent.change(screen.getByLabelText(/Notes/i), {
      target: { value: "Primary bank" },
    });

    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    await waitFor(() => {
      expect(ledgerService.create).toHaveBeenCalledWith({
        ledger_code: "LDG-003",
        ledger_name: "HDFC Bank",
        account_group: "ag-1",
        opening_balance: "25000.50",
        balance_type: "Debit",
        notes: "Primary bank",
        is_active: true,
      });
      expect(mockNotifySuccess).toHaveBeenCalledWith('Ledger "HDFC Bank" created.');
    });
  });

  it("edits an existing ledger", async () => {
    const updatedLedger = {
      ...mockLedgers[0],
      ledger_name: "Main Cash Register",
    };
    ledgerService.update.mockResolvedValue(updatedLedger);

    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.click(screen.getByText("Cash in Hand"));
    fireEvent.click(screen.getByRole("button", { name: /^Edit$/i }));

    fireEvent.change(screen.getByLabelText(/Ledger Name/i), {
      target: { value: "Main Cash Register" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    await waitFor(() => {
      expect(ledgerService.update).toHaveBeenCalledWith("ldg-1", {
        ledger_code: "LDG-001",
        ledger_name: "Main Cash Register",
        account_group: "ag-1",
        opening_balance: "10000.0000",
        balance_type: "Debit",
        notes: "Office petty cash",
        is_active: true,
      });
      expect(mockNotifySuccess).toHaveBeenCalledWith(
        'Ledger "Main Cash Register" updated.'
      );
    });
  });

  it("passes search and filter params when filtering ledgers", async () => {
    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.change(screen.getByLabelText("Search ledgers"), {
      target: { value: "HDFC" },
    });
    fireEvent.change(screen.getByLabelText("Filter by account group"), {
      target: { value: "ag-2" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Credit" }));

    await waitFor(() => {
      expect(ledgerService.list).toHaveBeenLastCalledWith({
        page: 1,
        page_size: 20,
        search: "HDFC",
        account_group: "ag-2",
        balance_type: "Credit",
        is_active: "",
      });
    });
  });

  it("soft-deactivates a ledger after confirmation", async () => {
    ledgerService.deactivate.mockResolvedValue({
      ...mockLedgers[0],
      is_active: false,
    });

    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.click(screen.getByText("Cash in Hand"));
    fireEvent.click(screen.getByRole("button", { name: /^Deactivate$/i }));

    expect(
      screen.getByText(/marked inactive for new transactions while preserving historical/i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Yes, Deactivate/i }));

    await waitFor(() => {
      expect(ledgerService.deactivate).toHaveBeenCalledWith("ldg-1");
      expect(mockNotifySuccess).toHaveBeenCalledWith('Ledger "Cash in Hand" deactivated.');
    });
  });

  it("displays API validation and load errors cleanly", async () => {
    ledgerService.create.mockRejectedValue({
      response: {
        data: {
          errors: {
            ledger_code: ["A ledger with this code already exists in this company."],
          },
        },
      },
    });

    render(<LedgersPage />);
    await waitFor(() => screen.getByText("Cash in Hand"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Ledger/i })[0]);
    fireEvent.change(screen.getByLabelText(/Ledger Code/i), {
      target: { value: "LDG-001" },
    });
    fireEvent.change(screen.getByLabelText(/Ledger Name/i), {
      target: { value: "Duplicate" },
    });
    fireEvent.change(screen.getByLabelText(/^Account Group/i), {
      target: { value: "ag-1" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    expect(
      await screen.findByText("A ledger with this code already exists in this company.")
    ).toBeInTheDocument();
    expect(mockNotifyError).toHaveBeenCalled();
  });
});
