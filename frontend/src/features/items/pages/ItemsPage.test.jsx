import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ItemsPage from "./ItemsPage.jsx";

const mockNotifySuccess = vi.fn();
const mockNotifyError = vi.fn();

vi.mock("../../../hooks/useCompany.js", () => ({
  default: () => ({
    activeCompany: { id: "comp-1", name: "Acme Trading" },
    hasPermission: (perm) => perm === "items:view" || perm === "items:manage",
  }),
}));

vi.mock("../../../hooks/useNotification.js", () => ({
  default: () => ({
    notifySuccess: mockNotifySuccess,
    notifyError: mockNotifyError,
  }),
}));

vi.mock("../../../services/itemService.js", () => ({
  default: {
    list: vi.fn(),
    retrieve: vi.fn(),
    create: vi.fn(),
    update: vi.fn(),
    deactivate: vi.fn(),
    uploadImage: vi.fn(),
  },
}));

vi.mock("../../../services/unitService.js", () => ({
  default: {
    list: vi.fn(),
    create: vi.fn(),
  },
}));

import itemService from "../../../services/itemService.js";
import unitService from "../../../services/unitService.js";

const mockUnits = [
  { id: "unit-1", unit_name: "Pieces", symbol: "pcs" },
  { id: "unit-2", unit_name: "Kilogram", symbol: "kg" },
];

const mockItems = [
  {
    id: "item-1",
    item_code: "ITM-001",
    item_name: "Wireless Mouse",
    unit: "unit-1",
    unit_detail: mockUnits[0],
    base_price: "450.0000",
    image_url: "",
    is_active: true,
  },
  {
    id: "item-2",
    item_code: "ITM-002",
    item_name: "Coffee Beans",
    unit: "unit-2",
    unit_detail: mockUnits[1],
    base_price: "800.0000",
    image_url: "",
    is_active: true,
  },
];

