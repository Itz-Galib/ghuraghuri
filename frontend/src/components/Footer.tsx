import React from "react";
import { Link } from "react-router-dom";
import { Compass, Phone, Mail, MapPin } from "lucide-react";

export const Footer: React.FC = () => {
  return (
    <footer className="bg-slate-900 text-slate-400 pt-12 pb-8 border-t border-slate-800">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 md:grid-cols-3 gap-8 mb-8">
        <div>
          <div className="flex items-center gap-2 text-white font-bold text-lg mb-3">
            <Compass className="w-5 h-5 text-teal-400" />
            <span>GhuraGhuri Travel Desk</span>
          </div>
          <p className="text-sm text-slate-400 leading-relaxed max-w-sm">
            Curated travel management and guided group departures across Bangladesh.
            Reliable reservations, transparent quotation, and verified payment tracking.
          </p>
        </div>

        <div>
          <h3 className="text-white font-semibold text-sm uppercase tracking-wider mb-3">
            Quick Links
          </h3>
          <ul className="space-y-2 text-sm">
            <li>
              <Link to="/tours" className="hover:text-teal-400 transition-colors">
                Explore Tour Packages
              </Link>
            </li>
            <li>
              <Link to="/contact" className="hover:text-teal-400 transition-colors">
                Enquire & Contact
              </Link>
            </li>
            <li>
              <Link to="/auth/login" className="hover:text-teal-400 transition-colors">
                Customer Sign In
              </Link>
            </li>
          </ul>
        </div>

        <div>
          <h3 className="text-white font-semibold text-sm uppercase tracking-wider mb-3">
            Support Desk
          </h3>
          <div className="space-y-2 text-sm text-slate-400">
            <div className="flex items-center gap-2">
              <Phone className="w-4 h-4 text-teal-400 shrink-0" />
              <span>+880 1700-000000</span>
            </div>
            <div className="flex items-center gap-2">
              <Mail className="w-4 h-4 text-teal-400 shrink-0" />
              <span>support@ghuraghuri.com</span>
            </div>
            <div className="flex items-center gap-2">
              <MapPin className="w-4 h-4 text-teal-400 shrink-0" />
              <span>Dhaka, Bangladesh (Currency: BDT)</span>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pt-6 border-t border-slate-800 flex flex-col sm:flex-row items-center justify-between text-xs text-slate-500">
        <p>&copy; {new Date().getFullYear()} GhuraGhuri Travel Desk. All rights reserved.</p>
        <p className="mt-2 sm:mt-0">All tours denominated in Bangladeshi Taka (BDT).</p>
      </div>
    </footer>
  );
};
