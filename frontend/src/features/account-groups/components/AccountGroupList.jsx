import { FolderTree, Plus, Search } from "lucide-react";
import EmptyState from "../../../components/common/EmptyState.jsx";
import LoadingSpinner from "../../../components/common/LoadingSpinner.jsx";
import StatusBadge from "../../../components/common/StatusBadge.jsx";

export const GROUP_TYPES = ["Asset", "Liability", "Income", "Expense", "Equity"];

export const GROUP_TYPE_BADGE_CLASSES = {
  Asset: "bg-emerald-50 text-emerald-700 ring-emerald-600/20",
  Liability: "bg-amber-50 text-amber-700 ring-amber-600/20",
  Income: "bg-sky-50 text-sky-700 ring-sky-600/20",
  Expense: "bg-rose-50 text-rose-700 ring-rose-600/20",
  Equity: "bg-violet-50 text-violet-700 ring-violet-600/20",
};

export default function AccountGroupList({
  groups,
  totalCount,
  selectedGroup,
  onSelectGroup,
  searchQuery,
  onSearchChange,
  typeFilter,
  onTypeFilterChange,
  statusFilter,
  onStatusFilterChange,
  loading,
  error,
  onRetry,
  canManage,
  onAddNew,
}) {
  return (
    <div className="flex w-full flex-col border-b border-slate-200 bg-white lg:w-96 lg:shrink-0 lg:border-b-0 lg:border-r">
      {/* Search & Filters */}
      <div className="space-y-3 border-b border-slate-200 p-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            aria-label="Search account groups"
            placeholder="Search by group name or code..."
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            className="w-full rounded-lg border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        {/* Group Type Pills */}
        <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by group type">
          <button
            type="button"
            onClick={() => onTypeFilterChange("")}
            className={`rounded-full px-2.5 py-1 text-xs font-medium transition-colors ${
              typeFilter === ""
                ? "bg-indigo-600 text-white"
                : "bg-slate-100 text-slate-600 hover:bg-slate-200"
            }`}
          >
            All
          </button>
          {GROUP_TYPES.map((type) => (
            <button
              key={type}
              type="button"
              onClick={() => onTypeFilterChange(type)}
              className={`rounded-full px-2.5 py-1 text-xs font-medium transition-colors ${
                typeFilter === type
                  ? "bg-indigo-600 text-white"
                  : "bg-slate-100 text-slate-600 hover:bg-slate-200"
              }`}
            >
              {type}
            </button>
          ))}
        </div>

        {/* Status Filter & Count */}
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Groups ({totalCount})
          </span>
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => onStatusFilterChange(e.target.value)}
            className="rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 focus:border-indigo-500 focus:outline-none"
          >
            <option value="">All Statuses</option>
            <option value="true">Active Only</option>
            <option value="false">Inactive Only</option>
          </select>
        </div>
      </div>

      {/* Group List Items */}
      <div className="flex-1 overflow-y-auto p-2">
        {loading && groups.length === 0 ? (
          <LoadingSpinner label="Loading account groups..." />
        ) : error && groups.length === 0 ? (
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
        ) : groups.length === 0 ? (
          <div className="p-3">
            <EmptyState
              title="No account groups found"
              description={
                searchQuery || typeFilter || statusFilter
                  ? "Try adjusting your search or filters."
                  : "Create your first account group to categorize ledgers."
              }
              action={
                canManage && !searchQuery && !typeFilter && !statusFilter ? (
                  <button
                    type="button"
                    onClick={onAddNew}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-700"
                  >
                    <Plus className="h-3.5 w-3.5" />
                    New Group
                  </button>
                ) : null
              }
            />
          </div>
        ) : (
          <ul className="space-y-1">
            {groups.map((group) => {
              const isSelected = selectedGroup?.id === group.id;
              const badgeClass =
                GROUP_TYPE_BADGE_CLASSES[group.group_type] ||
                "bg-slate-100 text-slate-700 ring-slate-500/20";
              return (
                <li key={group.id}>
                  <button
                    type="button"
                    onClick={() => onSelectGroup(group)}
                    className={`flex w-full items-start justify-between gap-3 rounded-lg border-l-4 px-3 py-2.5 text-left transition-colors ${
                      isSelected
                        ? "border-indigo-600 bg-indigo-50/80 text-indigo-950"
                        : "border-transparent hover:bg-slate-50 text-slate-800"
                    }`}
                  >
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-2">
                        <FolderTree
                          className={`h-4 w-4 shrink-0 ${
                            isSelected ? "text-indigo-600" : "text-slate-400"
                          }`}
                        />
                        <span className="truncate text-sm font-semibold">
                          {group.group_name}
                        </span>
                      </div>
                      <p className="mt-0.5 pl-6 text-xs text-slate-500">
                        {group.group_code}
                      </p>
                    </div>
                    <div className="flex shrink-0 flex-col items-end gap-1">
                      <span
                        className={`inline-flex items-center rounded-md px-2 py-0.5 text-[11px] font-medium ring-1 ring-inset ${badgeClass}`}
                      >
                        {group.group_type}
                      </span>
                      {!group.is_active ? <StatusBadge active={false} /> : null}
                    </div>
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </div>
  );
}
