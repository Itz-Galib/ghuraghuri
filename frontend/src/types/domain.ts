import type { components } from "./api.generated";

export type AgencySettings = components["schemas"]["AgencySettingsRead"];
export type Booking = components["schemas"]["BookingRead"];
export type BookingEvent = components["schemas"]["BookingEventRead"];
export type Customer = components["schemas"]["CustomerRead"];
export type CustomerDetail = components["schemas"]["CustomerDetailRead"];
export type Departure = components["schemas"]["DepartureRead"];
export type Enquiry = components["schemas"]["EnquiryRead"];
export type EnquiryNote = components["schemas"]["EnquiryNoteRead"];
export type Overview = components["schemas"]["OverviewRead"];
export type PackageDetail = components["schemas"]["PackageRead"];
export type PackageListItem = components["schemas"]["PackageListRead"];
export type PackageListPage = components["schemas"]["PackageListPage"];
export type Payment = components["schemas"]["PaymentRead"];
export type Quotation = components["schemas"]["QuotationRead"];
export type Reports = components["schemas"]["ReportsRead"];

export type EnquiryStatus = Enquiry["status"];
export type EnquirySource = Enquiry["source"];
export type QuotationStatus = Quotation["status"];
export type BookingStatus = Booking["status"];
export type PaymentStatus = Payment["status"];
export type PaymentMethod = Payment["method"];

export const ENQUIRY_STATUSES: EnquiryStatus[] = [
  "NEW",
  "CONTACTED",
  "QUOTATION_SENT",
  "FOLLOW_UP",
  "CONVERTED",
  "LOST",
  "CLOSED",
];

export const ENQUIRY_SOURCES: EnquirySource[] = [
  "WEBSITE",
  "PHONE",
  "WALK_IN",
  "REFERRAL",
  "OTHER",
];

export const QUOTATION_STATUSES: QuotationStatus[] = [
  "DRAFT",
  "SENT",
  "ACCEPTED",
  "REJECTED",
  "EXPIRED",
];

export const BOOKING_STATUSES: BookingStatus[] = [
  "PENDING_PAYMENT",
  "CONFIRMED",
  "CANCELLED",
  "EXPIRED",
  "COMPLETED",
];

export const PAYMENT_STATUSES: PaymentStatus[] = ["SUBMITTED", "VERIFIED", "REJECTED"];

export const PAYMENT_METHODS: PaymentMethod[] = [
  "BKASH",
  "NAGAD",
  "BANK_TRANSFER",
  "CASH",
  "OTHER",
];
