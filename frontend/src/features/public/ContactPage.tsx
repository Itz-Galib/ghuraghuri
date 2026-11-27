import React from "react";
import { Mail, Phone, MapPin } from "lucide-react";

export const ContactPage: React.FC = () => {
  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-8">
        <h1 className="text-2xl font-bold text-slate-900 mb-2">Contact & Travel Enquiry</h1>
        <p className="text-sm text-slate-600 mb-8">
          Get in touch with the GhuraGhuri Travel Desk for trip details, customized dates, or package queries.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8 pb-8 border-b border-slate-100">
          <div className="flex items-start gap-3">
            <Phone className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase">Call or SMS</p>
              <p className="text-sm font-medium text-slate-900">+880 1700-000000</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <Mail className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase">Email Desk</p>
              <p className="text-sm font-medium text-slate-900">info@ghuraghuri.com</p>
            </div>
          </div>

          <div className="flex items-start gap-3">
            <MapPin className="w-5 h-5 text-teal-600 shrink-0 mt-0.5" />
            <div>
              <p className="text-xs font-semibold text-slate-500 uppercase">Head Office</p>
              <p className="text-sm font-medium text-slate-900">Dhaka, Bangladesh</p>
            </div>
          </div>
        </div>

        <div className="bg-slate-50 p-6 rounded-xl text-center">
          <p className="text-sm text-slate-600 font-medium">
            Interactive public enquiry submission will connect directly in Phase 3.
          </p>
        </div>
      </div>
    </div>
  );
};