describe("ItemsPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    unitService.list.mockResolvedValue({ count: mockUnits.length, results: mockUnits });
    itemService.list.mockResolvedValue({ count: mockItems.length, results: mockItems });
  });

  it("renders loading state and displays item list", async () => {
    render(<ItemsPage />);

    expect(screen.getByRole("heading", { name: "Item Master" })).toBeInTheDocument();
    expect(screen.getByText(/Loading items/i)).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText("Wireless Mouse")).toBeInTheDocument();
      expect(screen.getByText("Coffee Beans")).toBeInTheDocument();
    });
  });

  it("renders empty state when no items exist", async () => {
    itemService.list.mockResolvedValueOnce({ count: 0, results: [] });

    render(<ItemsPage />);

    expect(await screen.findByText("No items found")).toBeInTheDocument();
  });

  it("validates required fields and rejects negative price", async () => {
    render(<ItemsPage />);
    await waitFor(() => screen.getByText("Wireless Mouse"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Item/i })[0]);
    fireEvent.change(screen.getByLabelText(/^Price/i), { target: { value: "-10" } });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    expect(await screen.findByText("Item code is required.")).toBeInTheDocument();
    expect(screen.getByText("Item name is required.")).toBeInTheDocument();
    expect(screen.getByText("Base unit is required.")).toBeInTheDocument();
    expect(
      screen.getByText("Price must be zero or a positive amount.")
    ).toBeInTheDocument();
    expect(itemService.create).not.toHaveBeenCalled();
  });

  it("creates a new unit inline via UnitModal and selects it", async () => {
    const newUnit = { id: "unit-3", unit_name: "Box", symbol: "box" };
    unitService.create.mockResolvedValue(newUnit);
    unitService.list
      .mockResolvedValueOnce({ count: mockUnits.length, results: mockUnits })
      .mockResolvedValueOnce({ count: 3, results: [...mockUnits, newUnit] });

    render(<ItemsPage />);
    await waitFor(() => screen.getByText("Wireless Mouse"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Item/i })[0]);
    fireEvent.click(screen.getByRole("button", { name: /New Unit/i }));

    fireEvent.change(screen.getByLabelText(/^Unit Name/i), { target: { value: "Box" } });
    fireEvent.change(screen.getByLabelText(/^Symbol/i), { target: { value: "box" } });
    fireEvent.click(screen.getByRole("button", { name: /Create Unit/i }));

    await waitFor(() => {
      expect(unitService.create).toHaveBeenCalledWith({
        unit_name: "Box",
        symbol: "box",
      });
      expect(screen.getByLabelText(/^Base Unit/i).value).toBe("unit-3");
    });
  });

  it("creates an item and uploads image to Supabase endpoint", async () => {
    global.URL.createObjectURL = vi.fn(() => "blob:preview-url");
    global.URL.revokeObjectURL = vi.fn();

    const createdItem = {
      id: "item-3",
      item_code: "ITM-003",
      item_name: "Laptop",
      unit: "unit-1",
      unit_detail: mockUnits[0],
      base_price: "55000.00",
      image_url: "",
      is_active: true,
    };
    const uploadedItem = {
      ...createdItem,
      image_url: "https://example.supabase.co/storage/v1/object/public/nexus-erp/items/laptop.png",
    };

    itemService.create.mockResolvedValue(createdItem);
    itemService.uploadImage.mockResolvedValue(uploadedItem);

    render(<ItemsPage />);
    await waitFor(() => screen.getByText("Wireless Mouse"));

    fireEvent.click(screen.getAllByRole("button", { name: /New Item/i })[0]);
    fireEvent.change(screen.getByLabelText(/^Item Code/i), { target: { value: "ITM-003" } });
    fireEvent.change(screen.getByLabelText(/^Item Name/i), { target: { value: "Laptop" } });
    fireEvent.change(screen.getByLabelText(/^Base Unit/i), { target: { value: "unit-1" } });
    fireEvent.change(screen.getByLabelText(/^Price/i), { target: { value: "55000.00" } });

    const pngFile = new File(["png"], "laptop.png", { type: "image/png" });
    fireEvent.change(screen.getByLabelText("Item image upload"), {
      target: { files: [pngFile] },
    });

    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    await waitFor(() => {
      expect(itemService.create).toHaveBeenCalledWith({
        item_code: "ITM-003",
        item_name: "Laptop",
        unit: "unit-1",
        base_price: "55000.00",
        image_url: "",
        is_active: true,
      });
      expect(itemService.uploadImage).toHaveBeenCalledWith("item-3", pngFile);
      expect(mockNotifySuccess).toHaveBeenCalledWith('Item "Laptop" created.');
    });
  });

  it("edits an existing item and passes search/filter params", async () => {
    itemService.update.mockResolvedValue({
      ...mockItems[0],
      item_name: "Pro Wireless Mouse",
    });

    render(<ItemsPage />);
    await waitFor(() => screen.getByText("Wireless Mouse"));

    fireEvent.click(screen.getByText("Wireless Mouse"));
    fireEvent.click(screen.getByRole("button", { name: /^Edit$/i }));
    fireEvent.change(screen.getByLabelText(/^Item Name/i), {
      target: { value: "Pro Wireless Mouse" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    await waitFor(() => {
      expect(itemService.update).toHaveBeenCalledWith("item-1", {
        item_code: "ITM-001",
        item_name: "Pro Wireless Mouse",
        unit: "unit-1",
        base_price: "450.0000",
        image_url: "",
        is_active: true,
      });
    });

    fireEvent.change(screen.getByLabelText("Search items"), {
      target: { value: "Coffee" },
    });
    fireEvent.change(screen.getByLabelText("Filter by unit"), {
      target: { value: "unit-2" },
    });

    await waitFor(() => {
      expect(itemService.list).toHaveBeenLastCalledWith({
        page: 1,
        page_size: 20,
        search: "Coffee",
        unit: "unit-2",
        is_active: "",
      });
    });
  });

  it("soft-deactivates an item after confirmation and displays API errors", async () => {
    itemService.deactivate.mockResolvedValue({ ...mockItems[0], is_active: false });
    itemService.create.mockRejectedValue({
      response: {
        data: {
          errors: {
            item_code: ["An item with this code already exists in this company."],
          },
        },
      },
    });

    render(<ItemsPage />);
    await waitFor(() => screen.getByText("Wireless Mouse"));

    fireEvent.click(screen.getByText("Wireless Mouse"));
    fireEvent.click(screen.getByRole("button", { name: /^Deactivate$/i }));
    fireEvent.click(screen.getByRole("button", { name: /Yes, Deactivate/i }));

    await waitFor(() => {
      expect(itemService.deactivate).toHaveBeenCalledWith("item-1");
      expect(mockNotifySuccess).toHaveBeenCalledWith('Item "Wireless Mouse" deactivated.');
    });

    fireEvent.click(screen.getAllByRole("button", { name: /New Item/i })[0]);
    fireEvent.change(screen.getByLabelText(/^Item Code/i), { target: { value: "ITM-001" } });
    fireEvent.change(screen.getByLabelText(/^Item Name/i), { target: { value: "Dup" } });
    fireEvent.change(screen.getByLabelText(/^Base Unit/i), { target: { value: "unit-1" } });
    fireEvent.click(screen.getByRole("button", { name: /Save/i }));

    expect(
      await screen.findByText("An item with this code already exists in this company.")
    ).toBeInTheDocument();
  });
});
