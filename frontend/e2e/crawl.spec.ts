import { mkdir } from "node:fs/promises";
import path from "node:path";
import { APIRequestContext, Page, expect, test } from "@playwright/test";
import { API_BASE_URL, OWNER_EMAIL, OWNER_PASSWORD, WEB_BASE_URL } from "./env";

interface CrawlIssues {
  consoleErrors: string[];
  pageErrors: string[];
  httpFailures: string[];
}

interface CrawlMonitor extends CrawlIssues {
  setRoute(route: string): void;
}

interface TokenResponse {
  access_token: string;
  user: { id: string; role: string };
}

interface PackageRow {
  id: string;
  slug: string;
  status: string;
}

interface IdRow {
  id: string;
}

interface EnquiryRow {
  id: string;
  customer_id: string | null;
}

interface CrawlFixtures {
  customerEmail: string;
  customerPassword: string;
  packageSlug: string;
  packageId: string;
  enquiryId: string;
  customerId: string;
  quotationId: string;
  ownerBookingId: string;
  customerBookingId: string;
}

const SCREENSHOT_DIR = path.resolve(process.cwd(), "e2e-screenshots");

function safeUrl(url: string): string {
  return url.split("?")[0] ?? url;
}

function monitorPage(page: Page): CrawlMonitor {
  const issues: CrawlIssues = {
    consoleErrors: [],
    pageErrors: [],
    httpFailures: [],
  };
  let currentRoute = "initial-load";

  page.on("console", (message) => {
    if (message.type() === "error") {
      issues.consoleErrors.push(`[${currentRoute}] ${message.text()}`);
    }
  });
  page.on("pageerror", (error) => {
    issues.pageErrors.push(`[${currentRoute}] ${error.message}`);
  });
  page.on("response", (response) => {
    if (response.status() >= 400) {
      issues.httpFailures.push(`[${currentRoute}] ${response.status()} ${safeUrl(response.url())}`);
    }
  });

  return {
    ...issues,
    setRoute(route: string) {
      currentRoute = route;
    },
  };
}

async function apiCall<T>(
  request: APIRequestContext,
  method: string,
  route: string,
  options: { token?: string; data?: unknown; expected?: number } = {}
): Promise<T> {
  const headers: Record<string, string> = {};
  if (options.token) headers.Authorization = `Bearer ${options.token}`;

  const init: { method: string; headers: Record<string, string>; data?: unknown } = {
    method,
    headers,
  };
  if (options.data !== undefined) init.data = options.data;

  const response = await request.fetch(`${API_BASE_URL}${route}`, init);
  const expected = options.expected ?? 200;
  if (response.status() !== expected) {
    throw new Error(`${method} ${route} -> ${response.status()}: ${await response.text()}`);
  }
  return (await response.json()) as T;
}

