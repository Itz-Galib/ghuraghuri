import React from "react";
import { Link, NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "@/features/auth/AuthContext";
import {
  Compass,
  LayoutDashboard,
  Inbox,
  Users,
  Package,
  CalendarDays,
  TicketCheck,
  CreditCard,
  BarChart3,
  Settings,
  LogOut,
  ExternalLink,
} from "lucide-react";

export const OwnerLayout: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/auth/login");
  };

  // Exactly the 9 items specified in AGENTS.md Section 8
  const navItems = [
    { label: "Overview", to: "/owner/overview", icon: LayoutDashboard },
    { label: "Enquiries", to: "/owner/enquiries", icon: Inbox },
    { label: "Customers", to: "/owner/customers", icon: Users },
    { label: "Tour Packages", to: "/owner/packages", icon: Package },
    { label: "Departures & Seats", to: "/owner/departures", icon: CalendarDays },
    { label: "Bookings", to: "/owner/bookings", icon: TicketCheck },
    { label: "Payments", to: "/owner/payments", icon: CreditCard },
    { label: "Reports", to: "/owner/reports", icon: BarChart3 },
    { label: "Agency Settings", to: "/owner/settings", icon: Settings },
  ];

  return (
    <div className="min-h-screen bg-slate-50 flex">
      {/* Sidebar */}
      <aside className="w-64 bg-slate-900 text-slate-300 flex flex-col shrink-0">
        <div className="h-16 flex items-center px-6 border-b border-slate-800 gap-2">
          <Compass className="w-6 h-6 text-teal-400" />
          <span className="font-extrabold text-white text-lg tracking-tight">GhuraGhuri</span>
          <span className="text-[10px] bg-teal-500/20 text-teal-300 font-semibold px-1.5 py-0.5 rounded">
            OWNER
          </span>
        </div>

        <nav className="flex-1 py-4 px-3 space-y-1 overflow-y-auto">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                    isActive
                      ? "bg-teal-600 text-white font-semibold shadow-sm"
                      : "text-slate-400 hover:text-white hover:bg-slate-800"
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t border-slate-800 space-y-3">
          <Link
            to="/"
            target="_blank"
            rel="noreferrer"
            className="flex items-center justify-between text-xs text-slate-400 hover:text-white px-2 py-1 rounded transition-colors"
          >
            <span>View Public Website</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </Link>
          <div className="flex items-center justify-between pt-2 border-t border-slate-800/60">
            <div className="truncate mr-2">
              <p className="text-xs font-semibold text-white truncate">{user?.full_name}</p>
              <p className="text-[11px] text-slate-500 truncate">{user?.email}</p>
            </div>
            <button
              onClick={handleLogout}
              title="Logout"
              className="p-1.5 text-slate-400 hover:text-red-400 hover:bg-slate-800 rounded transition-colors"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        <header className="h-16 bg-white border-b border-slate-200 px-8 flex items-center justify-between shrink-0">
          <h1 className="text-lg font-semibold text-slate-800">Agency Desk</h1>
          <div className="flex items-center gap-3">
            <span className="text-xs bg-slate-100 text-slate-600 px-2.5 py-1 rounded-full font-medium">
              Currency: BDT (৳)
            </span>
          </div>
        </header>

        <main className="flex-1 p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
