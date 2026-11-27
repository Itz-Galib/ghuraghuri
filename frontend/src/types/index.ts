export interface User {
  id: string;
  agency_id: string;
  email: string;
  full_name: string;
  phone_normalized: string | null;
  role: "OWNER" | "CUSTOMER" | "STAFF";
  is_active: boolean;
}

export interface AgencySettings {
  id: string;
  agency_id: string;
  agency_name: string;
  email: string | null;
  phone: string | null;
  address: string | null;
  logo_url: string | null;
  default_currency: string;
  payment_instructions: string | null;
}

export type PackageStatus = "DRAFT" | "PUBLISHED" | "ARCHIVED";

export interface PackageImage {
  id: string;
  storage_key: string;
  url: string | null;
  caption: string | null;
  sort_order: number;
  is_cover: boolean;
}

export interface ItineraryDay {
  id?: string;
  day_number: number;
  title: string;
  description: string;
  accommodation: string | null;
  meals: string | null;
  sort_order: number;
}

export interface PackageInclusion {
  id?: string;
  item: string;
  sort_order: number;
}

export interface PackageExclusion {
  id?: string;
  item: string;
  sort_order: number;
}

export interface Package {
  id: string;
  agency_id: string;
  title: string;
  slug: string;
  destination: string;
  category?: string | null;
  published_at?: string | null;
  description: string | null;
  base_price: number | string;
  discount: number | string;
  advance_amount: number | string | null;
  advance_percentage: number | null;
  currency: string;
  booking_policy: string | null;
  cancellation_policy: string | null;
  status: PackageStatus;
  cover_image_url?: string | null;
  duration_days?: number;
  images: PackageImage[];
  itinerary_days: ItineraryDay[];
  inclusions: PackageInclusion[];
  exclusions: PackageExclusion[];
}

export interface PackageListItem {
  id: string;
  title: string;
  slug: string;
  destination: string;
  base_price: number | string;
  discount: number | string;
  currency: string;
  status: PackageStatus;
  cover_image_url: string | null;
  duration_days: number;
}

export type DepartureStatus = "OPEN" | "CLOSED" | "CANCELLED" | "COMPLETED";

export interface Departure {
  id: string;
  agency_id: string;
  package_id: string;
  departure_date: string;
  return_date: string;
  booking_deadline: string;
  capacity: number;
  seats_booked: number;
  available_seats: number;
  status: DepartureStatus;
  price_override: number | string | null;
  package_title?: string | null;
}