async function createCrawlFixtures(request: APIRequestContext): Promise<CrawlFixtures> {
  const owner = await apiCall<TokenResponse>(request, "POST", "/api/v1/auth/login", {
    data: { email: OWNER_EMAIL, password: OWNER_PASSWORD },
  });
  const ownerToken = owner.access_token;
  const suffix = `${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`;
  const digits = suffix
    .split("")
    .map((char) => Number.parseInt(char, 36) % 10)
    .join("")
    .slice(0, 10)
    .padEnd(10, "7");
  const phone = `+88017${digits}`;
  const packageSlug = `crawl-tour-${suffix}`;

  const createdPackage = await apiCall<PackageRow>(request, "POST", "/api/v1/owner/packages", {
    token: ownerToken,
    data: {
      title: `Crawl Verification Tour ${suffix}`,
      slug: packageSlug,
      destination: "Bandarban",
      description: "Package created by the browser crawl fixture.",
      base_price: "6000.00",
      discount: "0.00",
      advance_amount: "1000.00",
      currency: "BDT",
      booking_policy: "Advance payment confirms the seat.",
      cancellation_policy: "Cancellations release held seats.",
      itinerary_days: [
        { day_number: 1, title: "Arrival", description: "Arrive and meet the guide." },
      ],
      inclusions: [{ item: "Guide", sort_order: 1 }],
      exclusions: [{ item: "Personal expenses", sort_order: 1 }],
    },
  });

  const tinyPng = Buffer.from(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/7+gAAAAASUVORK5CYII=",
    "base64"
  );
  const imageResponse = await request.fetch(
    `${API_BASE_URL}/api/v1/owner/packages/${createdPackage.id}/images`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${ownerToken}` },
      multipart: {
        file: { name: "crawl-cover.png", mimeType: "image/png", buffer: tinyPng },
        caption: "Crawl cover",
        is_cover: "true",
      },
    }
  );
  if (imageResponse.status() >= 400) {
    throw new Error(`Cover upload failed: ${imageResponse.status()} ${await imageResponse.text()}`);
  }

  await apiCall(request, "POST", `/api/v1/owner/packages/${createdPackage.id}/publish`, {
    token: ownerToken,
  });

  const departureDate = new Date(Date.now() + 45 * 24 * 3600 * 1000)
    .toISOString()
    .slice(0, 10);
  const returnDate = new Date(Date.now() + 48 * 24 * 3600 * 1000)
    .toISOString()
    .slice(0, 10);
  const departure = await apiCall<IdRow>(request, "POST", "/api/v1/owner/departures", {
    token: ownerToken,
    data: {
      package_id: createdPackage.id,
      departure_date: departureDate,
      return_date: returnDate,
      booking_deadline: new Date(Date.now() + 30 * 24 * 3600 * 1000).toISOString(),
      capacity: 20,
    },
  });

  const enquiry = await apiCall<EnquiryRow>(request, "POST", "/api/v1/public/enquiries", {
    expected: 201,
    data: {
      customer_name: `Crawl Traveller ${suffix}`,
      phone,
      email: `crawl.traveller.${suffix}@example.com`,
      package_id: createdPackage.id,
      departure_id: departure.id,
      travellers: 2,
      preferred_date: new Date(Date.now() + 40 * 24 * 3600 * 1000).toISOString(),
      notes: "Crawl verification enquiry",
    },
  });
  if (!enquiry.customer_id) throw new Error("Crawl enquiry did not create a customer");

  const quotation = await apiCall<IdRow>(request, "POST", "/api/v1/owner/quotations", {
    token: ownerToken,
    expected: 201,
    data: {
      enquiry_id: enquiry.id,
      package_id: createdPackage.id,
      departure_id: departure.id,
      travellers: 2,
      price_per_traveller: "6000.00",
      discount: "0.00",
      advance_required: "1000.00",
      valid_until: new Date(Date.now() + 20 * 24 * 3600 * 1000).toISOString(),
      notes_terms: "Crawl verification quotation",
    },
  });
  await apiCall(request, "POST", `/api/v1/owner/quotations/${quotation.id}/send`, {
    token: ownerToken,
  });
  await apiCall(request, "POST", `/api/v1/owner/quotations/${quotation.id}/accept`, {
    token: ownerToken,
  });

  const ownerBooking = await apiCall<IdRow>(request, "POST", "/api/v1/owner/bookings", {
    token: ownerToken,
    expected: 201,
    data: { quotation_id: quotation.id, source: "PHONE" },
  });

  const customerEmail = `crawl.customer.${suffix}@example.com`;
  const customerPassword = `CrawlPass${suffix.slice(-6)}!`;
  const customer = await apiCall<TokenResponse>(request, "POST", "/api/v1/auth/register", {
    expected: 200,
    data: {
      full_name: `Crawl Customer ${suffix}`,
      email: customerEmail,
      phone: `+88019${digits}`,
      password: customerPassword,
    },
  });
  const customerBooking = await apiCall<IdRow>(request, "POST", "/api/v1/customer/bookings", {
    token: customer.access_token,
    expected: 201,
    data: { departure_id: departure.id, travellers: 1, notes: "Crawl customer booking" },
  });

  return {
    customerEmail,
    customerPassword,
    packageSlug,
    packageId: createdPackage.id,
    enquiryId: enquiry.id,
    customerId: enquiry.customer_id,
    quotationId: quotation.id,
    ownerBookingId: ownerBooking.id,
    customerBookingId: customerBooking.id,
  };
}

function routeKey(label: string, route: string): string {
  const slug = route
    .replace(/[^a-zA-Z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .toLowerCase();
  return `${label}-${slug || "root"}`.slice(0, 180);
}

async function screenshotBothViewports(page: Page, key: string): Promise<void> {
  const original = page.viewportSize();
  for (const [label, width, height] of [
    ["desktop", 1280, 900],
    ["mobile", 390, 844],
  ] as const) {
    await page.setViewportSize({ width, height });
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, `${key}-${label}.png`),
      fullPage: true,
    });
  }
  if (original) await page.setViewportSize(original);
}

async function visitRoute(
  page: Page,
  monitor: CrawlMonitor,
  label: string,
  route: string
): Promise<void> {
  monitor.setRoute(route);
  await page.goto(route);
  await page.waitForLoadState("networkidle");
  const body = await page.locator("body").innerText();
  expect(body, `${label} ${route} rendered a fetch failure`).not.toContain("Failed to fetch");
  await screenshotBothViewports(page, routeKey(label, route));
}

async function loginThroughUi(
  page: Page,
  monitor: CrawlMonitor,
  email: string,
  password: string,
  expected: RegExp
): Promise<void> {
  monitor.setRoute("/auth/login");
  await page.goto("/auth/login");
  await page.getByPlaceholder("you@example.com").fill(email);
  await page.getByPlaceholder("••••••••").fill(password);
  await page.getByRole("button", { name: "Sign In" }).click();
  await expect(page).toHaveURL(expected);
}

test("crawl every public, owner, and customer page in a real browser", async ({
  browser,
  request,
}) => {
  test.setTimeout(900_000);
  await mkdir(SCREENSHOT_DIR, { recursive: true });
  const fixtures = await createCrawlFixtures(request);

  const ownerContext = await browser.newContext({
    baseURL: WEB_BASE_URL,
    viewport: { width: 1280, height: 900 },
  });
  const ownerPage = await ownerContext.newPage();
  const ownerIssues = monitorPage(ownerPage);

  const publicRoutes = [
    "/",
    "/tours",
    `/tours/${fixtures.packageSlug}`,
    "/contact",
    "/auth/login",
    "/auth/register",
  ];
  for (const route of publicRoutes) {
    await visitRoute(ownerPage, ownerIssues, "public", route);
  }

  await loginThroughUi(ownerPage, ownerIssues, OWNER_EMAIL, OWNER_PASSWORD, /\/owner\/overview$/);

  const ownerNavRoutes = [
    "/owner/overview",
    "/owner/enquiries",
    "/owner/customers",
    "/owner/quotations",
    "/owner/packages",
    "/owner/departures",
    "/owner/bookings",
    "/owner/payments",
    "/owner/reports",
    "/owner/settings",
  ];
  const ownerDetailRoutes = [
    `/owner/enquiries/${fixtures.enquiryId}`,
    `/owner/customers/${fixtures.customerId}`,
    "/owner/quotations/new",
    `/owner/quotations/${fixtures.quotationId}`,
    `/owner/quotations/${fixtures.quotationId}/print`,
    "/owner/packages/new",
    `/owner/packages/${fixtures.packageId}`,
    `/owner/bookings/${fixtures.ownerBookingId}`,
  ];

  for (const route of [...ownerNavRoutes, ...ownerDetailRoutes]) {
    await visitRoute(ownerPage, ownerIssues, "owner", route);
  }
  await ownerContext.close();

  const customerContext = await browser.newContext({
    baseURL: WEB_BASE_URL,
    viewport: { width: 1280, height: 900 },
  });
  const customerPage = await customerContext.newPage();
  const customerIssues = monitorPage(customerPage);
  await loginThroughUi(
    customerPage,
    customerIssues,
    fixtures.customerEmail,
    fixtures.customerPassword,
    /\/$/
  );
  await expect(customerPage.getByRole("link", { name: /my bookings/i })).toBeVisible();

  const customerRoutes = [
    "/account/profile",
    "/account/bookings",
    `/account/bookings/${fixtures.customerBookingId}`,
  ];
  for (const route of customerRoutes) {
    await visitRoute(customerPage, customerIssues, "customer", route);
  }
  await customerContext.close();

  const report = { owner: ownerIssues, customer: customerIssues };
  console.log("CRAWL_REPORT", JSON.stringify(report, null, 2));
  expect(ownerIssues.consoleErrors, "owner/public console errors").toEqual([]);
  expect(ownerIssues.pageErrors, "owner/public uncaught exceptions").toEqual([]);
  expect(ownerIssues.httpFailures, "owner/public HTTP failures").toEqual([]);
  expect(customerIssues.consoleErrors, "customer console errors").toEqual([]);
  expect(customerIssues.pageErrors, "customer uncaught exceptions").toEqual([]);
  expect(customerIssues.httpFailures, "customer HTTP failures").toEqual([]);
});
