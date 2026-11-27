import React, { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { apiClient } from "@/api/client";
import { DataState, PageHeader } from "@/components/ui";
import type { Customer } from "@/types/domain";

const PAGE_SIZE = 20;

export const CustomersPage: React.FC = () => {
  const [search, setSearch] = useState("");
  const [offset, setOffset] = useState(0);

  const query = useQuery<Customer[]>({
    queryKey: ["owner", "customers", search, offset],
    queryFn: () => {
      const params = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset) });
      if (search) params.set("search", search);
      return apiClient<Customer[]>(`/api/v1/owner/customers?${params.toString()}`);
    },
  });

  return (
    <div className="space-y-6">
      <PageHeader title="Customers" subtitle="Directory of travellers attached to enquiries and bookings." />
      <div className="bg-white rounded-2xl border border-slate-200 p-4">
        <div className="relative max-w-md">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input
            aria-label="Search customers"
            value={search}
            onChange={(event) => {
              setSearch(event.target.value);
              setOffset(0);
            }}
            placeholder="Search name, phone or email"
            className="w-full pl-9 pr-3 py-2 border rounded-lg text-sm"
          />
        </div>
      </div>
      <DataState
        isLoading={query.isLoading}
        isError={query.isError}
        error={query.error}
        data={query.data}
        isEmpty={query.data?.length === 0}
        emptyTitle="No customers found"
        emptyMessage="Customers are created automatically when an enquiry arrives."
        onRetry={() => void query.refetch()}
      >
        {(customers) => (
          <div className="bg-white rounded-2xl border border-slate-200 overflow-hidden">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs text-slate-500">
                <tr>
                  <th className="p-3">Name</th>
                  <th className="p-3">Phone</th>
                  <th className="p-3">Email</th>
                </tr>
              </thead>
              <tbody>
                {customers.map((customer) => (
                  <tr key={customer.id} className="border-t border-slate-100 hover:bg-slate-50">
                    <td className="p-3">
                      <Link
                        to={`/owner/customers/${customer.id}`}
                        className="font-semibold text-teal-700 hover:underline"
                      >
                        {customer.full_name}
                      </Link>
                    </td>
                    <td className="p-3 text-xs text-slate-600">{customer.phone_normalized ?? "—"}</td>
                    <td className="p-3 text-xs text-slate-600">{customer.email ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div className="flex items-center justify-between p-3 border-t border-slate-100 text-xs">
              <button
                type="button"
                disabled={offset === 0}
                onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
                className="px-3 py-1.5 border rounded-lg disabled:opacity-40"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={customers.length < PAGE_SIZE}
                onClick={() => setOffset(offset + PAGE_SIZE)}
                className="px-3 py-1.5 border rounded-lg disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        )}
      </DataState>
    </div>
  );
};
