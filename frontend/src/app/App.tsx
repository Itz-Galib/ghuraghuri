import React from "react";
import { BrowserRouter, Routes, Route, Outlet } from "react-router-dom";
import { AuthProvider } from "@/features/auth/AuthContext";
import { Navbar } from "@/components/Navbar";
import { Footer } from "@/components/Footer";
import { OwnerLayout } from "@/components/OwnerLayout";
import { RequireAuth, RequireOwner } from "@/components/RouteGuards";

// Public pages
import { HomePage } from "@/features/public/HomePage";
import { ExploreToursPage } from "@/features/public/ExploreToursPage";
import { PackageDetailPage } from "@/features/public/PackageDetailPage";
import { ContactPage } from "@/features/public/ContactPage";

// Auth pages
import { SignInPage } from "@/features/auth/SignInPage";
import { RegisterPage } from "@/features/auth/RegisterPage";

// Customer pages
import { ProfilePage } from "@/features/customer/ProfilePage";
import { CustomerBookingsPage } from "@/features/customer/BookingsPage";

// Owner pages
import { OverviewPage } from "@/features/owner/OverviewPage";
import { EnquiriesPage } from "@/features/owner/EnquiriesPage";
import { CustomersPage } from "@/features/owner/CustomersPage";
import { PackagesListPage } from "@/features/owner/packages/PackagesListPage";
import { PackageEditorPage } from "@/features/owner/packages/PackageEditorPage";
import { DeparturesPage } from "@/features/owner/departures/DeparturesPage";
import {
  BookingsPage,
  PaymentsPage,
  ReportsPage,
} from "@/features/owner/OwnerPlaceholders";
import { AgencySettingsPage } from "@/features/owner/settings/AgencySettingsPage";

const PublicLayout: React.FC = () => (
  <div className="min-h-screen flex flex-col justify-between bg-slate-50">
    <Navbar />
    <main className="flex-1">
      <Outlet />
    </main>
    <Footer />
  </div>
);

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* Public & Customer Routes */}
          <Route element={<PublicLayout />}>
            <Route path="/" element={<HomePage />} />
            <Route path="/tours" element={<ExploreToursPage />} />
            <Route path="/tours/:slug" element={<PackageDetailPage />} />
            <Route path="/contact" element={<ContactPage />} />

            {/* Auth routes */}
            <Route path="/auth/login" element={<SignInPage />} />
            <Route path="/auth/register" element={<RegisterPage />} />

            {/* Customer Protected Routes */}
            <Route path="/account" element={<RequireAuth />}>
              <Route path="profile" element={<ProfilePage />} />
              <Route path="bookings" element={<CustomerBookingsPage />} />
            </Route>
          </Route>

          {/* Owner Dashboard Routes (Protected, exact 9-item nav) */}
          <Route path="/owner" element={<RequireOwner />}>
            <Route element={<OwnerLayout />}>
              <Route path="overview" element={<OverviewPage />} />
              <Route path="enquiries" element={<EnquiriesPage />} />
              <Route path="customers" element={<CustomersPage />} />
              <Route path="packages" element={<PackagesListPage />} />
              <Route path="packages/new" element={<PackageEditorPage />} />
              <Route path="packages/:id" element={<PackageEditorPage />} />
              <Route path="departures" element={<DeparturesPage />} />
              <Route path="bookings" element={<BookingsPage />} />
              <Route path="payments" element={<PaymentsPage />} />
              <Route path="reports" element={<ReportsPage />} />
              <Route path="settings" element={<AgencySettingsPage />} />
            </Route>
          </Route>

          {/* Catch-all redirect */}
          <Route path="*" element={<HomePage />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}
