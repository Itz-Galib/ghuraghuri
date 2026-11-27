import { expect, test, type Locator, type Page } from "@playwright/test";
import { OWNER_EMAIL, OWNER_PASSWORD, WEB_BASE_URL } from "./env";

const expectSlow = expect.configure({ timeout: 30_000 });

test.use({ actionTimeout: 30_000 });

interface JourneyIssues {
  consoleErrors: string[];
  pageErrors: string[];
  httpFailures: string[];
}

interface JourneyMonitor {
  issues: JourneyIssues;
  setRoute(route: string): void;
}

interface Metrics {
  bookings: number;
  revenue: number;
  awaitingCount: number;
  awaitingAmount: number;
}

const TINY_PNG = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/7+gAAAAASUVORK5CYII=",
  "base64"
);

function monitorPage(page: Page): JourneyMonitor {
  const issues: JourneyIssues = {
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
      const url = response.url().split("?")[0] ?? response.url();
      issues.httpFailures.push(`[${currentRoute}] ${response.status()} ${url}`);
    }
  });

  return {
    issues,
    setRoute(route: string) {
      currentRoute = route;
    },
  };
}

async function goto(page: Page, monitor: JourneyMonitor, route: string): Promise<void> {
  monitor.setRoute(route);
  await page.goto(`${WEB_BASE_URL}${route}`, { waitUntil: "networkidle" });
}

function toLocalInput(iso: string): string {
  const date = new Date(iso);
  const offset = date.getTimezoneOffset() * 60_000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 16);
}

function parseAmount(text: string): number {
  const numeric = Number(text.replace(/[^\d.]/g, ""));
  return Number.isFinite(numeric) ? numeric : Number.NaN;
}

async function metric(page: Page, label: string): Promise<number> {
  const value = page.getByText(label, { exact: true }).locator("..").locator("p").nth(1);
  await expectSlow(value).toBeVisible({ timeout: 30_000 });
  return parseAmount((await value.innerText()).trim());
}

async function readOverviewMetrics(page: Page): Promise<Metrics> {
  return {
    bookings: await metric(page, "Total bookings"),
    revenue: await metric(page, "Revenue received"),
    awaitingCount: await metric(page, "Payments awaiting verification"),
    awaitingAmount: await metric(page, "Awaiting verification amount"),
  };
}

function controlByLabelText(page: Page, label: string): Locator {
  return page.getByText(label, { exact: true }).locator("..").locator("select, input").first();
}

async function selectOptionByText(select: Locator, text: string): Promise<string> {
  await expectSlow(select).toBeVisible({ timeout: 30_000 });
  const option = select.locator("option").filter({ hasText: text }).first();
  await expectSlow(option).toHaveCount(1, { timeout: 30_000 });
  const value = await option.getAttribute("value");
  if (!value) {
    throw new Error(`No value for option "${text}"`);
  }
  await select.selectOption(value);
  return value;
}

