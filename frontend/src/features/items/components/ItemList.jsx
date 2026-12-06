import { Package, Plus, Search } from "lucide-react";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";

export default function ItemList({
  items,
  totalCount,
  page,
  pageSize,
  onPageChange,
  units,
  selectedItem,
  onSelectItem,
  searchQuery,
  onSearchChange,
  unitFilter,
  onUnitFilterChange,
  statusFilter,
  onStatusFilterChange,
  loading,
  error,
  onRetry,
  canManage,
  onAddNew,
}) {
  const totalPages = Math.max(1, Math.ceil(totalCount / pageSize));

  return (
    <div className="flex w-full flex-col border-b border-slate-200 bg-white lg:w-96 lg:shrink-0 lg:border-b-0 lg:border-r">
      {/* Search & Filters */}
      <div className="space-y-3 border-b border-slate-200 p-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            aria-label="Search items"
            placeholder="Search items by name or code..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <div className="grid grid-cols-2 gap-2">
          <select
            aria-label="Filter by unit"
            value={unitFilter}
            onChange={(e) => onUnitFilterChange(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700 focus:border-indigo-500 focus:outline-none"
          >
            <option value="">All Units</option>
            {units.map((u) => (
              <option key={u.id} value={u.id}>
                {u.unit_name} ({u.symbol})
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by item status"
            value={statusFilter}
            onChange={(e) => onStatusFilterChange(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700 focus:border-indigo-500 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="true">Active Only</option>
            <option value="false">Inactive Only</option>
          </select>
        </div>

        <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          Items ({totalCount})
        </div>
      </div>

      {/* Item List */}
      <div className="flex-1 overflow-y-auto p-2">
        {loading && items.length === 0 ? (
          <LoadingSpinner label="Loading items..." />
        ) : error && items.length === 0 ? (
          <div className="p-4 text-center">
            <p className="text-sm text-rose-600">{error}</p>
            <button
              type="button"
              onClick={onRetry}
              className="mt-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              Try Again
            </button>
          </div>
        ) : items.length === 0 ? (
          <div className="p-3">
            <EmptyState
              title="No items found"
              description={
                searchQuery || unitFilter || statusFilter
                  ? "Try adjusting your search or filters."
                  : "Create your first inventory item."
              }
              action={
                canManage && !searchQuery && !unitFilter && !statusFilter ? (
                  <button
                    type="button"
                    onClick={onAddNew}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    New Item
                  </button>
                ) : null
              }
            />
          </div>
        ) : (
          <ul className="space-y-1">
            {items.map((item) => {
              const isSelected = selectedItem?.id === item.id;
              const formattedPrice = Number(item.base_price || 0).toLocaleString(
                undefined,
                { minimumFractionDigits: 2, maximumFractionDigits: 2 }
              );

              return (
                <li key={item.id}>
                  <button
                    type="button"
                    onClick={() => onSelectItem(item)}
                    className={`flex w-full items-center justify-between gap-3 rounded-lg border-l-4 px-3 py-2.5 text-left transition-colors ${
                      isSelected
                        ? "border-indigo-600 bg-indigo-50/80 text-indigo-950"
                        : "border-transparent text-slate-800 hover:bg-slate-50"
                    }`}
                  >
                    <div className="flex min-w-0 flex-1 items-center gap-2.5">
                      {item.image_url ? (
                        <img
                          src={item.image_url}
                          alt={item.item_name}
                          className="h-8 w-8 shrink-0 rounded-md border border-slate-200 object-cover"
                        />
                      ) : (
                        <Package
                          className={`h-4 w-4 shrink-0 ${
                            isSelected ? "text-indigo-600" : "text-slate-400"
                          }`}
                        />
                      )}
                      <div className="min-w-0">
                        <p className="truncate text-sm font-semibold">{item.item_name}</p>
                        <p className="truncate text-xs text-slate-500">
                          {item.item_code}
                          {item.unit_detail ? ` · ${item.unit_detail.symbol}` : ""}
                        </p>
                      </div>
                    </div>

                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <span className="text-xs font-semibold text-slate-900">
                        {formattedPrice}
                      </span>
                      {!item.is_active ? <StatusBadge active={false} /> : null}
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {/* Pagination */}
      {totalCount > pageSize ? (
        <div className="flex items-center justify-between border-t border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-600">
          <span>
            Page {page} of {totalPages}
          </span>
          <div className="flex gap-1.5">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => onPageChange(page - 1)}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Prev
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => onPageChange(page + 1)}
              className="rounded border border-slate-300 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-50"
            >
              Next
            </button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
