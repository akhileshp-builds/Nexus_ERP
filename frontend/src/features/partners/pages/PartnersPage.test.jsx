import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import PartnersPage from "./PartnersPage.jsx";

const mockNotifySuccess = vi.fn();
const mockNotifyError = vi.fn();
let mockCanManage = true;

vi.mock("../../../hooks/useCompany.js", () => ({
  default: () => ({
    activeCompany: { id: "comp-1", name: "Acme Trading" },
    hasPermission: (perm) =>
      perm === "partners:view" || (perm === "partners:manage" && mockCanManage),
  }),
}));

vi.mock("../../../hooks/useNotification.js", () => ({
  default: () => ({
    notifySuccess: mockNotifySuccess,
    notifyError: mockNotifyError,
  }),
}));

vi.mock("../services/partnerService.js", () => ({
  default: {
    list: vi.fn(),
    retrieve: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    activate: vi.fn(),
    deactivate: vi.fn(),
    nextCode: vi.fn(),
  },
}));

import partnerService from "../services/partnerService.js";

const mockPartners = [
  {
    id: "partner-1",
    partner_code: "CUST-001",
    name: "Alpha Retail",
    partner_type: "CUSTOMER",
    email: "alpha@example.com",
    phone: "9876543210",
    city: "Mumbai",
    opening_balance: "1500.0000",
    balance_type: "DEBIT",
    is_active: true,
  },
  {
    id: "partner-2",
    partner_code: "SUP-001",
    name: "Beta Supplies",
    partner_type: "SUPPLIER",
    email: "beta@example.com",
    phone: "9123456780",
    city: "Pune",
    opening_balance: "2500.0000",
    balance_type: "CREDIT",
    is_active: false,
  },
];