test("completes the full customer journey through the browser UI", async ({ browser }) => {
  test.setTimeout(10 * 60 * 1000);

  const ownerContext = await browser.newContext();
  const customerContext = await browser.newContext();
  const ownerPage = await ownerContext.newPage();
  const customerPage = await customerContext.newPage();
  const ownerMonitor = monitorPage(ownerPage);
  const customerMonitor = monitorPage(customerPage);

  try {
    const now = Date.now();
    const suffix = `${now.toString(36)}${Math.random().toString(36).slice(2, 6)}`;
    const digits = suffix
      .split("")
      .map((char) => Number.parseInt(char, 36) % 10)
      .join("")
      .slice(0, 8)
      .padEnd(8, "7");
    const localPhone = `017${digits}`;
    const phone = `+880${localPhone.slice(1)}`;
    const customerName = `Journey Traveller ${suffix}`;
    const customerEmail = `journey.customer.${suffix}@example.com`;
    const customerPassword = `JourneyPass${suffix.slice(-6)}!`;
    const title = `Journey Verification Tour ${suffix}`;
    const slug = `journey-tour-${suffix}`;
    const destination = "Bandarban";
    const departureDate = new Date(now + 45 * 86_400_000).toISOString().slice(0, 10);
    const returnDate = new Date(now + 48 * 86_400_000).toISOString().slice(0, 10);
    const bookingDeadline = toLocalInput(new Date(now + 30 * 86_400_000).toISOString());
    const enquiryNotes = `Browser journey enquiry ${suffix}`;
    const transactionReference = `JRN${suffix.toUpperCase()}`;
    const pricePerTraveller = 7500;
    const discount = 500;
    const travellers = 2;
    const advance = 2500;
    const total = pricePerTraveller * travellers - discount;

    // Owner session: sign in and capture dashboard/report baselines.
    await goto(ownerPage, ownerMonitor, "/auth/login");
    await ownerPage.getByPlaceholder("you@example.com").fill(OWNER_EMAIL);
    await ownerPage.getByPlaceholder("••••••••").fill(OWNER_PASSWORD);
    await ownerPage.getByRole("button", { name: "Sign In", exact: true }).click();
    await expectSlow(ownerPage).toHaveURL(/\/owner\/overview/);
    await expectSlow(ownerPage.getByRole("heading", { name: "Agency Overview" })).toBeVisible();

    await goto(ownerPage, ownerMonitor, "/owner/overview");
    const overviewBefore = await readOverviewMetrics(ownerPage);
    await goto(ownerPage, ownerMonitor, "/owner/reports");
    const reportsBookingsBefore = await metric(ownerPage, "Total bookings");
    const reportsRevenueBefore = await metric(ownerPage, "Revenue received (verified)");

    // Owner creates a complete draft package through every editor tab.
    await goto(ownerPage, ownerMonitor, "/owner/packages/new");
    await ownerPage.getByPlaceholder("e.g. Sajek Valley Cloud Escape (3D/2N)").fill(title);
    await ownerPage.getByPlaceholder("sajek-valley-escape").fill(slug);
    await ownerPage.getByPlaceholder("e.g. Sajek, Rangamati").fill(destination);
    await ownerPage.locator('input[name="base_price"]').fill(String(pricePerTraveller));
    await ownerPage.locator('input[name="advance_amount"]').fill(String(advance));

    await ownerPage.getByRole("button", { name: /Itinerary/ }).click();
    await ownerPage
      .getByPlaceholder("e.g. Arrival in Sajek & Sunset from Helipad")
      .fill("Arrival and trip briefing");
    await ownerPage
      .getByPlaceholder("Detailed itinerary points and schedule for this day...")
      .fill("Meet the guide, board the coach and travel to the hills.");

    await ownerPage.getByRole("button", { name: "Inclusions / Exclusions", exact: true }).click();
    await ownerPage.getByPlaceholder("e.g. AC Bus transportation").fill("AC bus transportation");
    await ownerPage.getByPlaceholder("e.g. Personal expenses").fill("Personal expenses");

    await ownerPage.getByRole("button", { name: "Policies", exact: true }).click();
    await ownerPage
      .getByPlaceholder("Specify advance payment timelines and passport/NID submission guidelines...")
      .fill("Advance payment confirms the seat.");
    await ownerPage
      .getByPlaceholder("State cancellation deductions and refund conditions...")
      .fill("Cancel before departure for a partial refund.");

    await ownerPage.getByRole("button", { name: "Save Package", exact: true }).click();
    await expectSlow(ownerPage).toHaveURL(/\/owner\/packages\/[0-9a-f-]{36}/);

    // Cover image is uploaded after the first save, then the package is published.
    await ownerPage.getByRole("button", { name: /Photos/ }).click();
    await ownerPage.locator('input[type="file"]').setInputFiles({
      name: "journey-cover.png",
      mimeType: "image/png",
      buffer: TINY_PNG,
    });
    await expectSlow(ownerPage.getByText("Image uploaded successfully.")).toBeVisible();
    await expectSlow(ownerPage.getByText("Cover", { exact: true })).toBeVisible();

    await goto(ownerPage, ownerMonitor, "/owner/packages");
    const packageRow = ownerPage.getByRole("row").filter({ hasText: title });
    await expectSlow(packageRow).toBeVisible();
    await packageRow.getByRole("button", { name: "Publish", exact: true }).click();
    await expectSlow(ownerPage.getByText("Package successfully published!")).toBeVisible();
    await expectSlow(packageRow).toContainText("PUBLISHED");

    // Owner schedules an open departure for the published package.
    await goto(ownerPage, ownerMonitor, "/owner/departures");
    await ownerPage.getByRole("button", { name: "Schedule Departure" }).click();
    await selectOptionByText(controlByLabelText(ownerPage, "Tour Package *"), title);
    await controlByLabelText(ownerPage, "Departure Date *").fill(departureDate);
    await controlByLabelText(ownerPage, "Return Date *").fill(returnDate);
    await controlByLabelText(ownerPage, "Booking Deadline (Date & Time) *").fill(bookingDeadline);
    await controlByLabelText(ownerPage, "Capacity (Seats) *").fill("20");
    await ownerPage.getByRole("button", { name: "Confirm Schedule" }).click();
    await expectSlow(ownerPage.getByText("Departure successfully scheduled!")).toBeVisible();
    await expectSlow(ownerPage.getByRole("row").filter({ hasText: title })).toBeVisible();

    // Customer registers first so the later public enquiry attaches to this account.
    await goto(customerPage, customerMonitor, "/auth/register");
    await customerPage.getByPlaceholder("e.g. Rahim Uddin").fill(customerName);
    await customerPage.getByPlaceholder("you@example.com").fill(customerEmail);
    await customerPage.getByPlaceholder("01711223344").fill(localPhone);
    await customerPage.getByPlaceholder("At least 6 characters").fill(customerPassword);
    await customerPage.getByRole("button", { name: "Register", exact: true }).click();
    await expectSlow(customerPage).toHaveURL(/\/+$/);

    // Customer submits a public enquiry from the published tour's contact link.
    await goto(customerPage, customerMonitor, `/contact?package=${slug}`);
    await expectSlow(customerPage.getByText("Enquiring about")).toBeVisible();
    await expectSlow(customerPage.getByText(title)).toBeVisible();
    await customerPage.getByLabel("Your name *").fill(customerName);
    await customerPage.getByLabel("Phone (E.164 preferred) *").fill(phone);
    await customerPage.getByLabel("Email (optional)").fill(customerEmail);
    await customerPage.getByLabel("Travellers", { exact: true }).fill(String(travellers));
    await customerPage.getByLabel("Original message / travel notes").fill(enquiryNotes);
    await customerPage.getByRole("button", { name: "Send enquiry" }).click();
    await expectSlow(customerPage.getByText("Enquiry received.")).toBeVisible();

    const referenceText = await customerPage.getByText(/Reference\s+/).innerText();
    const enquiryId = referenceText.match(/[0-9a-f]{8}-[0-9a-f-]{27}/i)?.[0];
    if (!enquiryId) {
      throw new Error(`Could not parse enquiry reference: ${referenceText}`);
    }

    // Owner prepares, sends and approves a quotation from the enquiry detail page.
    await goto(ownerPage, ownerMonitor, `/owner/enquiries/${enquiryId}`);
    await expectSlow(ownerPage.getByRole("heading", { name: customerName })).toBeVisible();
    await expectSlow(ownerPage.getByText(enquiryNotes)).toBeVisible();
    await expectSlow(ownerPage.getByText(/Possible existing customer/)).toHaveCount(0);
    await ownerPage.getByRole("link", { name: "Prepare quotation" }).click();
    await expectSlow(ownerPage).toHaveURL(/\/owner\/quotations\/new\?enquiry=/);

    const enquirySelect = ownerPage.locator('select[name="enquiry_id"]');
    await expectSlow(enquirySelect.locator(`option[value="${enquiryId}"]`)).toHaveCount(1, {
      timeout: 30_000,
    });
    await enquirySelect.selectOption(enquiryId);
    await selectOptionByText(ownerPage.locator('select[name="package_id"]'), title);
    await selectOptionByText(
      ownerPage.locator('select[name="departure_id"]'),
      departureDate
    );
    await ownerPage.locator('input[name="travellers"]').fill(String(travellers));
    await ownerPage
      .locator('input[name="price_per_traveller"]')
      .fill(String(pricePerTraveller));
    await ownerPage.locator('input[name="discount"]').fill(String(discount));
    await ownerPage.locator('input[name="advance_required"]').fill(String(advance));
    await ownerPage
      .locator('input[name="valid_until"]')
      .fill(toLocalInput(new Date(now + 20 * 86_400_000).toISOString()));
    await ownerPage
      .locator('textarea[name="notes_terms"]')
      .fill(`Browser journey quotation ${suffix}`);
    await ownerPage.getByRole("button", { name: "Create quotation" }).click();
    await expectSlow(ownerPage).toHaveURL(/\/owner\/quotations\/[0-9a-f-]{36}/);

    await ownerPage.getByRole("button", { name: "Send", exact: true }).click();
    await expectSlow(ownerPage.getByText("SENT", { exact: true })).toBeVisible();
    await ownerPage.getByRole("button", { name: "Approve", exact: true }).click();
    await expectSlow(ownerPage.getByText("ACCEPTED", { exact: true })).toBeVisible();
    await ownerPage.getByRole("button", { name: "Convert to booking" }).click();
    await expectSlow(ownerPage).toHaveURL(/\/owner\/bookings\/[0-9a-f-]{36}/);

    const bookingNumber = (
      await ownerPage.getByText(/GG-\d{4}-\d+/).first().innerText()
    ).trim();
    expectSlow(bookingNumber).toMatch(/^GG-\d{4}-\d+$/);

    // Conversion must create a booking, but no revenue is recognised before payment.
    await goto(ownerPage, ownerMonitor, "/owner/overview");
    const overviewAfterBooking = await readOverviewMetrics(ownerPage);
    expectSlow(overviewAfterBooking.bookings).toBe(overviewBefore.bookings + 1);
    expectSlow(overviewAfterBooking.revenue).toBe(overviewBefore.revenue);

    await goto(ownerPage, ownerMonitor, "/owner/reports");
    expectSlow(await metric(ownerPage, "Total bookings")).toBe(reportsBookingsBefore + 1);
    expectSlow(await metric(ownerPage, "Revenue received (verified)")).toBe(reportsRevenueBefore);

    // Customer finds the converted booking and submits a payment for verification.
    await goto(customerPage, customerMonitor, "/account/bookings");
    const bookingLink = customerPage.getByRole("link", { name: bookingNumber });
    await expectSlow(bookingLink).toBeVisible();
    await bookingLink.click();
    await expectSlow(customerPage).toHaveURL(/\/account\/bookings\/[0-9a-f-]{36}/);
    await expectSlow(customerPage.getByText("pending payment")).toBeVisible();
    const displayedTotal = customerPage
      .getByText("Total", { exact: true })
      .locator("..")
      .locator("p")
      .nth(1);
    expectSlow(parseAmount((await displayedTotal.innerText()).trim())).toBeCloseTo(total, 2);

    await customerPage.locator('input[name="amount"]').fill(String(advance));
    await customerPage.locator('input[name="transaction_reference"]').fill(transactionReference);
    await customerPage.locator('input[name="sender_number"]').fill(phone);
    await customerPage.getByRole("button", { name: "Submit payment" }).click();
    await expectSlow(customerPage.getByText(transactionReference)).toBeVisible();
    await expectSlow(customerPage.getByText("SUBMITTED", { exact: true })).toBeVisible();
    await expectSlow(customerPage.getByText("pending payment")).toBeVisible();

    // The submitted payment is pending and must not count as revenue yet.
    await goto(ownerPage, ownerMonitor, "/owner/overview");
    const overviewAfterSubmission = await readOverviewMetrics(ownerPage);
    expectSlow(overviewAfterSubmission.awaitingCount).toBe(overviewBefore.awaitingCount + 1);
    expectSlow(overviewAfterSubmission.awaitingAmount).toBeCloseTo(
      overviewBefore.awaitingAmount + advance,
      2
    );
    expectSlow(overviewAfterSubmission.revenue).toBe(overviewBefore.revenue);

    // Owner verifies the payment, which confirms the booking.
    await goto(ownerPage, ownerMonitor, "/owner/payments");
    const paymentRow = ownerPage.getByRole("row").filter({ hasText: transactionReference });
    await expectSlow(paymentRow).toBeVisible();
    await paymentRow.getByRole("button", { name: "Verify", exact: true }).click();
    await expectSlow(paymentRow).toContainText("VERIFIED");

    await goto(customerPage, customerMonitor, customerPage.url().replace(WEB_BASE_URL, ""));
    await expectSlow(customerPage.getByText("CONFIRMED", { exact: true })).toBeVisible();
    await expectSlow(customerPage.getByText(transactionReference)).toBeVisible();
    await expectSlow(customerPage.getByText("VERIFIED", { exact: true })).toBeVisible();

    // Final overview and reports figures must reflect only the verified payment.
    await goto(ownerPage, ownerMonitor, "/owner/overview");
    const overviewAfterVerification = await readOverviewMetrics(ownerPage);
    expectSlow(overviewAfterVerification.bookings).toBe(overviewBefore.bookings + 1);
    expectSlow(overviewAfterVerification.awaitingCount).toBe(overviewBefore.awaitingCount);
    expectSlow(overviewAfterVerification.revenue).toBeCloseTo(overviewBefore.revenue + advance, 2);

    await goto(ownerPage, ownerMonitor, "/owner/reports");
    expectSlow(await metric(ownerPage, "Total bookings")).toBe(reportsBookingsBefore + 1);
    expectSlow(await metric(ownerPage, "Revenue received (verified)")).toBeCloseTo(
      reportsRevenueBefore + advance,
      2
    );

    expectSlow(ownerMonitor.issues.consoleErrors).toEqual([]);
    expectSlow(ownerMonitor.issues.pageErrors).toEqual([]);
    expectSlow(ownerMonitor.issues.httpFailures).toEqual([]);
    expectSlow(customerMonitor.issues.consoleErrors).toEqual([]);
    expectSlow(customerMonitor.issues.pageErrors).toEqual([]);
    expectSlow(customerMonitor.issues.httpFailures).toEqual([]);
  } finally {
    console.log(
      "JOURNEY_REPORT",
      JSON.stringify(
        {
          owner: ownerMonitor.issues,
          customer: customerMonitor.issues,
        },
        null,
        2
      )
    );
    await ownerContext.close();
    await customerContext.close();
  }
});
