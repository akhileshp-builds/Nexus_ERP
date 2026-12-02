import { BookOpen, Plus, Search } from "lucide-react";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";
import { GROUP_TYPE_BADGE_CLASSES } from "../../account-groups/components/AccountGroupList.jsx";

export const BALANCE_TYPES = ["Debit", "Credit"];

export default function LedgerList({
  ledgers,
  totalCount,
  page,
  pageSize,
  onPageChange,
  accountGroups,
  selectedLedger,
  onSelectLedger,
  searchQuery,
  onSearchChange,
  groupFilter,
  onGroupFilterChange,
  balanceTypeFilter,
  onBalanceTypeFilterChange,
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
            aria-label="Search ledgers"
            placeholder="Search ledger by name or code..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by balance type">
          <button
            type="button"
            onClick={() => onBalanceTypeFilterChange("")}
            className={`rounded-full px-2.5 py-1 text-xs font-medium transition-colors ${
              balanceTypeFilter === ""
                ? "bg-indigo-600 text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            All
          </button>
          {BALANCE_TYPES.map((type) => (
            <button
              key={type}
              type="button"
              onClick={() => onBalanceTypeFilterChange(type)}
              className={`rounded-full px-2.5 py-1 text-xs font-medium transition-colors ${
                balanceTypeFilter === type
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {type}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-2">
          <select
            aria-label="Filter by account group"
            value={groupFilter}
            onChange={(e) => onGroupFilterChange(e.target.value)}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700 focus:border-indigo-500 focus:outline-none"
          >
            <option value="">All Groups</option>
            {accountGroups.map((group) => (
              <option key={group.id} value={group.id}>
                {group.group_name}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by ledger status"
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
          Ledgers ({totalCount})
        </div>
      </div>

      {/* Ledger Items */}
      <div className="flex-1 overflow-y-auto p-2">
        {loading && ledgers.length === 0 ? (
          <LoadingSpinner label="Loading ledgers..." />
        ) : error && ledgers.length === 0 ? (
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
        ) : ledgers.length === 0 ? (
          <div className="p-3">
            <EmptyState
              title="No ledgers found"
              description={
                searchQuery || groupFilter || balanceTypeFilter || statusFilter
                  ? "Try adjusting your search or filters."
                  : "Create your first ledger and link it to an account group."
              }
              action={
                canManage &&
                !searchQuery &&
                !groupFilter &&
                !balanceTypeFilter &&
                !statusFilter ? (
                  <button
                    type="button"
                    onClick={onAddNew}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    New Ledger
                  </button>
                ) : null
              }
            />
          </div>
        ) : (
          <ul className="space-y-1">
            {ledgers.map((ledger) => {
              const isSelected = selectedLedger?.id === ledger.id;
              const groupDetail = ledger.account_group_detail;
              const badgeClass =
                GROUP_TYPE_BADGE_CLASSES[groupDetail?.group_type] ||
                "bg-slate-100 text-slate-700 ring-slate-500/20";
              const formattedBalance = Number(ledger.opening_balance || 0).toLocaleString(
                undefined,
                { minimumFractionDigits: 2, maximumFractionDigits: 2 }
              );

              return (
                <li key={ledger.id}>
                  <button
                    type="button"
                    onClick={() => onSelectLedger(ledger)}
                    className={`flex w-full items-start justify-between gap-3 rounded-lg border-l-4 px-3 py-2.5 text-left transition-colors ${
                      isSelected
                        ? "border-indigo-600 bg-indigo-50/80 text-indigo-950"
                        : "border-transparent text-slate-800 hover:bg-slate-50"
                    }`}
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <BookOpen
                          className={`h-4 w-4 shrink-0 ${
                            isSelected ? "text-indigo-600" : "text-slate-400"
                          }`}
                        />
                        <span className="truncate text-sm font-semibold">
                          {ledger.ledger_name}
                        </span>
                      </div>
                      <p className="mt-0.5 pl-6 text-xs text-slate-500">
                        {ledger.ledger_code}
                        {groupDetail ? ` · ${groupDetail.group_name}` : ""}
                      </p>
                      <p className="mt-0.5 pl-6 text-[11px] text-slate-500">
                        Opening: {formattedBalance} ({ledger.balance_type})
                      </p>
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      {groupDetail ? (
                        <span
                          className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset ${badgeClass}`}
                        >
                          {groupDetail.group_type}
                        </span>
                      ) : null}
                      {!ledger.is_active ? <StatusBadge active={false} /> : null}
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
