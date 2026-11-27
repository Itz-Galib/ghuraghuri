import React from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/features/auth/AuthContext";
import { Compass, User as UserIcon, LogOut, Shield } from "lucide-react";

export const Navbar: React.FC = () => {
  const { user, isAuthenticated, isOwner, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  return (
    <header className="bg-white border-b border-slate-200 sticky top-0 z-40">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
        <div className="flex items-center gap-8">
          <Link to="/" className="flex items-center gap-2">
            <Compass className="w-7 h-7 text-teal-600" />
            <span className="font-extrabold text-xl tracking-tight text-slate-900">
              GhuraGhuri
            </span>
          </Link>
          <nav className="hidden md:flex items-center gap-6 text-sm font-medium text-slate-600">
            <Link to="/" className="hover:text-teal-600 transition-colors">
              Home
            </Link>
            <Link to="/tours" className="hover:text-teal-600 transition-colors">
              Explore Tours
            </Link>
            <Link to="/contact" className="hover:text-teal-600 transition-colors">
              Contact
            </Link>
          </nav>
        </div>

        <div className="flex items-center gap-4">
          {isOwner && (
            <Link
              to="/owner/overview"
              className="inline-flex items-center gap-1.5 text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200 px-3 py-1.5 rounded-lg hover:bg-amber-100 transition-colors"
            >
              <Shield className="w-3.5 h-3.5" />
              Owner Dashboard
            </Link>
          )}

          {isAuthenticated ? (
            <div className="flex items-center gap-3">
              <Link
                to="/account/bookings"
                className="text-sm font-medium text-slate-600 hover:text-teal-600 hidden sm:inline"
              >
                My Bookings
              </Link>
              <Link
                to="/account/profile"
                className="flex items-center gap-1 text-sm font-medium text-slate-700 bg-slate-100 hover:bg-slate-200 px-3 py-1.5 rounded-lg transition-colors"
              >
                <UserIcon className="w-4 h-4 text-slate-500" />
                <span className="max-w-[120px] truncate">{user?.full_name.split(" ")[0]}</span>
              </Link>
              <button
                onClick={handleLogout}
                title="Sign Out"
                className="text-slate-400 hover:text-slate-600 p-1.5 rounded-md hover:bg-slate-100 transition-colors"
              >
                <LogOut className="w-4 h-4" />
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-3">
              <Link
                to="/auth/login"
                className="text-sm font-medium text-slate-700 hover:text-teal-600 transition-colors"
              >
                Sign In
              </Link>
              <Link
                to="/auth/register"
                className="text-sm font-medium bg-teal-600 hover:bg-teal-700 text-white px-4 py-2 rounded-lg transition-colors shadow-sm"
              >
                Register
              </Link>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
