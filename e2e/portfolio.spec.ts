import { expect, test, type Page } from "@playwright/test";

async function submitContactForm(page: Page) {
  const postResponse = page.waitForResponse(
    (response) => response.request().method() === "POST" && new URL(response.url()).pathname === "/",
  );
  await page.getByRole("button", { name: /Send message/ }).click();
  return postResponse;
}

test("Google Drive player fits its card and the pop-out opens the source link", async ({
  page,
  context,
}) => {
  const shareUrl = "https://drive.google.com/file/d/playwright-drive-video-123/view?usp=sharing";
  await context.route("https://drive.google.com/**", (route) =>
    route.fulfill({
      status: 200,
      contentType: "text/html",
      body: "<!doctype html><title>Mock Drive</title>",
    }),
  );
  await page.goto("/projects/playwright-video-ui/", { waitUntil: "domcontentloaded" });

  const card = page.locator(".project-video-card-drive");
  const frame = card.locator(".video-frame");
  const iframe = frame.locator("iframe");
  const popout = frame.getByRole("link", { name: "Open project video in a new tab" });
  await expect(card).toBeVisible();
  await expect(iframe).toHaveAttribute(
    "src",
    "https://drive.google.com/file/d/playwright-drive-video-123/preview?hl=en",
  );
  await expect(popout).toHaveAttribute("href", shareUrl);
  await expect(popout).toHaveCSS("position", "absolute");

  for (const viewport of [
    { width: 1280, height: 900 },
    { width: 390, height: 844 },
  ]) {
    await page.setViewportSize(viewport);
    const geometry = await card.evaluate((element) => {
      const rect = (selector: string) => {
        const node = element.querySelector(selector);
        if (!node) throw new Error(`Missing ${selector} in video fixture`);
        const bounds = node.getBoundingClientRect();
        return {
          left: bounds.left,
          right: bounds.right,
          top: bounds.top,
          bottom: bounds.bottom,
          width: bounds.width,
          height: bounds.height,
        };
      };
      const cardBounds = element.getBoundingClientRect();
      return {
        card: {
          left: cardBounds.left,
          right: cardBounds.right,
          top: cardBounds.top,
          bottom: cardBounds.bottom,
          width: cardBounds.width,
          height: cardBounds.height,
        },
        frame: rect(".video-frame"),
        iframe: rect("iframe"),
        popout: rect(".video-popout"),
      };
    });

    expect(geometry.frame.width).toBeGreaterThan(0);
    expect(geometry.frame.width / geometry.frame.height).toBeCloseTo(16 / 9, 1);
    expect(Math.abs(geometry.iframe.left - geometry.frame.left)).toBeLessThanOrEqual(1);
    expect(Math.abs(geometry.iframe.top - geometry.frame.top)).toBeLessThanOrEqual(1);
    expect(Math.abs(geometry.iframe.width - geometry.frame.width)).toBeLessThanOrEqual(1);
    expect(Math.abs(geometry.iframe.height - geometry.frame.height)).toBeLessThanOrEqual(1);
    expect(geometry.frame.left).toBeGreaterThanOrEqual(geometry.card.left);
    expect(geometry.frame.right).toBeLessThanOrEqual(geometry.card.right);
    expect(geometry.popout.left).toBeGreaterThanOrEqual(geometry.frame.left);
    expect(geometry.popout.right).toBeLessThanOrEqual(geometry.frame.right);
    expect(geometry.popout.top).toBeGreaterThanOrEqual(geometry.frame.top);
    expect(geometry.popout.bottom).toBeLessThanOrEqual(geometry.frame.bottom);
  }

  const openedPagePromise = context.waitForEvent("page");
  await popout.click();
  const openedPage = await openedPagePromise;
  await expect(openedPage).toHaveURL(shareUrl);
  await openedPage.close();
});

