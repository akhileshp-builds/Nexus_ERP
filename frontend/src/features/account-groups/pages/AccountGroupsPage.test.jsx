import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AccountGroupsPage from "./AccountGroupsPage.jsx";

const mockNotifySuccess = vi.fn();
const mockNotifyError = vi.fn();

vi.mock("../../../hooks/useCompany.js", () => ({
  default: () => ({
    activeCompany: { id: "comp-1", name: "Acme Trading" },
    hasPermission: (perm) =>
      perm === "account_groups:view" || perm === "account_groups:manage",
  }),
}));

vi.mock("../../../hooks/useNotification.js", () => ({
  default: () => ({
    notifySuccess: mockNotifySuccess,
    notifyError: mockNotifyError,
  }),
}));

vi.mock("../../../services/accountGroupService.js", () => ({
  default: {
    list: vi.fn(),
    retrieve: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    remove: vi.fn(),
  },
}));

import accountGroupService from "../../../services/accountGroupService.js";

const mockGroups = [
  {
    id: "ag-1",
    group_code: "AST-01",
    group_name: "Current Assets",
    group_type: "Asset",
    description: "Cash and receivables",
    is_active: true,
  },
  {
    id: "ag-2",
    group_code: "LIA-01",
    group_name: "Current Liabilities",
    group_type: "Liability",
    description: "Supplier payables",
    is_active: true,
  },
];

describe("AccountGroupsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    accountGroupService.list.mockResolvedValue({
      count: mockGroups.length,
      results: mockGroups,
    });
  });

  it("renders the Account Groups page heading and lists groups", async () => {
    render(<AccountGroupsPage />);

    expect(screen.getByRole("heading", { name: "Account Groups" })).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Current Assets")).toBeInTheDocument();
      expect(screen.getByText("Current Liabilities")).toBeInTheDocument();
    });
  });

  it("renders all five group types in the form dropdown", async () => {
    render(<AccountGroupsPage />);

    await waitFor(() => screen.getByText("Current Assets"));
    fireEvent.click(screen.getAllByRole("button", { name: /New Group/i })[0]);

    const select = screen.getByLabelText(/^Group Type/i);
    const optionValues = Array.from(select.querySelectorAll("option")).map((o) => o.value);
    expect(optionValues).toEqual(["", "Asset", "Liability", "Income", "Expense", "Equity"]);
  });

  it("shows validation errors when submitting empty form", async () => {
    render(<AccountGroupsPage />);

    await waitFor(() => screen.getByText("Current Assets"));
    fireEvent.click(screen.getAllByRole("button", { name: /New Group/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    expect(await screen.findByText("Account group code is required.")).toBeInTheDocument();
    expect(screen.getByText("Account group name is required.")).toBeInTheDocument();
    expect(screen.getByText("Please select a valid group type.")).toBeInTheDocument();
    expect(accountGroupService.create).not.toHaveBeenCalled();
  });

  it("creates a new account group successfully", async () => {
    const createdGroup = {
      id: "ag-3",
      group_code: "INC-01",
      group_name: "Sales Revenue",
      group_type: "Income",
      description: "Primary sales",
      is_active: true,
    };
    accountGroupService.create.mockResolvedValue(createdGroup);
    accountGroupService.list
      .mockResolvedValueOnce({ count: mockGroups.length, results: mockGroups })
      .mockResolvedValueOnce({ count: 3, results: [...mockGroups, createdGroup] });

    render(<AccountGroupsPage />);
    await waitFor(() => screen.getByText("Current Assets"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Group/i })[0]);

    fireEvent.change(screen.getByLabelText(/Group Code/i), {
      target: { value: "INC-01" },
    });
    fireEvent.change(screen.getByLabelText(/Group Name/i), {
      target: { value: "Sales Revenue" },
    });
    fireEvent.change(screen.getByLabelText(/^Group Type/i), {
      target: { value: "Income" },
    });
    fireEvent.change(screen.getByLabelText(/Description/i), {
      target: { value: "Primary sales" },
    });

    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    await waitFor(() => {
      expect(accountGroupService.create).toHaveBeenCalledWith({
        group_code: "INC-01",
        group_name: "Sales Revenue",
        group_type: "Income",
        description: "Primary sales",
        is_active: true,
      });
      expect(mockNotifySuccess).toHaveBeenCalledWith('Account group "Sales Revenue" created.');
    });
  });

  it("edits an existing account group", async () => {
    const updatedGroup = {
      ...mockGroups[0],
      group_name: "Liquid Current Assets",
    };
    accountGroupService.update.mockResolvedValue(updatedGroup);

    render(<AccountGroupsPage />);
    await waitFor(() => screen.getByText("Current Assets"));

    fireEvent.click(screen.getByText("Current Assets"));
    fireEvent.click(screen.getByRole("button", { name: /^Edit$/i }));

    fireEvent.change(screen.getByLabelText(/Group Name/i), {
      target: { value: "Liquid Current Assets" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    await waitFor(() => {
      expect(accountGroupService.update).toHaveBeenCalledWith("ag-1", {
        group_code: "AST-01",
        group_name: "Liquid Current Assets",
        group_type: "Asset",
        description: "Cash and receivables",
        is_active: true,
      });
      expect(mockNotifySuccess).toHaveBeenCalledWith(
        'Account group "Liquid Current Assets" updated.'
      );
    });
  });

  it("deletes an account group after confirmation", async () => {
    accountGroupService.remove.mockResolvedValue({ id: "ag-1", deleted: true });

    render(<AccountGroupsPage />);
    await waitFor(() => screen.getByText("Current Assets"));

    fireEvent.click(screen.getByText("Current Assets"));
    fireEvent.click(screen.getByRole("button", { name: /^Delete$/i }));

    expect(
      screen.getByText(/Account groups referenced by existing ledgers cannot be deleted/i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Yes, Delete/i }));

    await waitFor(() => {
      expect(accountGroupService.remove).toHaveBeenCalledWith("ag-1");
      expect(mockNotifySuccess).toHaveBeenCalledWith('Account group "Current Assets" deleted.');
    });
  });

  it("displays API validation and server errors cleanly", async () => {
    accountGroupService.create.mockRejectedValue({
      response: {
        data: {
          errors: {
            group_code: ["An account group with this code already exists in this company."],
          },
        },
      },
    });

    render(<AccountGroupsPage />);
    await waitFor(() => screen.getByText("Current Assets"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Group/i })[0]);
    fireEvent.change(screen.getByLabelText(/Group Code/i), { target: { value: "AST-01" } });
    fireEvent.change(screen.getByLabelText(/Group Name/i), { target: { value: "Duplicate" } });
    fireEvent.change(screen.getByLabelText(/^Group Type/i), { target: { value: "Asset" } });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    expect(
      await screen.findByText("An account group with this code already exists in this company.")
    ).toBeInTheDocument();
    expect(mockNotifyError).toHaveBeenCalled();
  });

  it("displays error state when loading groups fails", async () => {
    accountGroupService.list.mockRejectedValueOnce(new Error("Network down"));

    render(<AccountGroupsPage />);

    expect(await screen.findByText("Network down")).toBeInTheDocument();
    expect(mockNotifyError).toHaveBeenCalledWith("Network down");
  });
});
