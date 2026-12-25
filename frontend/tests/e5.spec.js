import { test, expect } from "@playwright/test";
test("TC21 E5 and pgvector", async ({ page }, testInfo) => {
  test.skip(
    !process.env.E5_DIR || !process.env.TEST_POSTGRES_URL,
    "Requires a local model and an isolated PostgreSQL database",
  );
  await page.setViewportSize({ width: 1440, height: 980 });
  await page.goto("/");
  await page.getByText("Đăng ký", { exact: true }).click();
  await page.getByLabel("Email").fill("demo21@example.org");
  await page.getByPlaceholder("Tối thiểu 8 ký tự").fill("test-password");
  const click = (name) =>
    page.getByRole("button", { name, exact: true }).click();
  await click("Đăng ký");
  await expect(page.getByText("Tài liệu gần đây")).toBeVisible();
  const headers = {
    Authorization:
      "Bearer " + (await page.evaluate(() => sessionStorage.getItem("token"))),
  };
  for (const [name, text] of [
    ["Nhà ở", "Hợp đồng thuê căn hộ, giá nhà và tiền đặt cọc"],
    ["Giáo dục", "Lịch thi, kết quả học tập và sinh viên đại học"],
  ]) {
    const resp = await page.request.post("/api/documents", {
      headers,
      multipart: {
        file: {
          name: name + ".txt",
          mimeType: "text/plain",
          buffer: Buffer.from(name + " " + text),
        },
      },
    });
    expect(resp.ok()).toBeTruthy();
  }
  await expect
    .poll(
      async () =>
        (await (await page.request.get("/api/semantic", { headers })).json())
          .ready,
      { timeout: 30000 },
    )
    .toBe(2);
  await page.locator("nav").getByText("Tài liệu", { exact: true }).click();
  await click("Tìm theo nghĩa");
  await page.getByLabel("Câu tìm kiếm").fill("Tôi muốn xem giấy tờ thuê chỗ ở");
  await click("Tìm đoạn liên quan");
  const area = page.getByRole("region", { name: "Tìm theo nghĩa" });
  await expect(area.getByRole("link", { name: "Nhà ở.txt" })).toBeVisible();
  await testInfo.attach("TC21", {
    body: await page.screenshot({ fullPage: true }),
    contentType: "image/png",
  });
  await area.getByRole("link", { name: "Nhà ở.txt" }).click();
  await expect(page.getByText("Nội dung trích xuất")).toBeVisible();
});