test.describe("theme preference", () => {
  test("switches themes and keeps the choice on the projects page", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto("/", { waitUntil: "domcontentloaded" });

    await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
    await expect(page.locator(":root")).toHaveCSS("--page", "#08111f");
    await page.getByRole("button", { name: "Switch to light theme" }).click();

    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(page.locator(":root")).toHaveCSS("--page", "#f4f7fb");
    await expect(page.locator('meta[name="theme-color"]')).toHaveAttribute("content", "#f4f7fb");
    await expect(page.getByRole("button", { name: "Switch to dark theme" })).toBeVisible();
    await expect.poll(() => page.evaluate(() => localStorage.getItem("portfolio-theme"))).toBe("light");

    await page.getByRole("link", { name: "Projects", exact: true }).click();
    await expect(page).toHaveURL(/\/projects\/$/);
    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(page.getByRole("button", { name: "Switch to dark theme" })).toBeVisible();
  });

  test("a saved preference overrides the operating system preference", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.addInitScript(() => localStorage.setItem("portfolio-theme", "light"));
    await page.goto("/projects/", { waitUntil: "domcontentloaded" });

    await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
    await expect(page.getByRole("button", { name: "Switch to dark theme" })).toBeVisible();
  });
});

test("mobile navigation opens as a sidebar and keeps the main controls visible", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/", { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("link", { name: "Tasneem Mohamed Kamal, home" })).toBeVisible();
  await expect(page.getByRole("link", { name: /Contact/ })).toBeVisible();
  await expect(page.locator("[data-theme-toggle]")).toBeVisible();

  const menuButton = page.locator("[data-menu-toggle]");
  await menuButton.click();
  await expect(menuButton).toHaveAttribute("aria-expanded", "true");
  await expect(page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "About" })).toBeVisible();
  await expect(page.getByRole("navigation", { name: "Primary navigation" }).getByRole("link", { name: "Projects" })).toBeVisible();

  await page.keyboard.press("Escape");
  await expect(menuButton).toHaveAttribute("aria-expanded", "false");
  await expect(menuButton).toBeFocused();
});

test("project detail shows its GitHub gallery and complete project information", async ({ page }) => {
  await page.goto("/projects/stringtopia-e-commerce/", { waitUntil: "domcontentloaded" });

  await expect(page.getByRole("heading", { name: "Stringtopia", level: 1 })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Project description" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Project gallery" })).toBeVisible();
  await expect(page.locator(".project-gallery-item")).toHaveCount(6);
  await expect(page.getByRole("link", { name: "Source code" })).toHaveAttribute(
    "href",
    "https://github.com/Tasneem849/Stringtopia-E-Commerce",
  );
  await expect(page.locator('meta[property="og:image"]')).toHaveAttribute(
    "content",
    /github\.com\/user-attachments\/assets\//,
  );
  await expect(page.getByRole("heading", { name: "Project videos" })).toHaveCount(0);
});

test("projects seeded from GitHub have image content and working detail links", async ({ page }) => {
  await page.goto("/projects/", { waitUntil: "domcontentloaded" });

  for (const title of [
    "Pinterest-Inspired Pinboard",
    "React Notes App",
    "Flask To-Do Tracker",
    "VBOS — Volleyball Operating System",
  ]) {
    await expect(page.getByRole("heading", { name: title, level: 2 })).toBeVisible();
  }

  await expect(
    page.locator('img[src^="https://raw.githubusercontent.com/Tasneem849/Pinterest-App/main/client/public/pins/"]'),
  ).toHaveCount(1);
  await expect(
    page.locator('a[href="/projects/pinterest-inspired-pinboard/"]').first(),
  ).toBeVisible();
  await expect(page.locator(".project-card .project-description")).toHaveCount(0);
});

test("contact message field exposes its server-enforced maximum length", async ({ page }) => {
  await page.goto("/", { waitUntil: "domcontentloaded" });

  await expect(page.getByLabel("Message", { exact: true })).toHaveAttribute("maxlength", "5000");
});

