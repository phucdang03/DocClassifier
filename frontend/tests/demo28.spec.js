import { test, expect } from "@playwright/test";
import { fileURLToPath } from "node:url";
import path from "node:path";

test("TC28.3 · Tải tài liệu, lưu nhãn và tìm lại", async ({ page }, info) => {
  const button = (name) => page.getByRole("button", { name, exact: true });
  const evidence = async (step) => {
    const file = "Demo-28-" + step + ".png";
    const body = await page.screenshot({
      fullPage: true,
      ...(process.env.DC_SCREEN_DIR
        ? { path: path.join(process.env.DC_SCREEN_DIR, file) }
        : {}),
    });
    await info.attach(file, { body, contentType: "image/png" });
  };
  // A stale frontend build must never send demo requests off the test origin.
  const origin = new URL(info.project.use.baseURL).origin;
  if (new URL(origin).hostname !== "127.0.0.1")
    throw Error("Expected isolated test server");
  await page.route("**/*", (route) =>
    new URL(route.request().url()).origin === origin
      ? route.continue()
      : route.abort(),
  );
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page
    .getByLabel("Email")
    .fill("demo28-" + info.repeatEachIndex + "@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("demo-only-28");
  await button("Đăng ký").click();
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  await button("Tải tài liệu").click();
  await page
    .locator("input[type=file]")
    .setInputFiles(
      fileURLToPath(new URL("../../docs/pilot/demo28.txt", import.meta.url)),
    );
  await button("Tải lên").click();
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible({
    timeout: 15000,
  });
  const choice = page
    .locator(".choices")
    .getByRole("checkbox", { name: "Giáo dục", exact: true });
  await choice.check();
  await button("Lưu nhãn").click();
  await expect(
    page.getByText("Đã lưu nhãn riêng", { exact: true }),
  ).toBeVisible();
  await page.reload();
  await expect(choice).toBeChecked();
  await evidence("01-Nhan");
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await page.getByRole("searchbox").fill("hoc bong mua thu");
  await button("Tìm").click();
  await page.getByText("Lọc theo nhãn", { exact: true }).click();
  await page.getByRole("checkbox", { name: "Giáo dục", exact: true }).check();
  const row = page.locator("tbody tr");
  await expect(row).toHaveCount(1);
  await expect(row).toContainText("demo28.txt");
  await expect(row).toContainText("Giáo dục");
  await evidence("02-Tim-lai");
  await row.getByText("demo28.txt", { exact: false }).click();
  await expect(choice).toBeChecked();
  console.log("PASS TC28.3 synthetic upload, confirm, search, reopen");
});