describe("PartnersPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockCanManage = true;
    partnerService.list.mockResolvedValue({
      count: mockPartners.length,
      results: mockPartners,
    });
    partnerService.nextCode.mockImplementation(async (type) => ({
      partner_type: type,
      partner_code: type === "SUPPLIER" ? "SPLR-001" : "CUST-001",
    }));
  });

  it("renders loading state and displays partner list", async () => {
    render(<PartnersPage />);

    expect(
      screen.getByRole("heading", { name: "Business Partners" })
    ).toBeInTheDocument();
    expect(screen.getByText(/Loading records/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Alpha Retail")).toBeInTheDocument();
      expect(screen.getByText("Beta Supplies")).toBeInTheDocument();
      expect(screen.getByText("9876543210")).toBeInTheDocument();
      expect(screen.queryByText("alpha@example.com")).not.toBeInTheDocument();
      expect(screen.getByRole("columnheader", { name: "Balance" })).toBeInTheDocument();
    });
  });

  it("renders empty state when no partners exist", async () => {
    partnerService.list.mockResolvedValueOnce({ count: 0, results: [] });

    render(<PartnersPage />);

    expect(
      await screen.findByText("No business partners found")
    ).toBeInTheDocument();
  });

  it("auto-generates disabled partner code and creates a partner", async () => {
    const created = {
      id: "partner-3",
      partner_code: "SPLR-001",
      name: "Gamma Traders",
      partner_type: "SUPPLIER",
      email: "gamma@example.com",
      phone: "",
      city: "Delhi",
      opening_balance: "0.0000",
      balance_type: "CREDIT",
      is_active: true,
    };
    partnerService.create.mockResolvedValue(created);

    render(<PartnersPage />);
    await waitFor(() => screen.getByText("Alpha Retail"));

    fireEvent.click(screen.getByRole("button", { name: /Add Partner/i }));

    const codeInput = screen.getByLabelText(/^Partner Code/i);
    expect(codeInput).toBeDisabled();
    await waitFor(() => expect(codeInput.value).toBe("CUST-001"));

    fireEvent.click(screen.getByRole("button", { name: /Create Partner/i }));
    expect(await screen.findByText("Partner name is required.")).toBeInTheDocument();
    expect(partnerService.create).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText(/^Partner Type/i), {
      target: { value: "SUPPLIER" },
    });
    await waitFor(() => expect(codeInput.value).toBe("SPLR-001"));

    fireEvent.change(screen.getByLabelText(/^Partner Name/i), {
      target: { value: "Gamma Traders" },
    });
    fireEvent.change(screen.getByLabelText(/^Email/i), {
      target: { value: "gamma@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^City/i), {
      target: { value: "Delhi" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Create Partner/i }));

    await waitFor(() => {
      expect(partnerService.create).toHaveBeenCalledWith(
        expect.objectContaining({
          partner_code: "SPLR-001",
          name: "Gamma Traders",
          partner_type: "SUPPLIER",
          balance_type: "CREDIT",
          email: "gamma@example.com",
          city: "Delhi",
        })
      );
      expect(mockNotifySuccess).toHaveBeenCalledWith(
        'Partner "Gamma Traders" created.'
      );
    });
  });

  it("edits a partner, filters list, and toggles active status", async () => {
    partnerService.update.mockResolvedValue({
      ...mockPartners[0],
      name: "Alpha Retail Pvt Ltd",
    });
    partnerService.deactivate.mockResolvedValue({
      ...mockPartners[0],
      is_active: false,
    });

    render(<PartnersPage />);
    await waitFor(() => screen.getByText("Alpha Retail"));

    fireEvent.click(screen.getAllByRole("button", { name: /^Edit$/i })[0]);
    fireEvent.change(screen.getByLabelText(/^Partner Name/i), {
      target: { value: "Alpha Retail Pvt Ltd" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save Changes/i }));

    await waitFor(() => {
      expect(partnerService.update).toHaveBeenCalledWith(
        "partner-1",
        expect.objectContaining({
          partner_code: "CUST-001",
          name: "Alpha Retail Pvt Ltd",
        })
      );
    });

    fireEvent.click(screen.getByRole("button", { name: /^Deactivate$/i }));
    fireEvent.click(screen.getByRole("button", { name: /Yes, Deactivate/i }));

    await waitFor(() => {
      expect(partnerService.deactivate).toHaveBeenCalledWith("partner-1");
      expect(mockNotifySuccess).toHaveBeenCalledWith(
        'Partner "Alpha Retail" deactivated.'
      );
    });

    fireEvent.change(screen.getByLabelText("Search partners"), {
      target: { value: "Beta" },
    });
    fireEvent.change(screen.getByLabelText("Filter by partner type"), {
      target: { value: "SUPPLIER" },
    });

    await waitFor(() => {
      expect(partnerService.list).toHaveBeenLastCalledWith({
        page: 1,
        page_size: 20,
        search: "Beta",
        partner_type: "SUPPLIER",
        is_active: "",
      });
    });
  });

  it("always disables balance type and updates it automatically with partner type", async () => {
    render(<PartnersPage />);
    await waitFor(() => screen.getByText("Alpha Retail"));

    fireEvent.click(screen.getByRole("button", { name: /Add Partner/i }));

    const typeSelect = screen.getByLabelText(/^Partner Type/i);
    const balanceTypeSelect = screen.getByLabelText(/^Balance Type/i);

    expect(typeSelect.value).toBe("CUSTOMER");
    expect(balanceTypeSelect.value).toBe("DEBIT");
    expect(balanceTypeSelect).toBeDisabled();
    expect(screen.queryByRole("option", { name: /Both/i })).not.toBeInTheDocument();

    fireEvent.change(typeSelect, { target: { value: "SUPPLIER" } });
    expect(balanceTypeSelect.value).toBe("CREDIT");
    expect(balanceTypeSelect).toBeDisabled();

    fireEvent.change(typeSelect, { target: { value: "CUSTOMER" } });
    expect(balanceTypeSelect.value).toBe("DEBIT");
    expect(balanceTypeSelect).toBeDisabled();
  });

  it("hides management buttons for read-only users and opens view-only details modal", async () => {
    mockCanManage = false;

    render(<PartnersPage />);
    await waitFor(() => screen.getByText("Alpha Retail"));

    expect(
      screen.queryByRole("button", { name: /Add Partner/i })
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /^Edit$/i })
    ).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "View Alpha Retail" }));
    expect(
      await screen.findByRole("heading", { name: "Business Partner Details" })
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/^Partner Name/i)).toBeDisabled();
    expect(screen.getByLabelText(/^Email/i)).toBeDisabled();
    expect(screen.getByLabelText(/^Phone/i)).toBeDisabled();
    expect(
      screen.queryByRole("button", { name: /Save Changes/i })
    ).not.toBeInTheDocument();
  });
});