test("VBOS is clearly marked in development on its card and detail page", async ({ page }) => {
  await page.goto("/projects/", { waitUntil: "domcontentloaded" });

  const vbosCard = page.locator(".project-card").filter({
    has: page.getByRole("heading", { name: "VBOS — Volleyball Operating System", level: 2 }),
  });
  await expect(vbosCard.getByText("In development", { exact: true })).toBeVisible();
  await expect(vbosCard.locator(".project-status-label")).toHaveCSS("border-radius", "99px");
  await expect(vbosCard.locator(".project-status-label")).toHaveCSS("text-transform", "uppercase");
  await vbosCard.getByRole("link", { name: "Project details" }).click();

  await expect(page).toHaveURL(/\/projects\/volleyball-operating-system\/$/);
  await expect(page.getByRole("heading", { name: "VBOS — Volleyball Operating System", level: 1 })).toBeVisible();
  await expect(page.locator(".project-detail-status")).toHaveText("In development");
  await expect(page.getByText("The project is under active development.")).toBeVisible();
});

test("Inter is loaded and headings have a clear visual weight", async ({ page }) => {
  const fontNetwork = [] as string[];
  page.on("response", (response) => {
    if (/fonts\.(?:googleapis|gstatic)\.com/.test(response.url())) {
      fontNetwork.push(`${response.status()} ${response.url()}`);
    }
  });
  page.on("requestfailed", (request) => {
    if (/fonts\.(?:googleapis|gstatic)\.com/.test(request.url())) {
      fontNetwork.push(`failed ${request.url()}: ${request.failure()?.errorText ?? "unknown error"}`);
    }
  });
  await page.goto("/", { waitUntil: "load" });

  const loadedFontFaces = await page.evaluate(async () => {
    const faces = await document.fonts.load('400 16px "Inter"', "Portfolio typography 0123456789");
    await document.fonts.ready;
    return faces.map(({ family, status }) => ({ family, status }));
  });

  expect(
    loadedFontFaces.some(({ family, status }) => family.replace(/["']/g, "") === "Inter" && status === "loaded"),
    `Expected a loaded Inter font face, received: ${JSON.stringify(loadedFontFaces)}. ` +
      `Font requests: ${fontNetwork.join("; ") || "none"}`,
  ).toBeTruthy();
  await expect(page.locator("body")).toHaveCSS("font-family", /^Inter,/);
  await expect(page.locator(".hero h1")).toHaveCSS("font-weight", "750");
});

test("copy button copies the email and exposes temporary accessible feedback", async ({
  page,
  context,
  browserName,
}) => {
  test.skip(browserName !== "chromium", "Clipboard permissions are verified in Chromium.");
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/", { waitUntil: "domcontentloaded" });

  const copyButton = page.getByRole("button", { name: "Copy email address" });
  await copyButton.click();

  await expect(page.getByRole("button", { name: "Email address copied" })).toBeVisible();
  await expect.poll(() => page.evaluate(() => navigator.clipboard.readText())).toBe(
    "tasneemmohamed2013@gmail.com",
  );
});

test("contact form shows success after a real Django submission", async ({ page }) => {
  await page.setExtraHTTPHeaders({ "X-Forwarded-For": "198.51.100.21" });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  await page.getByLabel("Name", { exact: true }).fill("Playwright Visitor");
  await page.getByLabel("Email", { exact: true }).fill("visitor@gmail.com");
  await page.getByLabel("Message", { exact: true }).fill("I am testing the contact form.");
  expect((await submitContactForm(page)).status()).toBe(302);

  await expect(page.locator("#contact-panel .form-message")).toHaveText(
    "Thank you! Your message has been received.",
  );
  await expect(page.getByLabel("Message", { exact: true })).toHaveValue("");
});

test("contact form shows an accessible error after a real CSRF rejection", async ({ page }) => {
  await page.setExtraHTTPHeaders({ "X-Forwarded-For": "198.51.100.22" });
  await page.goto("/", { waitUntil: "domcontentloaded" });
  await page.getByLabel("Name", { exact: true }).fill("Playwright Visitor");
  await page.getByLabel("Email", { exact: true }).fill("visitor@gmail.com");
  await page.getByLabel("Message", { exact: true }).fill("I am testing a failed response.");
  await page.locator('input[name="csrfmiddlewaretoken"]').evaluate((input: HTMLInputElement) => {
    input.value = "invalid-csrf-token";
  });
  const submitButton = page.getByRole("button", { name: /Send message/ });
  const postResponse = page.waitForResponse(
    (response) => response.request().method() === "POST" && new URL(response.url()).pathname === "/",
  );
  await submitButton.click();
  expect((await postResponse).status()).toBe(403);

  await expect(page.getByRole("alert")).toHaveText(
    "We couldn't send your message. Please try again or contact me directly.",
  );
  await expect(submitButton).toBeEnabled();
});

test(
  "contact form explains the rate limit and restores the button on 429",
  async ({ page, browserName }, testInfo) => {
    test.setTimeout(90_000);
    const rateLimitMessage = "You have sent several messages recently. Please try again later.";
    const testIp = {
      chromium: `198.51.100.${23 + testInfo.retry * 10}`,
      firefox: `198.51.100.${24 + testInfo.retry * 10}`,
      webkit: `198.51.100.${25 + testInfo.retry * 10}`,
    }[browserName];
    await page.setExtraHTTPHeaders({ "X-Forwarded-For": testIp });
    await page.goto("/", { waitUntil: "domcontentloaded" });
    const submitButton = page.getByRole("button", { name: /Send message/ });

    // Invalid submissions should leave the allowance untouched, even after five typos.
    for (let attempt = 0; attempt < 5; attempt += 1) {
      await page.getByLabel("Name", { exact: true }).fill("Playwright Visitor");
      await page.getByLabel("Email", { exact: true }).fill("visitor@mailinator.com");
      await page.getByLabel("Message", { exact: true }).fill(`Typo attempt ${attempt + 1}.`);
      const invalidResponse = await submitContactForm(page);
      expect(invalidResponse.status()).toBe(200);
      await expect(page.locator("#contact-panel .field-error")).toHaveText(
        "Please use a permanent email address.",
      );
    }

    // Five valid messages are accepted; the sixth receives the real 429 response.
    for (let attempt = 0; attempt < 5; attempt += 1) {
      await page.getByLabel("Name", { exact: true }).fill("Playwright Visitor");
      await page.getByLabel("Email", { exact: true }).fill("visitor@gmail.com");
      await page.getByLabel("Message", { exact: true }).fill(`Valid message ${attempt + 1}.`);
      const acceptedResponse = await submitContactForm(page);
      expect(acceptedResponse.status()).toBe(302);
      await expect(page.locator("#contact-panel .form-message")).toHaveText(
        "Thank you! Your message has been received.",
      );
      await expect(page.getByLabel("Message", { exact: true })).toHaveValue("");
    }

    await page.getByLabel("Name", { exact: true }).fill("Playwright Visitor");
    await page.getByLabel("Email", { exact: true }).fill("visitor@gmail.com");
    await page.getByLabel("Message", { exact: true }).fill("I am checking the rate-limit response.");
    const rateLimitedResponse = await submitContactForm(page);
    expect(rateLimitedResponse.status()).toBe(429);

    await expect(page.getByRole("alert")).toHaveText(rateLimitMessage);
    await expect(submitButton).toBeEnabled();
  },
);

test("theme stylesheet and script are served", async ({ request }) => {
  const css = await request.get("/static/css/portfolio.css");
  const javascript = await request.get("/static/js/theme.js");
  const navigation = await request.get("/static/js/navigation.js");
  const favicon = await request.get("/static/images/favicon.svg");
  const preview = await request.get("/static/images/og-portfolio.png");

  expect(css.ok()).toBeTruthy();
  expect(javascript.ok()).toBeTruthy();
  expect(navigation.ok()).toBeTruthy();
  expect(favicon.ok()).toBeTruthy();
  expect(preview.ok()).toBeTruthy();
});
