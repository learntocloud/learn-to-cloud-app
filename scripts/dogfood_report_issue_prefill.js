const { chromium } = require("playwright");
const { execSync } = require("child_process");
const fs = require("fs");
const path = require("path");

const repoRoot = path.join(__dirname, "..");

function getBaseUrl() {
  if (process.env.DOGFOOD_BASE_URL) return process.env.DOGFOOD_BASE_URL.replace(/\/$/, "");
  const state = JSON.parse(fs.readFileSync(path.join(repoRoot, ".dev-server.json"), "utf-8"));
  return `http://127.0.0.1:${state.port}`;
}

function getDogfoodCookie() {
  const stdout = execSync("uv run python scripts/dogfood_session.py", {
    cwd: repoRoot,
    encoding: "utf-8",
    stdio: ["ignore", "pipe", "pipe"],
  });
  return JSON.parse(stdout.trim());
}

async function decorateAndExtract(page, selector) {
  await page.waitForSelector(selector, { timeout: 10000 });
  await page.evaluate((sel) => {
    const a = document.querySelector(sel);
    if (!a) return;
    const event = new PointerEvent("pointerdown", { bubbles: true });
    a.dispatchEvent(event);
  }, selector);
  await page.waitForTimeout(200);
  return page.getAttribute(selector, "href");
}

function validateIssueUrl(href, expectations) {
  const url = new URL(href);
  const title = url.searchParams.get("title") || "";
  const template = url.searchParams.get("template") || "";
  const location = url.searchParams.get("location") || "";
  const pageUrl = url.searchParams.get("page-url") || "";
  const diagnostics = url.searchParams.get("diagnostics") || "";
  const automaticFields = ["template", "title", "location", "page-url", "diagnostics"];

  const checks = [
    ["correct repository", url.origin === "https://github.com" && url.pathname === "/learntocloud/learn-to-cloud-app/issues/new"],
    ["title present", title.length > 0],
    ["correct issue form", template === expectations.template],
    ["only context is prefilled", [...url.searchParams.keys()].every((key) => automaticFields.includes(key))],
    ["page url contains only route", pageUrl === expectations.pageUrl],
    ["report time present", /Reported at: \d{4}-\d{2}-\d{2}T/.test(diagnostics)],
    ["browser present", /Browser: \S/.test(diagnostics)],
    ["title contains expected", expectations.titleContains.some((s) => title.includes(s))],
    ["location contains expected", expectations.locationContains.every((s) => location.includes(s))],
  ];

  const failed = checks.filter(([, ok]) => !ok).map(([name]) => name);
  return { title, template, location, pageUrl, diagnostics, failed };
}

(async () => {
  const consoleErrors = [];
  const browser = await chromium.launch({ headless: true });
  const context = await browser.newContext({ viewport: { width: 1400, height: 900 } });

  try {
    const baseUrl = getBaseUrl();
    const cookie = getDogfoodCookie();
    await context.addCookies([
      {
        name: cookie.cookie_name,
        value: cookie.cookie_value,
        domain: cookie.domain,
        path: cookie.path,
      },
    ]);

    const page = await context.newPage();
    page.on("console", (msg) => {
      if (msg.type() === "error") consoleErrors.push(msg.text());
    });
    page.on("pageerror", (err) => consoleErrors.push(err.message));

    // Home
    await page.goto(`${baseUrl}/`, { waitUntil: "domcontentloaded", timeout: 15000 });
    const homeHref = await decorateAndExtract(page, 'a[data-report-issue]');
    const homeResult = validateIssueUrl(homeHref, {
      titleContains: ["Issue"],
      template: "app_problem.yml",
      pageUrl: `${baseUrl}/`,
      locationContains: ["page=home"],
    });

    // Lesson page (first lesson page in phase 1)
    await page.goto(`${baseUrl}/phase/1`, { waitUntil: "domcontentloaded", timeout: 15000 });
    const firstLessonPath = await page.getAttribute('a[href^="/phase/1/"]', "href");
    if (!firstLessonPath) throw new Error("No lesson page links found on /phase/1");
    await page.goto(`${baseUrl}${firstLessonPath}`, { waitUntil: "domcontentloaded", timeout: 15000 });

    const lessonHref = await decorateAndExtract(page, 'a[data-report-issue]');
    const lessonResult = validateIssueUrl(lessonHref, {
      titleContains: ["Issue with"],
      template: "content_problem.yml",
      pageUrl: `${baseUrl}${firstLessonPath}`,
      locationContains: ["phase=1, lesson="],
    });

    const output = {
      ok: homeResult.failed.length === 0 && lessonResult.failed.length === 0 && consoleErrors.length === 0,
      consoleErrors,
      home: { href: homeHref, failed: homeResult.failed, title: homeResult.title, template: homeResult.template },
      lesson: { path: firstLessonPath, href: lessonHref, failed: lessonResult.failed, title: lessonResult.title, template: lessonResult.template },
    };

    console.log(JSON.stringify(output, null, 2));
    process.exitCode = output.ok ? 0 : 2;
  } catch (err) {
    console.error("ERROR:", err && err.message ? err.message : err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
})();
